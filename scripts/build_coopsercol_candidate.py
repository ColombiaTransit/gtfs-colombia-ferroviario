"""Build a research-only COOPSERCOL endpoint GTFS. Not a public timetable.
Uses only the long route: evidence of operation in 2026; historic departure times
and aggregator duration. The actual intermediate boarding pattern remains unknown.
"""
import argparse
import csv
import io
import json
import math
import zipfile
from datetime import date, datetime
from calendar import monthrange
from pathlib import Path
from zoneinfo import ZoneInfo

def dist(a,b):
    # Haversine in metres
    lon1,lat1=map(math.radians,a);lon2,lat2=map(math.radians,b)
    h=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371008.8*2*math.asin(math.sqrt(min(1,h)))
def fmt(m): return f"{m//60:02d}:{m%60:02d}:00"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--geometry",type=Path,default=Path("out/corridor/route_shapes.geojson"))
    p.add_argument("--out",type=Path,default=Path("out/candidate"))
    a=p.parse_args()
    f=next((x for x in json.loads(a.geometry.read_text())["features"] if x["properties"]["route_id"]=="R01-puerto-berrio"),None)
    if f is None: raise SystemExit("No continuous long route")
    props=f["properties"]; coords=f["geometry"]["coordinates"]
    if props.get("via_grecia") or not 105<=props["length_km"]<=115:
        raise SystemExit("Passenger candidate must use direct route consistent with UIS 2017 110 km")
    a.out.mkdir(parents=True,exist_ok=True)
    start=datetime.now(ZoneInfo("America/Bogota")).date()
    yr,mon=divmod(start.year*12+start.month-1+3,12);mon+=1
    end=date(yr,mon,min(start.day,monthrange(yr,mon)[1]))
    start,end=start.strftime("%Y%m%d"),end.strftime("%Y%m%d")
    tables={
      "agency.txt":[["agency_id","agency_name","agency_url","agency_timezone","agency_lang"],
        ["COOPSERCOL","COOPSERCOL Ltda.","https://coopsercol.blogspot.com/","America/Bogota","es"]],
      "routes.txt":[["route_id","agency_id","route_short_name","route_long_name","route_type","route_desc"],
        ["R01","COOPSERCOL","Ferrobús","Barrancabermeja – Puerto Berrío",2,"Candidato de investigación. Horarios históricos y duración estimada; paradas intermedias no verificadas."]],
      "stops.txt":[["stop_id","stop_name","stop_lat","stop_lon","stop_desc"],
        ["BAQ","Barrancabermeja",coords[0][1],coords[0][0],"Ubicación aproximada junto a la vía."],
        ["PBE","Puerto Berrío",coords[-1][1],coords[-1][0],"Punto de embarque aproximado, pendiente de verificar."]],
      "calendar.txt":[["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"],
        ["DAILY",1,1,1,1,1,1,1,start,end]],
      "trips.txt":[["route_id","service_id","trip_id","trip_headsign","direction_id","shape_id"],
        ["R01","DAILY","R01-0500","Puerto Berrío",0,"R01-0"],["R01","DAILY","R01-1300","Barrancabermeja",1,"R01-1"]],
      "stop_times.txt":[["trip_id","arrival_time","departure_time","stop_id","stop_sequence","timepoint","shape_dist_traveled"]],
      "shapes.txt":[["shape_id","shape_pt_lat","shape_pt_lon","shape_pt_sequence","shape_dist_traveled"]],
      "feed_info.txt":[["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version","feed_contact_url"],
        ["ColombiaTransit","https://colombiatransit.co/","es",start,end,start+"-research-only","https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"]],
      "attributions.txt":[["attribution_id","organization_name","is_producer","attribution_url"],["OSM","OpenStreetMap contributors",1,"https://www.openstreetmap.org/copyright"]],
    }
    # 248 minutes from a secondary aggregator, not an observed arrival time.
    for direction,departure,stops,points in [(0,300,["BAQ","PBE"],coords),(1,780,["PBE","BAQ"],coords[::-1])]:
        total=0
        for seq,point in enumerate(points,1):
            if seq>1: total+=dist(points[seq-2],point)
            tables["shapes.txt"].append([f"R01-{direction}",point[1],point[0],seq,round(total,3)])
        tid=f"R01-{fmt(departure)[:5].replace(':','')}"
        for i,stop in enumerate(stops):
            t=fmt(departure+(248 if i else 0))
            tables["stop_times.txt"].append([tid,t,t,stop,i+1,0,round(total,3) if i else 0])
    with zipfile.ZipFile(a.out/"COOPSERCOL_RESEARCH.gtfs.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            b=io.StringIO();csv.writer(b,lineterminator="\n").writerows(rows);z.writestr(name,b.getvalue())
    print("Research only: 1 route, 2 trips, 2 approximate endpoints. No intermediate stops, fare, or current timetable verified.")
if __name__=="__main__": main()
