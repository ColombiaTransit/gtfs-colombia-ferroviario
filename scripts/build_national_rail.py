"""Combine known, schema-controlled research feeds; never auto-promote to public GTFS."""
import argparse,csv,io,json,zipfile
from pathlib import Path
from collections import defaultdict
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
KEYS={"agency.txt":"agency_id","routes.txt":"route_id","stops.txt":"stop_id","trips.txt":"trip_id","calendar.txt":"service_id","calendar_dates.txt":("service_id","date"),"stop_times.txt":("trip_id","stop_sequence"),"shapes.txt":("shape_id","shape_pt_sequence"),"attributions.txt":"attribution_id","networks.txt":"network_id","route_networks.txt":"route_id","fare_products.txt":"fare_product_id","fare_leg_rules.txt":("network_id","fare_product_id")}
# Scope is explicit: all current source IDs are distinct except intentionally
# shared tourist stops and agency IDs. Fail on other conflicts.
def read(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode("utf-8-sig"))))
def write(z,name,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows);z.writestr(name,f.getvalue())
def main():
    p=argparse.ArgumentParser();p.add_argument("--tourist",type=Path,default=Path("out/tourist_offline"));p.add_argument("--coopsercol",type=Path);p.add_argument("--out",type=Path,default=Path("out/national"));a=p.parse_args()
    inputs=sorted(a.tourist.glob("*.gtfs.zip"))
    if a.coopsercol:inputs.append(a.coopsercol)
    assert inputs,"No unexpired candidate service; no feed produced"
    tables=defaultdict(dict);ranges=[]
    for path in inputs:
        with zipfile.ZipFile(path) as z:
            info=read(z,"feed_info.txt")[0];ranges.append((info["feed_start_date"],info["feed_end_date"]))
            for name in z.namelist():
                if name=="feed_info.txt":continue
                if name not in KEYS:raise ValueError("Unsupported table "+name)
                for r in read(z,name):
                    key=KEYS[name];k=tuple(r[x] for x in key) if isinstance(key,tuple) else r[key]
                    if k in tables[name]:
                        prev=tables[name][k]
                        if name=="stops.txt":
                            assert prev["stop_name"]==r["stop_name"] and abs(float(prev["stop_lat"])-float(r["stop_lat"]))<1e-6 and abs(float(prev["stop_lon"])-float(r["stop_lon"]))<1e-6,(name,k)
                        else:assert prev==r,(name,k)
                    else:tables[name][k]=r
    for r in tables["trips.txt"].values():
        assert r["route_id"] in tables["routes.txt"]
        assert r["service_id"] in tables["calendar.txt"] or any(k[0]==r["service_id"] for k in tables["calendar_dates.txt"])
    for r in tables["stop_times.txt"].values():assert r["trip_id"] in tables["trips.txt"] and r["stop_id"] in tables["stops.txt"]
    a.out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.out/"COLOMBIA_RAIL_RESEARCH_ONLY.gtfs.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name,rs in sorted(tables.items()):
            if rs:write(z,name,list(rs.values()))
        write(z,"feed_info.txt",[{"feed_publisher_name":"ColombiaTransit","feed_publisher_url":"https://colombiatransit.co/","feed_lang":"es","feed_start_date":min(x[0] for x in ranges),"feed_end_date":max(x[1] for x in ranges),"feed_version":"national-research-"+date.today().isoformat(),"feed_contact_url":"https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"}])
    manifest={"status":"research_only","ready_for_publication":False,"inputs":[p.name for p in inputs],"counts":{k:len(v) for k,v in tables.items()},"blockers":["COOPSERCOL timetable and boarding points unverified","Tourist dates and round-trip restrictions require release review","No approved public release manifest"],"public_merger":False}
    (a.out/"release_readiness.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print("National research",json.dumps(manifest))
if __name__=="__main__":main()
