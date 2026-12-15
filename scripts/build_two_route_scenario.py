"""Combine the two southern historical patterns into a dated planning hypothesis.
Not a verified public timetable. Use the reviewed, versioned geometry snapshot.
"""
import csv, io, json, math, zipfile
from pathlib import Path
from datetime import datetime,date
from calendar import monthrange
from zoneinfo import ZoneInfo
import argparse
from scenario_calendar import recurring_zero_dates

ROOT=Path(__file__).resolve().parents[1]
def read(z,name):
    with z.open(name) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
def fmt(m):return f"{m//60:02d}:{m%60:02d}:00"
def dt(d):return d.strftime("%Y%m%d")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",type=Path,default=ROOT/"research/coopsercol/southern_geometry.json")
    parser.add_argument("--start-date",type=date.fromisoformat,help="Explicit calendar start for reproducible tests")
    parser.add_argument("--out",type=Path,default=Path("out/two_route_scenario"))
    parser.add_argument("--calendar-policy",choices=["daily","recurring-zero-holidays"],default="daily")
    a=parser.parse_args()
    evidence=json.loads((ROOT/"research/coopsercol/two_route_scenario.json").read_text())
    snapshot=json.loads(a.snapshot.read_text())
    stops=snapshot["stops"]
    long_st={x["stop_id"]:x for x in stops}
    stop_order=[x["stop_id"] for x in stops]
    short_order=snapshot["short_order"]
    assert len(long_st)==len(stop_order)==16 and len(short_order)==10 and short_order==stop_order[:10]
    long_times={x["stop_id"]:x["distance_m"] for x in stops}
    coords=[tuple(x) for x in snapshot["shape"]]
    assert len(coords)>2 and coords[0][0]==0 and all(b[0]>a[0] for a,b in zip(coords,coords[1:]))
    assert abs(coords[-1][0]-long_times[stop_order[-1]])<.02
    end=long_times[short_order[-1]]
    clipped=[p for p in coords if p[0]<end]
    last=long_st[short_order[-1]]
    clipped.append((end,float(last["stop_lat"]),float(last["stop_lon"])))
    assert abs(end-snapshot["independent_short_length_m"])<200
    start=a.start_date or datetime.now(ZoneInfo("America/Bogota")).date()
    yr,mon=divmod(start.year*12+start.month-1+3,12);mon+=1
    finish=date(yr,mon,min(start.day,monthrange(yr,mon)[1]))
    tables={
      "agency.txt":[["agency_id","agency_name","agency_url","agency_timezone","agency_lang"],["COOPSERCOL","COOPSERCOL Ltda. (escenario de investigación)","https://coopsercol.blogspot.com/","America/Bogota","es"]],
      "routes.txt":[["route_id","agency_id","route_short_name","route_long_name","route_type","route_desc"]],
      "stops.txt":[["stop_id","stop_name","stop_lat","stop_lon","stop_desc"]]+[[s["stop_id"],s["stop_name"],s["stop_lat"],s["stop_lon"],"Ubicación histórica aproximada; no confirmada para servicio actual. "+s["stop_desc"]] for s in stops],
      "calendar.txt":[["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"],["DAILY_HYPOTHESIS",1,1,1,1,1,1,1,dt(start),dt(finish)]],
      "trips.txt":[["route_id","service_id","trip_id","trip_headsign","direction_id","shape_id"]],
      "stop_times.txt":[["trip_id","arrival_time","departure_time","stop_id","stop_sequence","timepoint","shape_dist_traveled"]],
      "shapes.txt":[["shape_id","shape_pt_lat","shape_pt_lon","shape_pt_sequence","shape_dist_traveled"]],
      "feed_info.txt":[["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version","feed_contact_url"],["ColombiaTransit","https://colombiatransit.co/","es",dt(start),dt(finish),dt(start)+"-two-route-hypothesis","https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"]],
      "attributions.txt":[["attribution_id","organization_name","is_producer","attribution_url"],["OSM","OpenStreetMap contributors",1,"https://www.openstreetmap.org/copyright"]]
    }
    possible_exceptions=recurring_zero_dates(start,finish,evidence["holiday_policy"])
    if a.calendar_policy!="daily" and possible_exceptions:
        tables["calendar_dates.txt"]=[["service_id","date","exception_type"]]+[["DAILY_HYPOTHESIS",dt(d),2] for d in possible_exceptions]
    tables["feed_info.txt"][1][5]+="-"+a.calendar_policy
    comparisons=[]
    for spec,order,points in [(evidence["routes"][0],stop_order,coords),(evidence["routes"][1],short_order,clipped)]:
        rid=spec["id"];total=points[-1][0]
        tables["routes.txt"].append([rid,"COOPSERCOL",spec["short_name"],spec["name"],2,"Hipótesis de dos servicios separados; horarios históricos y duraciones estimadas de fuentes distintas; calendario no confirmado. No utilizar para viajes actuales."])
        for direction in (0,1):
            tid=f"{rid}-{direction}";seq=order if direction==0 else order[::-1]
            departure=spec["departure_minutes"][direction];duration=spec["duration_minutes"][direction]
            comparisons.append({"trip_id":tid,"departure":fmt(departure),"estimated_arrival":fmt(departure+duration),"duration_minutes":duration,"previous_duration_minutes":spec["historical_duration_minutes"][direction],"evidence_duration_min":spec["duration_range_minutes"][0],"evidence_duration_max":spec["duration_range_minutes"][1],"basis":spec["basis"],"verified_current":False})
            path=points if direction==0 else [(total-d,lat,lon) for d,lat,lon in points[::-1]]
            tables["trips.txt"].append([rid,"DAILY_HYPOTHESIS",tid,long_st[seq[-1]]["stop_name"],direction,tid])
            for i,(d,lat,lon) in enumerate(path,1):
                tables["shapes.txt"].append([tid,lat,lon,i,round(d,3)])
            prev=-1; prevd=-1
            for i,sid in enumerate(seq,1):
                d=long_times[sid] if direction==0 else total-long_times[sid]
                if i==1:d=0
                if i==len(seq):d=total
                minute=departure+round(duration*d/total)
                if minute<=prev:minute=prev+1
                assert d>prevd
                assert i<len(seq) or minute==departure+duration
                tables["stop_times.txt"].append([tid,fmt(minute),fmt(minute),sid,i,0,round(d,3)])
                prev,prevd=minute,d
            print("Scenario trip",tid,len(seq),"stops",round(total/1000,3),"km",fmt(departure),fmt(departure+duration))
    a.out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.out/"COOPSERCOL_TWO_ROUTE_HYPOTHESIS.gtfs.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            f=io.StringIO();csv.writer(f,lineterminator="\n").writerows(rows);z.writestr(name,f.getvalue())
    evidence["selected_calendar_policy"]=a.calendar_policy
    evidence["scenario_calendar_start"]=start.isoformat()
    evidence["scenario_calendar_end"]=finish.isoformat()
    (a.out/"scenario_evidence.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    with (a.out/"timetable_comparison.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(comparisons[0]));writer.writeheader();writer.writerows(comparisons)
    with (a.out/"holiday_review.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f);writer.writerow(["date","colombian_holiday","excluded_in_this_scenario","status"])
        for d,name in possible_exceptions.items():
            writer.writerow([d.isoformat(),name,a.calendar_policy!="daily","repeated_zero_passenger_dates_not_confirmed_cancellation"])
    print("Calendar policy",a.calendar_policy,"potential exceptions",[d.isoformat() for d in possible_exceptions])
    print("Combined research scenario",len(tables["routes.txt"])-1,"routes",len(stops),"unique stops",len(tables["trips.txt"])-1,"daily hypothetical trips; not a current timetable")
if __name__=="__main__":main()
