"""Regression checks and per-stop quality report for the research scenario."""
import csv,io,json,math,sys,zipfile
from pathlib import Path
from collections import defaultdict
from datetime import datetime,date
from scenario_calendar import recurring_zero_dates
ROOT=Path(__file__).resolve().parents[1]
def read(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode("utf-8-sig"))))
def xy(lat,lon):return float(lon)*110490,float(lat)*110574
def segment_distance(p,a,b):
    v=(b[0]-a[0],b[1]-a[1]);vv=v[0]**2+v[1]**2
    t=max(0,min(1,((p[0]-a[0])*v[0]+(p[1]-a[1])*v[1])/vv)) if vv else 0
    return math.dist(p,(a[0]+t*v[0],a[1]+t*v[1]))
def sec(t):
    h,m,s=map(int,t.split(":"));return h*3600+m*60+s
def main():
    out=Path(sys.argv[1] if len(sys.argv)>1 else "out/two_route_scenario")
    snap=json.loads((ROOT/"research/coopsercol/southern_geometry.json").read_text())
    scenario=json.loads((out/"scenario_evidence.json").read_text())
    spec={r["id"]:r for r in scenario["routes"]}
    with zipfile.ZipFile(out/"COOPSERCOL_TWO_ROUTE_HYPOTHESIS.gtfs.zip") as z:
        stops={r["stop_id"]:r for r in read(z,"stops.txt")}
        trips={r["trip_id"]:r for r in read(z,"trips.txt")}
        routes=read(z,"routes.txt")
        groups=defaultdict(list); shapes=defaultdict(list)
        for r in read(z,"stop_times.txt"):groups[r["trip_id"]].append(r)
        for r in read(z,"shapes.txt"):shapes[r["shape_id"]].append(r)
        cal=read(z,"calendar.txt")
        assert len(routes)==2 and len(stops)==16 and len(trips)==4 and len(cal)==1
        assert all(cal[0][d]=="1" for d in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday"))
        expected_exceptions=recurring_zero_dates(datetime.strptime(cal[0]["start_date"],"%Y%m%d").date(),datetime.strptime(cal[0]["end_date"],"%Y%m%d").date(),scenario["holiday_policy"])
        actual=read(z,"calendar_dates.txt") if "calendar_dates.txt" in z.namelist() else []
        assert all(r["exception_type"]=="2" and r["service_id"]==cal[0]["service_id"] for r in actual)
        assert [r["date"] for r in actual]==([d.strftime("%Y%m%d") for d in expected_exceptions] if scenario["selected_calendar_policy"]=="recurring-zero-holidays" else [])
        order=[r["stop_id"] for r in snap["stops"]]
        qa=[]
        for tid,t in trips.items():
            rows=sorted(groups[tid],key=lambda r:int(r["stop_sequence"]))
            shp=sorted(shapes[t["shape_id"]],key=lambda r:int(r["shape_pt_sequence"]))
            expected=order if t["route_id"]=="R01" else order[:10]
            if t["direction_id"]=="1":expected=expected[::-1]
            assert [r["stop_id"] for r in rows]==expected
            direction=int(t["direction_id"])
            assert sec(rows[0]["departure_time"])==60*spec[t["route_id"]]["departure_minutes"][direction]
            assert sec(rows[-1]["arrival_time"])-sec(rows[0]["departure_time"])==60*spec[t["route_id"]]["duration_minutes"][direction]
            ds=[float(r["shape_dist_traveled"]) for r in rows];sd=[float(r["shape_dist_traveled"]) for r in shp]
            assert ds[0]==sd[0]==0 and abs(ds[-1]-sd[-1])<.01
            assert all(b>a for a,b in zip(ds,ds[1:])) and all(b>a for a,b in zip(sd,sd[1:]))
            assert all(r["timepoint"]=="0" for r in rows)
            assert all(sec(a["departure_time"])<sec(b["arrival_time"]) for a,b in zip(rows,rows[1:]))
            coords=[xy(r["shape_pt_lat"],r["shape_pt_lon"]) for r in shp]
            assert all(math.dist(a,b)<3000 for a,b in zip(coords,coords[1:])), "unexpected shape gap"
            for r in rows:
                st=stops[r["stop_id"]];p=xy(st["stop_lat"],st["stop_lon"])
                offset=min(segment_distance(p,a,b) for a,b in zip(coords,coords[1:]))
                assert offset<10,(tid,r["stop_id"],offset)
                qa.append({"trip_id":tid,"stop_id":r["stop_id"],"sequence":r["stop_sequence"],"shape_offset_m":round(offset,3),"time_quality":"estimated_interpolation_not_verified"})
        assert {k for k in trips}=={"R01-0","R01-1","R02-0","R02-1"}
    with (out/"stop_trip_quality.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(qa[0]));w.writeheader();w.writerows(qa)
    with (ROOT/"research/coopsercol/southern_stop_snapshot.csv").open(encoding="utf-8") as f: evidence={r["station_id"]:r for r in csv.DictReader(f)}
    quality=[]
    for sid,st in stops.items():
        r=evidence[sid]
        assert abs(float(r["lat"])-float(st["stop_lat"]))<1e-7 and abs(float(r["lon"])-float(st["stop_lon"]))<1e-7
        quality.append({"stop_id":sid,"stop_name":st["stop_name"],"lat":st["stop_lat"],"lon":st["stop_lon"],"source":r["source"],"location_method":r["method"],"source_to_rail_offset_m":r["offset_m"],"boarding_verified":False,"service_verified":False,"note":"Projection offset is not an uncertainty radius; bridge, siding and chainage references are not boarding points."})
    with (out/"stop_source_quality.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(quality[0]));w.writeheader();w.writerows(quality)
    readiness={"status":"research_only","ready_for_publication":False,"technical_geometry_checks":"passed","blockers":["Current operator departure times and separately operated short route not confirmed","Actual boarding points and current stopping pattern not confirmed"],"optional_missing":["Current fare matrix"],"publication":"Do not automatically add this scenario to the public GTFS merger."}
    (out/"release_readiness.json").write_text(json.dumps(readiness,indent=2)+"\n")
    print("Quality checks passed:",len(qa),"stop-times, 4 shapes, 16 source records; current stops and times remain unverified")
if __name__=="__main__":main()
