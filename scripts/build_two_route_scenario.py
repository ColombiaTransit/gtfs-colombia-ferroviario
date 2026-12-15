"""Combine the two southern historical patterns into a dated planning hypothesis.
Not a verified public timetable. Reuse an explicitly selected validated archive.
"""
import csv, io, json, math, zipfile
from pathlib import Path
from datetime import datetime,date
from calendar import monthrange
from zoneinfo import ZoneInfo
import argparse

ROOT=Path(__file__).resolve().parents[1]
def read(z,name):
    with z.open(name) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
def fmt(m):return f"{m//60:02d}:{m%60:02d}:00"
def dt(d):return d.strftime("%Y%m%d")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--out",type=Path,default=Path("out/two_route_scenario"))
    a=parser.parse_args()
    evidence=json.loads((ROOT/"research/coopsercol/two_route_scenario.json").read_text())
    with zipfile.ZipFile(a.archive/"COOPSERCOL_2017_HISTORICAL_SCENARIO.gtfs.zip") as long,zipfile.ZipFile(a.archive/"COOPSERCOL_2017_CARARE_HISTORICAL.gtfs.zip") as short:
        stops=read(long,"stops.txt")
        long_st={x["stop_id"]:x for x in stops}
        stop_order=[x["stop_id"] for x in sorted([x for x in read(long,"stop_times.txt") if x["trip_id"]=="HIST-0"],key=lambda x:int(x["stop_sequence"]))]
        short_order=[x["stop_id"] for x in sorted([x for x in read(short,"stop_times.txt") if x["trip_id"]=="HIST-0"],key=lambda x:int(x["stop_sequence"]))]
        assert len(stop_order)==16 and len(short_order)==10 and short_order==stop_order[:10]
        long_times={x["stop_id"]:float(x["shape_dist_traveled"]) for x in read(long,"stop_times.txt") if x["trip_id"]=="HIST-0"}
        full=sorted([x for x in read(long,"shapes.txt") if x["shape_id"]=="UIS-2-0"],key=lambda x:int(x["shape_pt_sequence"]))
        coords=[(float(x["shape_dist_traveled"]),float(x["shape_pt_lat"]),float(x["shape_pt_lon"])) for x in full]
        assert abs(coords[-1][0]-long_times[stop_order[-1]])<.02
        end=long_times[short_order[-1]]
        clipped=[p for p in coords if p[0]<end]
        # The short route ends at the canonical shared Carare stop, on the
        # same rail path. Source archived stop position is already projected.
        last=long_st[short_order[-1]]
        clipped.append((end,float(last["stop_lat"]),float(last["stop_lon"])))
        short_length=max(float(x["shape_dist_traveled"]) for x in read(short,"shapes.txt") if x["shape_id"]=="UIS-3-0")
        assert abs(end-short_length)<200
    start=datetime.now(ZoneInfo("America/Bogota")).date()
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
    for spec,order,points in [(evidence["routes"][0],stop_order,coords),(evidence["routes"][1],short_order,clipped)]:
        rid=spec["id"];total=points[-1][0]
        tables["routes.txt"].append([rid,"COOPSERCOL",spec["short_name"],spec["name"],2,"Hipótesis de dos servicios separados basada en patrones y horarios de 2017, no confirmada; no utilizar para viajes actuales."])
        for direction in (0,1):
            tid=f"{rid}-{direction}";seq=order if direction==0 else order[::-1]
            departure=spec["departure_minutes"][direction];duration=spec["duration_minutes"][direction]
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
    (a.out/"scenario_evidence.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    print("Combined research scenario",len(tables["routes.txt"])-1,"routes",len(stops),"unique stops",len(tables["trips.txt"])-1,"daily hypothetical trips; not a current timetable")
if __name__=="__main__":main()
