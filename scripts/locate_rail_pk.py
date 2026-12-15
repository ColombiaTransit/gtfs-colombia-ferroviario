"""Locate historical rail references on reconstructed tracks.
Only research candidates; bridge sites and kilometer hypotheses are NOT boarding points.
"""
import csv
import json
import math
from pathlib import Path
from shapely.geometry import shape, Point, mapping
from shapely.ops import transform, substring

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/corridor"
SX=111320*math.cos(math.radians(7))
SY=110574
def xy(x,y,z=None): return x*SX,y*SY
def ll(x,y,z=None): return x/SX,y/SY
def read(p):
    with p.open(encoding="utf-8") as f: return list(csv.DictReader(f))
def write(p,rows,fields):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def main():
    refs=read(ROOT/"research/coopsercol/rail_reference_pk.csv")
    features=json.loads((OUT/"route_shapes.geojson").read_text())["features"]
    shapes={f["properties"]["route_id"]:transform(xy,shape(f["geometry"])) for f in features}
    matches=read(OUT/"station_matches.csv")
    route_specs=[("south","R01-grecia",441.932,327.675),("north","R03",441.932,516.490)]
    points=[]; geom=[]; calibrations=[]
    for corridor,rid,pk0,pk1 in route_specs:
        line=shapes[rid]; length=line.length
        expected=abs(pk1-pk0)*1000
        if abs(length-expected)>1500: raise ValueError(f"{rid}: length discrepancy {length-expected:.1f}m")
        sign=1 if pk1>pk0 else -1
        lo,hi=sorted([pk0,pk1])
        def nominal(pk): return (pk-pk0)/(pk1-pk0)*length
        # Independently located actual railway stations serve as cross-checks.
        # Avoid noisy village centroids, historical gazetteers, and ambiguous stations.
        anchors=[(pk0,0.0),(pk1,length)]
        for r in refs:
            pk=float(r["pk_km"])
            if not lo<pk<hi or r["kind"]!="station": continue
            opts=[]
            for m in matches:
                if m["station_id"]!=r["station_id"] or m["source"] not in ("OSM","UPIT") or float(m["score"])<85: continue
                p=Point(xy(float(m["lon"]),float(m["lat"])))
                off=line.distance(p); along=line.project(p)
                if off<=150 and abs(along-nominal(pk))<=1200:
                    opts.append((off,abs(along-nominal(pk)),along,m))
            if opts:
                off,residual,along,m=min(opts,key=lambda x:(x[0],x[1]))
                anchors.append((pk,along))
                calibrations.append({"corridor":corridor,"station_id":r["station_id"],"pk_km":pk,"source":m["source"],"offset_m":round(off,1),"nominal_residual_m":round(residual,1)})
        anchors.sort(key=lambda t:sign*t[0])
        if any(b[1]<=a[1] for a,b in zip(anchors,anchors[1:])): raise ValueError("Nonmonotonic calibration anchors")
        def position(pk):
            for (p0,d0),(p1,d1) in zip(anchors,anchors[1:]):
                if min(p0,p1)<=pk<=max(p0,p1):
                    return d0+(d1-d0)*(pk-p0)/(p1-p0)
            raise ValueError(f"Outside PK range {pk}")
        def add(sid,pk,kind,method,src,lo_pk=None,hi_pk=None):
            d=position(pk);p=transform(ll,line.interpolate(d))
            r={"station_id":sid,"corridor":corridor,"pk_km":round(pk,3),"kind":kind,
               "method":method,"source_id":src,"lon":round(p.x,7),"lat":round(p.y,7),"distance_along_km":round(d/1000,3),
               "min_pk_km":lo_pk,"max_pk_km":hi_pk,"status":"research_candidate_not_verified_boarding"}
            points.append(r)
            geom.append({"type":"Feature","properties":r,"geometry":mapping(p)})
            if lo_pk is not None:
                interval=transform(ll,substring(line,*sorted([position(lo_pk),position(hi_pk)])))
                geom.append({"type":"Feature","properties":{**r,"kind":"search_interval"},"geometry":mapping(interval)})
        for r in refs:
            pk=float(r["pk_km"])
            if lo<=pk<=hi:
                add(r["station_id"],pk,r["kind"],"calibrated_chainage",r["source_id"])
        if corridor=="south":
            # 2017 ordered pattern: KM28 before San Juan southbound; KM19 after.
            # Assuming labels increase linearly with national PK, San Juan PK
            # 354.148 implies 326.148 < local zero < 335.148.
            # Search intervals ONLY, not exact locations.
            local_zero_min=354.148-28
            local_zero_max=354.148-19
            # MinTIC Res. 2752/2019, table locality 5135, coordinates of the
            # named settlement (not a platform). Independently project it onto rail.
            loc=Point(xy(-74.1782577,6.564857959))
            offset=line.distance(loc); along=line.project(loc)
            observed_pk=None
            for (p0,d0),(p1,d1) in zip(anchors,anchors[1:]):
                if d0<=along<=d1:
                    observed_pk=p0+(p1-p0)*(along-d0)/(d1-d0)
                    break
            narrowed=False
            if observed_pk is not None and offset<=500:
                zero=observed_pk-28
                if local_zero_min<=zero<=local_zero_max:
                    # +/- 1 km is an explicit modelling scenario, not a confidence interval;
                    # named localities and historic kilometer labels may not coincide.
                    local_zero_min=max(local_zero_min,zero-1)
                    local_zero_max=min(local_zero_max,zero+1)
                    narrowed=True
                print("KM28 official locality offset_m",round(offset,1),"projected_PK",round(observed_pk,3),"zero_hypothesis",round(zero,3),"narrowed",narrowed)
            for km in (38,32,28,19):
                a,b=local_zero_min+km,local_zero_max+km
                if not lo<=a<=b<=hi: continue
                mid=observed_pk if narrowed and km==28 else (a+b)/2
                add(f"km{km}",mid,"local_km_hypothesis","mintic_locality_conditioned_interval" if narrowed else "stop_order_bounded_search_interval","mintic_2019_km28" if narrowed else "uis_2017",round(a,3),round(b,3))
    write(OUT/"rail_pk_candidates.csv",points,["station_id","corridor","pk_km","kind","method","source_id","lon","lat","distance_along_km","min_pk_km","max_pk_km","status"])
    write(OUT/"rail_pk_calibration.csv",calibrations,["corridor","station_id","pk_km","source","offset_m","nominal_residual_m"])
    (OUT/"rail_pk_candidates.geojson").write_text(json.dumps({"type":"FeatureCollection","features":geom},ensure_ascii=False,indent=2))
    print("PK references:",len(points),"calibration anchors:",len(calibrations))
    for r in points: print("PK candidate",r["station_id"],r["kind"],r["pk_km"],r["lat"],r["lon"],r["min_pk_km"],r["max_pk_km"])
if __name__=="__main__": main()
