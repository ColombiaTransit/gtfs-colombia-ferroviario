"""Survey rail access landmarks for the unresolved north-side historical stops."""
import csv,json,os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from shapely.geometry import shape,Point,LineString,mapping
from shapely.ops import transform
from locate_rail_pk import xy,ll

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
def read(path):
    with path.open(encoding="utf-8") as f:return list(csv.DictReader(f))
def fetch():
    endpoint=os.environ.get("OVERPASS_URL","").strip().rstrip("/")
    if not endpoint: raise ValueError("Missing OVERPASS_URL")
    if not endpoint.endswith("/interpreter"):endpoint+="/interpreter"
    # Small northern corridor only, with mapped road/rail and named locality clues.
    query='''[out:json][timeout:90];(
    node["railway"~"^(level_crossing|crossing)$"](7.085,-73.89,7.23,-73.77);
    way["highway"](7.085,-73.89,7.23,-73.77);
    way["waterway"](7.085,-73.89,7.23,-73.77);
    nwr["name"~"Cafaba|Represa|San Silvestre|Campo Gala|Rancho Nuevo|Penjamo|Pénjamo|Rodeo|Astilleros|Jeringa|Llanito",i](7.085,-73.89,7.23,-73.77);
    );out geom;'''
    with urlopen(Request(endpoint,data=urlencode({"data":query}).encode(),headers={"User-Agent":"ColombiaTransit rail research"}),timeout=100) as r:
        data=json.load(r)
    if not isinstance(data.get("elements"),list) or not data["elements"]:raise ValueError("Empty landmark response")
    return data

def main():
    review=read(OUT/"north_stop_review.csv")
    f=next(f for f in json.loads((OUT/"north_stop_review.geojson").read_text())["features"] if f["properties"].get("route_id")=="UIS-1")
    line=transform(xy,shape(f["geometry"]))
    bounds={r["station_id"]:(float(r["search_start_km"])*1000,float(r["search_end_km"])*1000) for r in review if r["method"]=="conditional_order_interval"}
    rows=[]
    def record(label,source,kind,geom,ref):
        point=geom.representative_point()
        m=transform(xy,point)
        d=line.project(m); offset=line.distance(m); p=transform(ll,line.interpolate(d))
        hits=[sid for sid,(lo,hi) in bounds.items() if lo<=d<=hi]
        rows.append({"label":label,"source":source,"kind":kind,"reference":ref,"source_lon":round(point.x,7),"source_lat":round(point.y,7),"distance_km":round(d/1000,3),"offset_m":round(offset,1),"rail_lon":round(p.x,7),"rail_lat":round(p.y,7),"search_intervals":";".join(hits),"status":"landmark_not_confirmed_stop"})
    record("Rancho Nuevo restaurant","restaurantguru_map","business",Point(-73.8455478,7.096038),"Restaurant Guru map link")
    record("Pénjamo alternate gazetteer","penjamo_geonames_alt","locality",Point(-73.84083,7.14278),"Gazetteer locality")
    status="success"
    try:
        data=fetch()
        for e in data["elements"]:
            tags=e.get("tags",{})
            label=tags.get("name","")
            if e["type"]=="node":
                g=Point(e["lon"],e["lat"])
            elif e["type"]=="way" and len(e.get("geometry",[]))>1:
                g=LineString([(p["lon"],p["lat"]) for p in e["geometry"]])
            else:continue
            ref=e["type"]+"/"+str(e["id"])
            if tags.get("highway") or tags.get("waterway"):
                if g.geom_type!="LineString":continue
                intersection=line.intersection(transform(xy,g))
                points=[intersection] if intersection.geom_type=="Point" else list(intersection.geoms) if hasattr(intersection,"geoms") else []
                for p in points:
                    if p.geom_type=="Point":
                        record(label or tags.get("highway") or tags.get("waterway"),"OSM","road_crossing" if tags.get("highway") else "water_crossing",transform(ll,p),ref)
            if tags.get("railway") in ("level_crossing","crossing"):
                record(label or tags["railway"],"OSM","mapped_level_crossing",g,ref)
            elif label and transform(xy,g).distance(line)<=2000:
                record(label,"OSM","named_landmark",g,ref)
    except Exception as e:
        status="unavailable:"+type(e).__name__
        print("North landmark query unavailable:",type(e).__name__)
    rows.sort(key=lambda r:(r["distance_km"],r["kind"],r["reference"]))
    with (OUT/"north_landmarks.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (OUT/"north_landmark_status.txt").write_text(status+"\n")
    for r in rows:
        if r["source"]!="OSM" or r["search_intervals"] or r["kind"]=="named_landmark":
            print("North landmark",json.dumps(r,ensure_ascii=False))
    print("Northern landmark query status",status,"records",len(rows))
    # No automatic assignment: physical crossings may be grade-separated and
    # a named property does not establish a passenger stop.
if __name__=="__main__":main()
