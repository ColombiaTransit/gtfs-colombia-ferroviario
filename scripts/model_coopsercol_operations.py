"""Sensitivity model: curve-weighted interstation running time, dwell and vehicle circulation.
Not measured speeds, dispatch instructions, safe signalling or actual train operations."""
import csv,json,math
from pathlib import Path
from itertools import combinations
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/rail_model"
def write(name,rows):
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def turn(a,b,c):
    v=(b[2]-a[2],b[1]-a[1]);w=(c[2]-b[2],c[1]-b[1])
    if not math.hypot(*v) or not math.hypot(*w):return 0
    return math.degrees(math.acos(max(-1,min(1,(v[0]*w[0]+v[1]*w[1])/(math.hypot(*v)*math.hypot(*w))))))
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    s=json.loads((ROOT/"research/coopsercol/southern_geometry.json").read_text())
    e=json.loads((ROOT/"research/coopsercol/two_route_scenario.json").read_text())
    stops=s["stops"];shape=s["shape"];rows=[];trips=[]
    for r,n in zip(e["routes"],(16,10)):
        ss=stops[:n];total=ss[-1]["distance_m"]
        seg=[]
        for a,b in zip(ss,ss[1:]):
            lo,hi=a["distance_m"],b["distance_m"]
            # Sum angular changes at internal vertices; capped penalty is
            # only a sensitivity parameter, not a physical speed restriction.
            degrees=sum(turn(x,y,z) for x,y,z in zip(shape,shape[1:],shape[2:]) if lo<y[0]<hi)
            length=hi-lo;curve_factor=1+min(.25,degrees/(length/1000)/180)
            seg.append((length,curve_factor))
        for direction in (0,1):
            seq=ss if direction==0 else ss[::-1];segments=seg if direction==0 else seg[::-1]
            departure=r["departure_minutes"][direction];duration=r["duration_minutes"][direction];dwell=1
            running=duration-dwell*(n-2)
            weights=[x*y for x,y in segments];sumw=sum(weights)
            t=departure;cum=0
            for i,((a,b),(length,factor),weight) in enumerate(zip(zip(seq,seq[1:]),segments,weights)):
                start=t;cum+=weight;arr=departure+round(running*cum/sumw)+dwell*i
                assert arr>start
                t=arr+(dwell if i<len(segments)-1 else 0)
                rows.append({"trip":f'{r["id"]}-{direction}',"from":a["stop_id"],"to":b["stop_id"],"length_m":round(length,3),"curve_weight":round(factor,4),"departure_min":start,"arrival_min":arr,"running_min":arr-start,"assumed_dwell_min":t-arr,"average_running_kmh":round(length/1000/(arr-start)*60,2),"status":"unmeasured_sensitivity"})
            assert t==departure+duration
            trips.append({"trip":f'{r["id"]}-{direction}',"route":r["id"],"direction":direction,"origin":seq[0]["stop_id"],"destination":seq[-1]["stop_id"],"departure":departure,"arrival":t})
    write("segment_time_sensitivity.csv",rows)
    # Minimum fleet under the hypothesised routes: two complete repeating
    # blocks, each returning to its origin, with a 10 min assumed turnaround.
    blocks=[];minimum_turnaround=10
    for rid in ("R01","R02"):
        a,b=[t for t in trips if t["route"]==rid]
        first,second=(a,b) if a["departure"]<b["departure"] else (b,a)
        assert first["destination"]==second["origin"] and second["destination"]==first["origin"]
        gap=second["departure"]-first["arrival"];overnight=first["departure"]+1440-second["arrival"]
        assert min(gap,overnight)>=minimum_turnaround
        blocks.append({"hypothetical_block":rid,"first_trip":first["trip"],"second_trip":second["trip"],"turnaround_min":gap,"overnight_layover_min":overnight,"status":"feasible_by_terminal_times_only"})
    write("vehicle_blocks.csv",blocks)
    overlaps=[{"trip_a":a["trip"],"trip_b":b["trip"],"overlap_minutes":min(a["arrival"],b["arrival"])-max(a["departure"],b["departure"]),"opposing_directions":a["direction"]!=b["direction"],"status":"temporal_overlap_not_conflict_confirmation"} for a,b in combinations(trips,2) if min(a["arrival"],b["arrival"])>max(a["departure"],b["departure"])]
    write("trip_overlap_review.csv",overlaps)
    report={"hypothetical_minimum_vehicles":2,"proof":"simultaneous 05:00 departures at distinct terminals; two terminal-consistent daily blocks","dwell_min_assumption":1,"minimum_turnaround_assumption_min":10,"segments":len(rows),"overlaps":overlaps,"limitations":"No timetable authorization, signalling, speed limits, freight paths, passing capability or real fleet assignment inferred; default GTFS remains unchanged."}
    (OUT/"model_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Rail model",json.dumps(report))
if __name__=="__main__":main()
