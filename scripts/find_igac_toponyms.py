"""Find official IGAC toponyms near historic COOPSERCOL stops.
Geographic names and projected rail points are evidence, not confirmed boarding sites.
"""
import csv
import json
import re
import unicodedata
from pathlib import Path
from shapely.geometry import Point, shape, mapping
from shapely.ops import transform
from urllib.parse import urlencode
from urllib.request import urlopen, Request
def fetch(url, params):
    with urlopen(Request(url+"?"+urlencode(params),headers={"User-Agent":"ColombiaTransit rail research"}),timeout=30) as r:
        data=json.load(r)
    if "error" in data: raise ValueError(str(data["error"]))
    return data
from locate_rail_pk import xy,ll

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
LAYER="https://mapas.igac.gov.co/server/rest/services/carto/nombresgeograficos/MapServer/0"

def norm(s):
    return " ".join(re.sub(r"[^a-z0-9 ]"," ",unicodedata.normalize("NFKD",str(s).lower()).encode("ascii","ignore").decode()).split())

def name_score(name, aliases):
    n=norm(name)
    for a in aliases:
        a=norm(a)
        if n==a: return 100
        if len(a)>3 and " "+a+" " in " "+n+" ": return 80
    return 0

def read(p):
    with p.open(encoding="utf-8") as f: return list(csv.DictReader(f))

def download():
    query=LAYER+"/query"
    terms=["CAFABA","BOHORQUEZ","BOHÓRQUEZ","REPRESA","GALA","RANCHO NUEVO","PENJAMO","PÉNJAMO","RODEO","ASTILLEROS","JERINGA","GARCIA CADENA","GARCÍA CADENA","COLORADA","OPON","OPÓN","VALENZUELA","KILOMETRO","KILÓMETRO","KM","CARRILERA"]
    where=" OR ".join("UPPER("+field+") LIKE '%"+term+"%'" for term in terms for field in ("NGNPrincip","NGNAlterno"))
    params={"where":where,"geometry":"-74.50,6.43,-73.52,7.65","geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects"}
    ids=fetch(query,{**params,"returnIdsOnly":"true","f":"json"})
    expected=sorted(set(ids["objectIds"]))
    features=[]
    for i in range(0,len(expected),150):
        batch=expected[i:i+150]
        r=fetch(query,{"objectIds":",".join(map(str,batch)),"outFields":"OBJECTID,NGIdentif,NGNPrincip,NGNAlterno,NGCategori,NGSubcateg,NGEstado,NGFuente","returnGeometry":"true","returnZ":"false","outSR":4326,"f":"geojson"})
        if r.get("type")!="FeatureCollection": raise ValueError("Invalid IGAC GeoJSON")
        features.extend(r["features"])
    if sorted(f["properties"]["OBJECTID"] for f in features)!=expected: raise ValueError("Incomplete IGAC object IDs")
    return features

