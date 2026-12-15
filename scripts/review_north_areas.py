"""Intersect northern rail route with DANE-reference rural boundaries.
The public CNMH dataset is a separate cartographic source, not a way around
the blocked DANE school service. Area membership is not a boarding location.
"""
import csv,json,unicodedata,re
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from shapely.geometry import shape,Point,mapping
from shapely.ops import transform
from locate_rail_pk import xy,ll

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
BASE="https://serviciosgiscnmh.centrodememoriahistorica.gov.co/agccnmh/rest/services/EntidadPolitica/Referencia_DANE/FeatureServer"
def norm(x): return " ".join(re.sub(r"[^a-z0-9 ]"," ",unicodedata.normalize("NFKD",str(x or "").lower()).encode("ascii","ignore").decode()).split())
def fetch(url,params):
    with urlopen(Request(url+"?"+urlencode(params),headers={"User-Agent":"ColombiaTransit rail research"}),timeout=35) as r:
        data=json.load(r)
    if "error" in data: raise ValueError(str(data["error"]))
    return data
def layer(n):
    q=BASE+f"/{n}/query"
    ids=fetch(q,{"where":"1=1","geometry":"-73.91,7.06,-73.74,7.33","geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects","returnIdsOnly":"true","f":"json"})
    expected=sorted(set(ids.get("objectIds") or []))
    if not expected: raise ValueError("No rural boundary IDs")
    oid=ids["objectIdFieldName"]
    fields=oid+",NOMBRE_VER,CODIGO_VER,NOMB_MPIO" if n==1 else oid+",Nombre_centro_poblado,Codigo_centro_poblado,Nombre_municipio"
    features=[]
    for i in range(0,len(expected),100):
        r=fetch(q,{"objectIds":",".join(map(str,expected[i:i+100])),"outFields":fields,"returnGeometry":"true","outSR":4326,"f":"geojson"})
        if r.get("type")!="FeatureCollection":raise ValueError("Invalid GeoJSON")
        features+=r["features"]
    if sorted(x["properties"][oid] for x in features)!=expected:raise ValueError("Missing source IDs")
    return features,oid
def read(p):
    with p.open(encoding="utf-8") as f:return list(csv.DictReader(f))
def write(p,rows,fields):
    with p.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
def main():
    route=next(f for f in json.loads((OUT/"north_stop_review.geojson").read_text())["features"] if f["properties"].get("route_id")=="UIS-1")
    line=transform(xy,shape(route["geometry"]))
    crossings=[r for r in read(OUT/"north_landmarks.csv") if r["kind"]=="mapped_level_crossing"]
    rows=[];geo=[];status={}
    def add(name,source,ref,g,kind):
        metric=transform(xy,g);near=metric.representative_point();off=line.distance(metric)
        if off>3000:return
        along=line.project(near)
        p=transform(ll,line.interpolate(along))
        if kind=="polygon":
            intersect=line.intersection(metric)
            parts=[intersect] if intersect.geom_type=="LineString" else list(intersect.geoms) if hasattr(intersect,"geoms") else []
            intervals=[sorted([line.project(Point(part.coords[0]))/1000,line.project(Point(part.coords[-1]))/1000]) for part in parts if part.geom_type=="LineString" and not part.is_empty]
            hits=[r["reference"] for r in crossings if metric.covers(Point(xy(float(r["source_lon"]),float(r["source_lat"]))))]
        else:
            intervals=[];hits=[]
        row={"name":name,"source":source,"reference":str(ref),"kind":kind,"offset_m":round(off,1),"representative_projection_km":round(along/1000,3),"rail_lon":round(p.x,7),"rail_lat":round(p.y,7),"rail_intervals_km":json.dumps([[round(a,3),round(b,3)] for a,b in intervals]),"crossings_in_area":";".join(hits),"status":"locality_not_confirmed_stop"}
        rows.append(row);geo.append({"type":"Feature","properties":row,"geometry":mapping(g)})
        if norm(name) in ("el rodeo","rodeo","penjamo","san silvestre","campo gala","rancho nuevo","represa","el astillero") or source=="GeoNames":
            print("Area clue",json.dumps(row,ensure_ascii=False))
    for n in (0,1):
        try:
            features,oid=layer(n)
            for f in features:
                if not f.get("geometry"):continue
                pr=f["properties"];g=shape(f["geometry"])
                if not g.is_valid: g=g.buffer(0)
                name=pr.get("NOMBRE_VER" if n else "Nombre_centro_poblado")
                if not g.is_empty:add(name or "",f"CNMH_DANE_{n}",pr[oid],g,"polygon" if n else "point")
            status[str(n)]={"status":"success","features":len(features)}
        except Exception as e:
            status[str(n)]={"status":"unavailable","error":type(e).__name__}
    add("El Astillero","GeoNames","3684957",Point(-73.81137,7.19811),"point")
    write(OUT/"north_area_evidence.csv",rows,["name","source","reference","kind","offset_m","representative_projection_km","rail_lon","rail_lat","rail_intervals_km","crossings_in_area","status"])
    (OUT/"north_area_evidence.geojson").write_text(json.dumps({"type":"FeatureCollection","features":geo},ensure_ascii=False,indent=2))
    (OUT/"north_area_status.json").write_text(json.dumps(status,indent=2))
    print("Northern area source status",json.dumps(status),"nearby records",len(rows))
if __name__=="__main__":main()
