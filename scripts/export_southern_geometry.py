"""Create a reviewable, versioned geometry snapshot from the selected validated archive."""
import argparse,base64,csv,hashlib,io,json,zipfile
from pathlib import Path
def read(z,name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--emit",action="store_true")
    a=p.parse_args()
    paths=[a.archive/x for x in ("COOPSERCOL_2017_HISTORICAL_SCENARIO.gtfs.zip","COOPSERCOL_2017_CARARE_HISTORICAL.gtfs.zip")]
    with zipfile.ZipFile(paths[0]) as long,zipfile.ZipFile(paths[1]) as short:
        def outbound(z):
            return sorted([r for r in read(z,"stop_times.txt") if r["trip_id"]=="HIST-0"],key=lambda r:int(r["stop_sequence"]))
        ordered=outbound(long)
        short_order=[r["stop_id"] for r in outbound(short)]
        assert len(ordered)==16 and len(short_order)==10
        assert short_order==[r["stop_id"] for r in ordered[:10]]
        st={r["stop_id"]:r for r in read(long,"stops.txt")}
        data={
            "source_run":49499203859,"source_artifact":16858529740,
            "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            "license_note":"Derived rail geometry: OpenStreetMap contributors, ODbL; other source provenance in research/coopsercol/README.md. Historical approximation, not confirmed current stops.",
            "stops":[{**st[r["stop_id"]],"distance_m":float(r["shape_dist_traveled"])} for r in ordered],
            "shape":[[float(r["shape_dist_traveled"]),float(r["shape_pt_lat"]),float(r["shape_pt_lon"])] for r in sorted([r for r in read(long,"shapes.txt") if r["shape_id"]=="UIS-2-0"],key=lambda r:int(r["shape_pt_sequence"]))],
            "short_order":short_order,
            "independent_short_length_m":max(float(r["shape_dist_traveled"]) for r in read(short,"shapes.txt") if r["shape_id"]=="UIS-3-0")
        }
    # Stable and reviewable, one shape vertex per line.
    s=json.dumps(data,ensure_ascii=False,indent=2)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(s+"\n",encoding="utf-8")
    print("Snapshot",len(data["stops"]),"stops",len(data["shape"]),"shape points",hashlib.sha256(a.out.read_bytes()).hexdigest())
    if a.emit:
        encoded=base64.b64encode(a.out.read_bytes()).decode()
        for i in range(0,len(encoded),3000): print("SNAPSHOT_CHUNK",i//3000,encoded[i:i+3000])
if __name__=="__main__":main()
