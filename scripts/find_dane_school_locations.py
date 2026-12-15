"""Independent DANE SISE school-location corroboration, not passenger stops."""
import csv,json,re
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import transform
from find_igac_toponyms import fetch,norm,name_score,read
from locate_rail_pk import xy,ll

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
LAYER="https://geoportal.dane.gov.co/mparcgis/rest/services/Hosted/MapaAnalisisEspacialCDGE/FeatureServer/0/query"
ALIASES={
"cafaba":["cafaba","jose joaquin bohorquez"],"represa":["represa"],"campo-gala":["campo gala"],
"rancho-nuevo":["rancho nuevo"],"penjamo":["penjamo"],"el-rodeo":["el rodeo","astilleros"],
"cano-jeringa":["cano jeringa","jeringa"],"garcia-cadena":["garcia cadena"],
"la-colorada":["la colorada"],"opon":["opon"],"eloy-valenzuela":["eloy valenzuela"],
**{f"km{k}":[f"km {k}",f"km{k}",f"kilometro {k}",f"kilometro{k}",f"kilometro {k} de la carrilera"] for k in (19,28,32,38)}
}
def main():
    meta=fetch(LAYER,{"where":"id_municip IN ('68081','68190','68573','68575','05579','68655','68745')","returnIdsOnly":"true","f":"json"})
    ids=sorted(set(meta.get("objectIds") or []))
    if not ids: raise ValueError("DANE returned no school IDs")
    features=[]
    for i in range(0,len(ids),150):
        data=fetch(LAYER,{"objectIds":",".join(map(str,ids[i:i+150])),"outFields":"fid,cod_dane,nombre_ins,direccion,municipio,estado","returnGeometry":"true","outSR":4326,"f":"geojson"})
        if data.get("type")!="FeatureCollection": raise ValueError("Invalid DANE GeoJSON")
        features+=data["features"]
    if sorted(x["properties"]["fid"] for x in features)!=ids: raise ValueError("Incomplete DANE IDs")
    routes={f["properties"]["route_id"]:transform(xy,shape(f["geometry"])) for f in json.loads((OUT/"route_shapes.geojson").read_text())["features"]}
    pk={r["station_id"]:r for r in read(OUT/"rail_pk_candidates.csv")}
    north={"cafaba","represa","campo-gala","rancho-nuevo","penjamo","el-rodeo","cano-jeringa","garcia-cadena","eloy-valenzuela"}
    rows=[];geo=[]
    for f in features:
        if not f.get("geometry"): continue
        p=shape(f["geometry"])
        if p.geom_type!="Point" or not -75<p.x<-73 or not 6<p.y<8: continue
        props=f["properties"]
        for sid,aliases in ALIASES.items():
            text=[props.get("nombre_ins") or "",props.get("direccion") or ""]
            score=max(name_score(v,aliases) for v in text)
            if not score: continue
            line=routes["R03" if sid in north else "R01-grecia"]
            m=transform(xy,p);off=line.distance(m);along=line.project(m)
            if off>2500: continue
            if sid in north and sid!="eloy-valenzuela" and along>float(pk["garcia-cadena"]["distance_along_km"])*1000+1000: continue
            projected=transform(ll,line.interpolate(along))
            approx=441.932+(1 if sid in north else -1)*along/line.length*(74.558 if sid in north else 114.257)
            within=""
            if sid.startswith("km") and sid in pk:
                within=float(pk[sid]["min_pk_km"])-.5<=approx<=float(pk[sid]["max_pk_km"])+.5
            row={"station_id":sid,"source":"DANE_SISE","source_id":props["cod_dane"],"name":text[0],"address":text[1],"municipality":props.get("municipio"),"source_lon":round(p.x,7),"source_lat":round(p.y,7),"rail_lon":round(projected.x,7),"rail_lat":round(projected.y,7),"offset_m":round(off,1),"distance_along_km":round(along/1000,3),"approx_pk":round(approx,3),"within_km_search_interval":within,"status":"school_location_not_boarding"}
            rows.append(row);geo.append({"type":"Feature","properties":row,"geometry":mapping(p)})
    rows.sort(key=lambda r:(r["station_id"],r["offset_m"]))
    fields=["station_id","source","source_id","name","address","municipality","source_lon","source_lat","rail_lon","rail_lat","offset_m","distance_along_km","approx_pk","within_km_search_interval","status"]
    with (OUT/"dane_school_candidates.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    (OUT/"dane_school_candidates.geojson").write_text(json.dumps({"type":"FeatureCollection","features":geo},ensure_ascii=False,indent=2))
    print("DANE school locations",len(features),"matching candidates",len(rows))
    for sid in ALIASES:
        candidates=[r for r in rows if r["station_id"]==sid]
        if candidates: print("DANE match",sid,json.dumps(candidates[:3],ensure_ascii=False))
if __name__=="__main__": main()
