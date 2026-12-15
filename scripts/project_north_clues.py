"""Project documented northern locality clues; do not infer boarding points."""
import json,csv
from pathlib import Path
from shapely.geometry import shape,Point,box,mapping
from shapely.ops import transform
from locate_rail_pk import xy,ll
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
def main():
    features=json.loads((OUT/"route_shapes.geojson").read_text())["features"]
    line=transform(xy,shape(next(f["geometry"] for f in features if f["properties"]["route_id"]=="R03")))
    # CAS 2023 discharge point, not the recreation centre entrance or station.
    clues=[("cafaba","cas_cafaba_2023","property_discharge_point",Point(-73-50/60-49.30/3600,7+6/60+.62/3600)),
           ("penjamo","penjamo_gazetteer","locality_point",Point(-73.84818,7.14293)),
           ("campo-gala","humboldt_gala","mixed_vereda_study_bbox",box(-73.881,7.086,-73.865,7.109))]
    result=[]
    for sid,source,kind,g in clues:
        metric=transform(xy,g);near=metric.representative_point()
        along=line.project(near);point=transform(ll,line.interpolate(along))
        row={"station_id":sid,"source_id":source,"kind":kind,"distance_from_source_area_m":round(line.distance(metric),1),"representative_projection_km":round(along/1000,3),"projected_lon":round(point.x,7),"projected_lat":round(point.y,7),"status":"locality_clue_not_boarding"}
        result.append({"type":"Feature","properties":row,"geometry":mapping(g)})
        print("North clue",json.dumps(row,ensure_ascii=False))
    (OUT/"north_locality_clues.geojson").write_text(json.dumps({"type":"FeatureCollection","features":result},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