def main():
    features=download()
    print("IGAC toponyms in bounding box:",len(features))
    # Do not publish full downloaded layer; keep only relevant results in research artifact.
    routes={f["properties"]["route_id"]:transform(xy,shape(f["geometry"])) for f in json.loads((OUT/"route_shapes.geojson").read_text())["features"]}
    patterns=read(ROOT/"research/coopsercol/historical_stop_patterns.csv")
    references=read(OUT/"rail_pk_candidates.csv")
    pk={r["station_id"]:r for r in references}
    aliases={
        "cafaba":["cafaba","jose joaquin bohorquez"],
        "represa":["represa","represa san silvestre"],
        "campo-gala":["campo gala"],
        "rancho-nuevo":["rancho nuevo"],
        "penjamo":["penjamo","penjamo i","penjamo ii"],
        "el-rodeo":["el rodeo","astilleros"],
        "cano-jeringa":["cano jeringa","jeringa"],
        "garcia-cadena":["garcia cadena"],
        "la-colorada":["la colorada","colorada"],
        "opon":["opon","el opon"],
        "km19":["km 19","km19","kilometro 19"],
        "km28":["km 28","km28","kilometro 28"],
        "km32":["km 32","km32","kilometro 32"],
        "km38":["km 38","km38","kilometro 38"],
        "eloy-valenzuela":["eloy valenzuela"],
    }
    # For north use the actual Garcia Cadena corridor (not entire San Rafael route).
    by_id={r["station_id"]:r for r in patterns}
    targets={k:by_id[k]["historical_route_id"] for k in aliases if k in by_id}
    targets["eloy-valenzuela"]="UIS-1"
    output=[]; geo=[]; km_zero=[]
    for sid,pattern in targets.items():
        rid="R03" if pattern=="UIS-1" else "R01-grecia"
        line=routes[rid]
        if sid=="eloy-valenzuela": rid="R03"
        for f in features:
            props=f["properties"]
            names=[props.get("NGNPrincip") or "",props.get("NGNAlterno") or ""]
            score=max(name_score(name,aliases[sid]) for name in names)
            if not score or not f.get("geometry"): continue
            p=shape(f["geometry"])
            if p.geom_type!="Point": continue
            m=transform(xy,p); offset=line.distance(m); along=line.project(m)
            if offset>2500: continue
            if pattern=="UIS-1" and sid!="eloy-valenzuela" and "garcia-cadena" in pk and along>float(pk["garcia-cadena"]["distance_along_km"])*1000+1000: continue
            # PK is a corridor-wide approximation here; calibrated PK references
            # remain separately available for exact infrastructure chainage.
            approximate_pk=441.932+(1 if rid=="R03" else -1)*along/line.length*(74.558 if rid=="R03" else 114.257)
            interval_ok=""
            if sid.startswith("km") and sid in pk:
                low=float(pk[sid]["min_pk_km"]); high=float(pk[sid]["max_pk_km"])
                interval_ok=low-.5<=approximate_pk<=high+.5
                if interval_ok and offset<=500:
                    km_zero.append({"station_id":sid,"objectid":props["OBJECTID"],"implied_local_zero_pk":round(approximate_pk-int(sid[2:]),3),"offset_m":round(offset,1)})
            snapped=transform(ll,line.interpolate(along))
            row={"station_id":sid,"route_id":rid,"objectid":props["OBJECTID"],"name":names[0],"alternate":names[1],"category":props.get("NGCategori"),"subcategory":props.get("NGSubcateg"),"name_score":score,"source_lon":round(p.x,7),"source_lat":round(p.y,7),"rail_lon":round(snapped.x,7),"rail_lat":round(snapped.y,7),"offset_m":round(offset,1),"distance_along_km":round(along/1000,3),"approx_pk":round(approximate_pk,3),"within_km_search_interval":interval_ok,"status":"toponym_not_verified_boarding"}
            output.append(row)
            geo.append({"type":"Feature","properties":row,"geometry":mapping(p)})
    output.sort(key=lambda r:(r["station_id"],-r["name_score"],r["offset_m"]))
    fields=["station_id","route_id","objectid","name","alternate","category","subcategory","name_score","source_lon","source_lat","rail_lon","rail_lat","offset_m","distance_along_km","approx_pk","within_km_search_interval","status"]
    with (OUT/"igac_stop_candidates.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(output)
    (OUT/"igac_stop_candidates.geojson").write_text(json.dumps({"type":"FeatureCollection","features":geo},ensure_ascii=False,indent=2))
    (OUT/"igac_km_zero_hypotheses.json").write_text(json.dumps(km_zero,ensure_ascii=False,indent=2))
    for sid in targets:
        rows=[r for r in output if r["station_id"]==sid]
        print("IGAC match",sid,len(rows),json.dumps(rows[:3],ensure_ascii=False))
    print("IGAC matched names",len({r["station_id"] for r in output}),"of",len(targets),"candidate points",len(output))
    print("Local KM zero hypotheses",json.dumps(km_zero))

if __name__=="__main__": main()
