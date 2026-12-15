"""Extract only geometry and trip-to-shape references from the validated tourist artifact."""
import argparse,base64,csv,hashlib,io,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rows(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode("utf-8-sig"))))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--emit",action="store_true")
    a=p.parse_args()
    services={}
    for sid in ("sabana","navidad-bogota","navidad-boyaca"):
        path=a.archive/(sid+".gtfs.zip")
        with zipfile.ZipFile(path) as z:
            trips=rows(z,"trips.txt");shape=rows(z,"shapes.txt");times=rows(z,"stop_times.txt")
            services[sid]={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"stops":rows(z,"stops.txt"),"shapes":shape,"stop_distances":{t["trip_id"]:[{"stop_id":r["stop_id"],"distance":r["shape_dist_traveled"]} for r in sorted([r for r in times if r["trip_id"]==t["trip_id"]],key=lambda r:int(r["stop_sequence"]))] for t in trips}}
    data={"source_run":49504750719,"source_artifact":16860109723,"license":"OpenStreetMap contributors, ODbL; approximate station projections","services":services}
    path=ROOT/"research/tourist_rail/geometry_snapshot.json"
    # Compact JSON preserves original coordinate precision.
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("Tourist snapshot",sum(len(s["shapes"]) for s in services.values()),"shape points",hashlib.sha256(path.read_bytes()).hexdigest())
    if a.emit:
        encoded=base64.b64encode(path.read_bytes()).decode()
        for i in range(0,len(encoded),3000):print("TOURIST_SNAPSHOT_CHUNK",i//3000,encoded[i:i+3000])
if __name__=="__main__":main()
