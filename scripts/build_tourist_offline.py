"""Build the three dated tourist research feeds without network geometry requests."""
import argparse,csv,io,json,zipfile
from datetime import date,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime
import holidays

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/"research/tourist_rail/services_2026.json").read_text())
def csv_table(rows,fields=None):
    if fields is None:fields=list(rows[0])
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows);return f.getvalue()
def fmt(d):return d.strftime("%Y%m%d")
def build(s,g,as_of,out):
    sid=s["id"];cal=s["calendar"];start=max(as_of,date.fromisoformat(cal["start"]));end=date.fromisoformat(cal["end"])
    if start>end:return None
    h=holidays.country_holidays("CO",years=range(start.year,end.year+1)) if cal.get("holiday_country")=="CO" else {}
    exclusions={date.fromisoformat(x) for x in cal["exclude"]}
    active=[start+timedelta(days=i) for i in range((end-start).days+1) if start+timedelta(days=i) not in exclusions and ((start+timedelta(days=i)).weekday() in cal["weekdays"] or start+timedelta(days=i) in h)]
    if not active:return None
    agency=s["agency"];tables={
        "agency.txt":[{"agency_id":agency,"agency_name":"Turistren" if agency=="turistren" else "Turistren Boyacá Turística","agency_url":"https://turistren.com.co/","agency_timezone":"America/Bogota","agency_lang":"es"}],
        "routes.txt":[{"route_id":sid,"agency_id":agency,"route_short_name":"","route_long_name":s["name"],"route_type":2,"route_desc":"Escenario de investigación; "+s["notes"],"route_url":DATA["sources"][s["source"]]}],
        "stops.txt":g["stops"],"shapes.txt":g["shapes"],"calendar_dates.txt":[{"service_id":sid,"date":fmt(d),"exception_type":1} for d in active],
        "trips.txt":[],"stop_times.txt":[],
        "feed_info.txt":[{"feed_publisher_name":"ColombiaTransit","feed_publisher_url":"https://colombiatransit.co/","feed_lang":"es","feed_start_date":fmt(min(active)),"feed_end_date":fmt(max(active)),"feed_version":fmt(as_of)+"-research","feed_contact_url":"https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"}],
        "attributions.txt":[{"attribution_id":"OSM","organization_name":"OpenStreetMap contributors","is_producer":1,"attribution_url":"https://www.openstreetmap.org/copyright"}]
    }
    names={r["stop_id"]:r["stop_name"] for r in g["stops"]}
    for trip in s["trips"]:
        tid=trip["id"];seq=trip["stops"];dist=g["stop_distances"][tid]
        assert [x[0] for x in seq]==[x["stop_id"] for x in dist]
        assert all(float(a["distance"])<float(b["distance"]) for a,b in zip(dist,dist[1:]))
        tables["trips.txt"].append({"route_id":sid,"service_id":sid,"trip_id":tid,"trip_headsign":names[seq[-1][0]] if seq[0][0]!=seq[-1][0] else s["name"],"direction_id":trip["direction"],"shape_id":tid})
        for i,(r,d) in enumerate(zip(seq,dist),1):
            stop,arr,dep,pick,drop=r
            tables["stop_times.txt"].append({"trip_id":tid,"arrival_time":arr+":00","departure_time":dep+":00","stop_id":stop,"stop_sequence":i,"pickup_type":pick,"drop_off_type":drop,"timepoint":1,"shape_dist_traveled":d["distance"]})
    # One-way fare is explicitly sold for Boyacá. Do not model a round-trip
    # only ticket as a separate fare charged on each direction.
    if s["fare"]["product"]=="oneway_or_roundtrip":
        network=sid+"-network";product=sid+"-oneway"
        tables["networks.txt"]=[{"network_id":network,"network_name":s["name"]}]
        tables["route_networks.txt"]=[{"network_id":network,"route_id":sid}]
        tables["fare_products.txt"]=[{"fare_product_id":product,"fare_product_name":"Tiquete sencillo","amount":s["fare"]["oneway_cop"],"currency":"COP"}]
        tables["fare_leg_rules.txt"]=[{"network_id":network,"fare_product_id":product}]
    out.mkdir(parents=True,exist_ok=True)
    p=out/(sid+".gtfs.zip")
    with zipfile.ZipFile(p,"w",zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            assert rows,name
            z.writestr(name,csv_table(rows))
    return {"service":sid,"file":p.name,"active_dates":len(active),"first":min(active).isoformat(),"last":max(active).isoformat(),"fare_v2":"oneway" if "fare_products.txt" in tables else "not_encoded_roundtrip_only","publication_approved":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--as-of",type=date.fromisoformat,default=datetime.now(ZoneInfo("America/Bogota")).date());p.add_argument("--out",type=Path,default=Path("out/tourist_offline"));a=p.parse_args()
    snap=json.loads((ROOT/"research/tourist_rail/geometry_snapshot.json").read_text())
    a.out.mkdir(parents=True,exist_ok=True)
    results=[]
    for s in DATA["services"]:
        r=build(s,snap["services"][s["id"]],a.as_of,a.out)
        if r:results.append(r)
        else:print("Expired/no service dates",s["id"])
    (a.out/"coverage.json").write_text(json.dumps(results,indent=2)+"\n")
    print("Tourist offline coverage",json.dumps(results))
if __name__=="__main__":main()
