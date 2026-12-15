"""Produce a historical stop-pattern scenario, never an official release."""
import csv, json, io, zipfile
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from shapely.geometry import shape, Point, mapping, box
from shapely.ops import transform
from locate_rail_pk import xy,ll
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
DEST=ROOT/"out/historical_scenario"

def read(p):
    with p.open(encoding="utf-8") as f: return list(csv.DictReader(f))

def write(p,rows):
    if not rows: return
    with p.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def build(historical_id, route_id, endpoint, destination, departures, duration, filename):
    DEST.mkdir(parents=True,exist_ok=True)
    features=json.loads((OUT/"route_shapes.geojson").read_text())["features"]
    routes={f["properties"]["route_id"]:transform(xy,shape(f["geometry"])) for f in features}
    line=routes[route_id]
    matches=read(OUT/"station_matches.csv")
    pk={r["station_id"]:r for r in read(OUT/"rail_pk_candidates.csv") if r["corridor"]=="south"}
    pattern=[r for r in read(ROOT/"research/coopsercol/historical_stop_patterns.csv") if r["historical_route_id"]==historical_id]
    review=[]
    for h in pattern:
        sid=h["station_id"];source="";method="";offset=0
        if sid in ("barrancabermeja",endpoint):
            d=0 if sid=="barrancabermeja" else line.length
            source="reconstructed endpoint";method="approximate_terminal"
        elif sid in pk:
            r=pk[sid];point=Point(xy(float(r["lon"]),float(r["lat"])))
            offset=line.distance(point);d=line.project(point)
            source=r["source_id"];method=r["kind"]
        else:
            options=[]
            for r in matches:
                if r["station_id"]!=sid: continue
                point=Point(xy(float(r["lon"]),float(r["lat"])))
                off=line.distance(point)
                if off<=750: options.append((-float(r["score"]),off,line.project(point),r))
            if not options:
                raise ValueError(f"No candidate for historical stop {sid}; not fabricating a coordinate")
            _,offset,d,r=min(options,key=lambda x:(x[0],x[1]))
            source=r["source"]+":"+r["id"];method="locality_projected"
        if offset>750: raise ValueError(f"Candidate too far from route: {sid} {offset}")
        point=transform(ll,line.interpolate(d))
        review.append({"station_id":sid,"name":h["source_name"],"sequence":int(h["stop_sequence"]),"lon":round(point.x,7),"lat":round(point.y,7),"distance_m":round(d,3),"source":source,"method":method,"offset_m":round(offset,1),"status":"historic_stop_approximate_not_currently_confirmed"})
    write(DEST/(filename+"_stop_review.csv"),review)
    for r in review: print("Southern candidate",json.dumps(r,ensure_ascii=False))
    errors=[(a["station_id"],b["station_id"]) for a,b in zip(review,review[1:]) if b["distance_m"]-a["distance_m"]<50]
    if errors: raise ValueError(f"Historical stop order conflicts with geographic evidence: {errors}")
    # Reconstruct the historical schedule as an archive, not a calendar valid today.
    start,end="20170101","20171231"
    tables={
      "agency.txt":[["agency_id","agency_name","agency_url","agency_timezone","agency_lang"],["COOPSERCOL","COOPSERCOL Ltda. (histórico 2017)","https://coopsercol.blogspot.com/","America/Bogota","es"]],
      "routes.txt":[["route_id","agency_id","route_short_name","route_long_name","route_type","route_desc"],[historical_id,"COOPSERCOL",historical_id[-1],"Barrancabermeja – "+destination,2,"Reconstrucción histórica 2017; ubicaciones y horarios intermedios estimados; no usar para planificar viajes actuales."]],
      "stops.txt":[["stop_id","stop_name","stop_lat","stop_lon","stop_desc"]]+[[r["station_id"],r["name"],r["lat"],r["lon"],"Ubicación aproximada; "+r["method"]] for r in review],
      "calendar.txt":[["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"],["HIST2017",1,1,1,1,1,1,1,start,end]],
      "trips.txt":[["route_id","service_id","trip_id","trip_headsign","direction_id","shape_id"]],
      "stop_times.txt":[["trip_id","arrival_time","departure_time","stop_id","stop_sequence","timepoint","shape_dist_traveled"]],
      "shapes.txt":[["shape_id","shape_pt_lat","shape_pt_lon","shape_pt_sequence","shape_dist_traveled"]],
      "feed_info.txt":[["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version","feed_contact_url"],["ColombiaTransit","https://colombiatransit.co/","es",start,end,"2017-historical-reconstruction","https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"]],
      "attributions.txt":[["attribution_id","organization_name","is_producer","attribution_url"],["OSM","OpenStreetMap contributors",1,"https://www.openstreetmap.org/copyright"]]
    }
    # Keep shape distance consistent with station projection, including reverse.
    def fmt(m): return f"{m//60:02d}:{m%60:02d}:00"
    for direction,departure,stops,coords in [(0,departures[0],review,list(line.coords)),(1,departures[1],review[::-1],list(line.coords)[::-1])]:
        sid=f"{historical_id}-{direction}";tid=f"HIST-{direction}"
        tables["trips.txt"].append([historical_id,"HIST2017",tid,stops[-1]["name"],direction,sid])
        cumulative=0
        import math
        for i,p in enumerate(coords):
            if i: cumulative+=math.dist(coords[i-1],p)
            lon,lat=ll(*p)
            tables["shapes.txt"].append([sid,lat,lon,i+1,round(cumulative,3)])
        previous=-1
        for i,r in enumerate(stops):
            d=r["distance_m"] if direction==0 else line.length-r["distance_m"]
            d=max(0,min(cumulative,d))
            if i==0: d=0
            if i==len(stops)-1: d=cumulative
            minute=departure+round(duration*d/cumulative)
            if minute<=previous: minute=previous+1
            if i==len(stops)-1 and minute!=departure+duration: raise ValueError("Invalid interpolated arrival")
            previous=minute
            tables["stop_times.txt"].append([tid,fmt(minute),fmt(minute),r["station_id"],i+1,0,round(d,3)])
    with zipfile.ZipFile(DEST/(filename+".gtfs.zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            b=io.StringIO();csv.writer(b,lineterminator="\n").writerows(rows);z.writestr(name,b.getvalue())
    print("Historical scenario built:",historical_id,len(review),"stops, 2 trips; not a current timetable")
def main():
    build("UIS-2","R01-puerto-berrio","puerto-berrio","Puerto Berrío",(300,780),210,"COOPSERCOL_2017_HISTORICAL_SCENARIO")
    build("UIS-3","R02","carare","Carare",(840,300),180,"COOPSERCOL_2017_CARARE_HISTORICAL")
if __name__=="__main__": main()
