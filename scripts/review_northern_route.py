"""Northern historical route review: source points and conditional search ranges."""
import csv,json
from pathlib import Path
from shapely.geometry import shape, mapping, Point
from shapely.ops import transform, substring
from locate_rail_pk import xy,ll

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
def read(path):
    with path.open(encoding="utf-8") as f: return list(csv.DictReader(f))

def main():
    route=next(f for f in json.loads((OUT/"route_shapes.geojson").read_text())["features"] if f["properties"]["route_id"]=="R03")
    full=transform(xy,shape(route["geometry"]))
    pk={r["station_id"]:r for r in read(OUT/"rail_pk_candidates.csv") if r["corridor"]=="north"}
    end=float(pk["garcia-cadena"]["distance_along_km"])*1000
    line=substring(full,0,end)
    if not 28_000<=line.length<=32_000: raise ValueError("García Cadena route disagrees with historic 30 km")
    clues={f["properties"]["station_id"]:f["properties"] for f in json.loads((OUT/"north_locality_clues.geojson").read_text())["features"]}
    # Northern PK calibration has endpoint anchors only; infrastructure PKs
    # are projected proportionally, not claimed as surveyed boarding locations.
    def pk_dist(p): return (p-441.932)/(516.490-441.932)*full.length
    points={
      "barrancabermeja":(0,"approximate_terminal","OSM"),
      "cafaba":(float(clues["cafaba"]["representative_projection_km"])*1000,"property_discharge_projection","cas_cafaba_2023"),
      "campo-gala":(pk_dist(448.490),"documented_crossing","rail_study_2020"),
      "penjamo":(float(clues["penjamo"]["representative_projection_km"])*1000,"weak_locality_projection","penjamo_gazetteer"),
      "cano-jeringa":(float(pk["cano-jeringa"]["distance_along_km"])*1000,"bridge_reference","ani_tech_bridges"),
      "sogamoso":(float(pk["sogamoso"]["distance_along_km"])*1000,"station_reference","ani_tech_stations"),
      "garcia-cadena":(end,"station_reference","ani_tech_stations")
    }
    # Intervals describe conditional search areas between neighboring historical
    # names, not guaranteed locations. In particular Pénjamo is weak evidence.
    bounds={"represa":("cafaba","campo-gala"),"rancho-nuevo":("campo-gala","penjamo"),"el-rodeo":("penjamo","cano-jeringa")}
    rows=[];geo=[{"type":"Feature","properties":{"route_id":"UIS-1","status":"historic_geometry_not_current_service"},"geometry":mapping(transform(ll,line))}]
    for h in read(ROOT/"research/coopsercol/historical_stop_patterns.csv"):
        if h["historical_route_id"]!="UIS-1": continue
        sid=h["station_id"]
        row={"station_id":sid,"sequence":h["stop_sequence"],"name":h["source_name"],"method":"","source_id":"","distance_km":"","lon":"","lat":"","search_start_km":"","search_end_km":"","status":"not_verified_boarding"}
        if sid in points:
            d,method,source=points[sid];p=transform(ll,line.interpolate(d))
            row.update(method=method,source_id=source,distance_km=round(d/1000,3),lon=round(p.x,7),lat=round(p.y,7))
            geo.append({"type":"Feature","properties":row,"geometry":mapping(p)})
        else:
            a,b=bounds[sid]; lo,hi=points[a][0],points[b][0]
            if hi<=lo: raise ValueError("Inconsistent historical order: "+sid)
            row.update(method="conditional_order_interval",source_id="uis_2017",search_start_km=round(lo/1000,3),search_end_km=round(hi/1000,3))
            geo.append({"type":"Feature","properties":row,"geometry":mapping(transform(ll,substring(line,lo,hi)))})
        rows.append(row)
        print("North review",json.dumps(row,ensure_ascii=False))
    with (OUT/"north_stop_review.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    data={"type":"FeatureCollection","features":geo}
    (OUT/"north_stop_review.geojson").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print("Northern historical route km",round(line.length/1000,3),"point candidates",sum(bool(r["method"]!="conditional_order_interval") for r in rows),"search intervals",len(bounds))
    # Emit a compact, reproducible derived shape snapshot for repository review.
    # Only OSM-derived geometry, never the source server URL or raw UPIT data.
    snapshot={"type":"FeatureCollection","features":[{"type":"Feature","properties":{"route_id":"UIS-1","source":"OpenStreetMap contributors","licence":"ODbL","status":"historical_geometry_candidate"},"geometry":mapping(transform(ll,line))}]}
    print("NORTH_SHAPE_SNAPSHOT "+json.dumps(snapshot,separators=(",",":")))

if __name__=="__main__": main()
