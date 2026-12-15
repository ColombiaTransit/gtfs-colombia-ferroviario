"""Research-only station matching and continuous OSM rail paths.
No station or track is treated as evidence of actual passenger operation.
"""
import argparse
import csv
import json
import time
import math
import os
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import networkx as nx
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, shape, box
from shapely.ops import transform, unary_union, substring

ROOT=Path(__file__).resolve().parents[1]
BBOX=(6.40,-74.70,7.85,-73.45)
# local metric approximation for a narrow corridor; research distances only
SX=111320*math.cos(math.radians(7))
SY=110574
def xy(lon,lat,z=None): return (lon*SX,lat*SY)
def norm(s): return " ".join(re.sub(r"[^a-z0-9 ]"," ",unicodedata.normalize("NFKD",str(s).lower()).encode("ascii","ignore").decode()).split())
def clean(s): return re.sub(r"^(estacion ferrea|estacion|paradero|apeadero|ferrocarril) ","",norm(s))
def match(a,b):
    a,b=clean(a),clean(b)
    if a==b: return 100
    if len(a)>4 and (" "+a+" ") in (" "+b+" "): return 85
    return 0
def dump(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding="utf-8")
def csvout(p,rows,fields):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)

def overpass():
    endpoint=os.environ.get("OVERPASS_URL","").strip().rstrip("/")
    if not endpoint: raise SystemExit("OVERPASS_URL missing")
    if not endpoint.endswith("/interpreter"): endpoint+="/interpreter"
    b=",".join(map(str,BBOX))
    q=f'''[out:json][timeout:240];(
    way["railway"~"^(rail|light_rail|narrow_gauge)$"]({b});
    nwr["railway"~"^(station|halt|stop|platform)$"]({b});
    nwr["public_transport"~"^(station|stop_position|platform)$"]["train"="yes"]({b});
    nwr["place"~"^(hamlet|village|town|locality|neighbourhood|suburb)$"]["name"]({b});
    );out body geom;'''
    req=Request(endpoint,data=urlencode({"data":q}).encode(),headers={"User-Agent":"ColombiaTransit-rail-research"})
    last_error=None
    for attempt in range(3):
        try:
            with urlopen(req,timeout=90) as r: data=json.load(r)
            if not isinstance(data.get("elements"),list) or not data["elements"]:
                raise ValueError("Empty Overpass response")
            return data
        except Exception as e:
            last_error=e
            print("Overpass attempt",attempt+1,"failed:",type(e).__name__)
            if attempt<2: time.sleep(2**attempt)
    raise SystemExit("Overpass failed: "+type(last_error).__name__) from None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--upit",type=Path,default=Path("out/upit"))
    parser.add_argument("--out",type=Path,default=Path("out/corridor"))
    parser.add_argument("--osm-json",type=Path)
    args=parser.parse_args(); out=args.out;out.mkdir(parents=True,exist_ok=True)
    station_features=json.loads((args.upit/"stations.geojson").read_text())["features"]
    track_features=json.loads((args.upit/"tracks.geojson").read_text())["features"]
    osm=json.loads(args.osm_json.read_text()) if args.osm_json else overpass()
    dump(out/"osm_snapshot.json",osm)
    south,west,north,east=BBOX
    area=box(west,south,east,north)
    candidates=[]; inventory=[]
    for f in station_features:
        p=f["properties"]; g=shape(f["geometry"])
        if g.is_empty: continue
        pt=g.representative_point()
        labels=[str(v) for k,v in p.items() if isinstance(v,str) and re.search("nom|name|estaci",k,re.I)
                and not re.search("mun|dep|correg|vered|centro|localidad|pobl|sector|region|territ",k,re.I)]
        if not labels:
            # A schema without an identifiable name is not safe to match against.
            print("UPIT station name field missing:",list(p))
        # Never use municipality/department as a station alias.
        row={"source":"UPIT","id":str(f.get("id") or next((v for k,v in p.items() if k.lower() in ("objectid","fid")),len(inventory))),"names":" | ".join(labels),"lon":pt.x,"lat":pt.y}
        inventory.append(row)
        if area.covers(pt): candidates.append((row,labels))
    csvout(out/"upit_station_inventory.csv",inventory,["source","id","names","lon","lat"])
    graph=nx.Graph(); coords={}; rails=[]; bridge_nodes=[]
    for e in osm["elements"]:
        tags=e.get("tags",{})
        if e["type"]=="way" and tags.get("railway") in ("rail","light_rail","narrow_gauge"):
            # Exclude non-running tracks, but retain yards as possible station access.
            if tags.get("disused")=="yes" or tags.get("abandoned")=="yes": continue
            nodes=e.get("nodes",[]); geom=e.get("geometry",[])
            if len(nodes)!=len(geom): continue
            points=[(p["lon"],p["lat"]) for p in geom]
            coords.update(zip(nodes,points))
            for a,b in zip(nodes,nodes[1:]):
                weight=math.dist(xy(*coords[a]),xy(*coords[b]))
                if weight>0: graph.add_edge(a,b,weight=weight*(1.4 if tags.get("service") else 1))
            if len(points)>1:
                rail=LineString(points); rails.append(rail)
                # The video locates the boarding point before Puente Monumental,
                # not at the historic town station building. Identify the rail bridge
                # from OSM tags and the published bridge reference location.
                if tags.get("bridge") not in (None,"no") and transform(xy,rail).distance(Point(xy(-74.4003889,6.4822222)))<550:
                    bridge_nodes.extend(nodes)
        if tags.get("railway") in ("station","halt","stop","platform") or tags.get("train")=="yes" or tags.get("place"):
            source="OSM_LOCALITY" if tags.get("place") and tags.get("railway") not in ("station","halt","stop","platform") and tags.get("train")!="yes" else "OSM"
            labels=[tags[k] for k in ("name","official_name","alt_name","old_name","name:es") if tags.get(k)]
            if not labels: continue
            if "lon" in e: p=(e["lon"],e["lat"])
            elif e.get("geometry"): 
                points=[(x["lon"],x["lat"]) for x in e["geometry"]];p=LineString(points).centroid.coords[0] if len(points)>1 else points[0]
            else: continue
            candidates.append(({"source":source,"id":e["type"]+"/"+str(e["id"]),"names":" | ".join(labels),"lon":p[0],"lat":p[1]},labels))
    # Explicit geographic leads, NOT passenger boarding coordinates.
    anchors=[
        ("Puerto Berrío","OSM way 617596895 (historic station building)",-74.40094,6.48643),
        ("San Rafael de Lebrija","OSM node 703523760 (town centre)",-73.5764,7.60744),
        ("Cuatro Bocas","historical gazetteer station", -73.85389,6.97417),
        ("La Vizcaína","historical gazetteer station",-73.85917,6.87750),
    ]
    for name,aid,lon,lat in anchors:
        candidates.append(({"source":"REFERENCE_ANCHOR","id":aid,"names":name,"lon":lon,"lat":lat},[name]))
    if not graph: raise SystemExit("No rail graph returned")
    nodes=list(graph); tree=cKDTree([xy(*coords[n]) for n in nodes])
    refs=list(csv.DictReader((ROOT/"research/coopsercol/stations.csv").open()))
    matches=[]; options={}
    for ref in refs:
        sid=ref["station_id"]; options[sid]=[]
        for row,labels in candidates:
            aliases={"san-rafael":["San Rafael"],"vizcaina":["Vizcaína"],"montoyas":["Montoyas"],
                 "sogamoso":["Sogamoso"],"pullpapel":["Pulpapel"]}
            score=max([match(n,x) for n in [ref["name"],*aliases.get(sid,[])] for x in labels] or [0])
            if row["source"]=="REFERENCE_ANCHOR" and score: score=70
            if row["source"]=="OSM_LOCALITY" and score: score=60
            if not score: continue
            dist,idx=tree.query(xy(row["lon"],row["lat"]))
            r={**row,"station_id":sid,"reference_name":ref["name"],"score":score,"track_distance_m":round(float(dist),1),"track_node":nodes[int(idx)]}
            matches.append(r)
            if dist<=(1200 if row["source"]=="REFERENCE_ANCHOR" else 750 if row["source"]=="OSM_LOCALITY" else 400): options[sid].append(r)
        options[sid].sort(key=lambda r:(-r["score"],r["track_distance_m"],r["source"]!="OSM"))
        print("station",sid,"matches",len(options[sid]),"best",options[sid][0] if options[sid] else None)
    csvout(out/"station_matches.csv",matches,["station_id","reference_name","source","id","names","lon","lat","score","track_distance_m","track_node"])
    # Compare OSM paths with all UPIT lines within corridor, never connect disconnected components with fabricated straight edges.
    official=[]
    for f in track_features:
        g=shape(f["geometry"])
        if g.intersects(area): official.append(transform(xy,g.intersection(area)))
    official_union=unary_union(official) if official else None
    routes=[("R01-grecia","grecia"),("R01-puerto-berrio","puerto-berrio"),("R01-puerto-berrio-maneuver","puerto-berrio"),("R02","carare"),("R03","san-rafael")]
    result=[]; features=[]; projected=[]
    bridge_west=min(set(bridge_nodes),key=lambda n:coords[n][0]) if bridge_nodes else None
    for rid,end in routes:
        possible=[]
        for a in options["barrancabermeja"][:5]:
            for b in options[end][:5]:
                try:
                    if end=="puerto-berrio":
                        terminal=bridge_west if bridge_west is not None else b["track_node"]
                        # 2017 passenger corridor is 110 km. The 2023 video describes
                        # a reversal trip in preparation for return service; passenger
                        # carriage on that detour is not established.
                        if rid.endswith("-maneuver"):
                            via=options["grecia"][0]["track_node"] if options["grecia"] else None
                            if via is None: continue
                            first=nx.shortest_path(graph,a["track_node"],via,weight="weight")
                            second=nx.shortest_path(graph,via,terminal,weight="weight")
                            if len(second)<2: continue
                            path=first+second[1:]
                        else:
                            path=nx.shortest_path(graph,a["track_node"],terminal,weight="weight")
                        if len(path)<2: continue
                        line=LineString([coords[n] for n in path]); metric=transform(xy,line)
                        if bridge_west is not None:
                            if metric.length<=100: continue
                            metric=substring(metric,0,metric.length-100)
                            line=LineString([(x/SX,y/SY) for x,y in metric.coords])
                    else:
                        path=nx.shortest_path(graph,a["track_node"],b["track_node"],weight="weight")
                        if len(path)<2: continue
                        line=LineString([coords[n] for n in path]); metric=transform(xy,line)
                except nx.NetworkXNoPath: continue
                if metric.length<1000: continue
                # Reject a municipality match or a nearby but different terminal.
                if end=="puerto-berrio" and math.dist(xy(b["lon"],b["lat"]),xy(-74.40094,6.48643))>1800: continue
                if end=="san-rafael" and math.dist(xy(b["lon"],b["lat"]),xy(-73.5764,7.60744))>2000: continue
                rank=(200-a["score"]-b["score"],a["track_distance_m"]+b["track_distance_m"],metric.length)
                possible.append((rank,a,b,line,metric))
        if not possible:
            result.append({"route_id":rid,"status":"unresolved","reason":"missing endpoint or no continuous OSM rail path"})
            continue
        _,a,b,line,metric=min(possible,key=lambda x:x[0])
        sample=[metric.interpolate(d) for d in range(0,int(metric.length)+1,250)]
        distances=sorted(p.distance(official_union) for p in sample) if official_union and not official_union.is_empty else []
        r={"route_id":rid,"status":"geometry_candidate","length_km":round(metric.length/1000,3),
           "origin":a["id"],"destination":b["id"],"destination_source":b["source"],"destination_track_snap_m":b["track_distance_m"],
           "origin_track_coordinates":list(line.coords[0]),"destination_track_coordinates":list(line.coords[-1]),
           "via_grecia":rid.endswith("-maneuver"),"passenger_shape_status":"operational_maneuver_alternative" if rid.endswith("-maneuver") else "research_candidate",
           "terminal_method":("100m before OSM rail bridge; video-based estimate" if bridge_west is not None else "track node near historic station; approximate") if end=="puerto-berrio" else "matched station","upit_median_offset_m":round(distances[len(distances)//2],1) if distances else None,
           "upit_p95_offset_m":round(distances[int(.95*(len(distances)-1))],1) if distances else None}
        result.append(r)
        features.append({"type":"Feature","properties":r,"geometry":{"type":"LineString","coordinates":list(line.coords)}})
        for sid,opts in options.items():
            for opt in opts:
                p=Point(xy(opt["lon"],opt["lat"]))
                offset=metric.distance(p)
                if offset<=(750 if opt["source"]=="OSM_LOCALITY" else 400):
                    projected.append({"route_id":rid,"station_id":sid,"source":opt["source"],"id":opt["id"],"name":opt["names"],
                                      "distance_along_km":round(metric.project(p)/1000,3),"offset_m":round(offset,1)})
    csvout(out/"route_station_candidates.csv",sorted(projected,key=lambda r:(r["route_id"],r["distance_along_km"])),["route_id","station_id","source","id","name","distance_along_km","offset_m"])
    # Chainage interpolation is a separate register: never used as a confirmed stop.
    pk={r["station_id"]:float(r["pk_km"]) for r in refs if r["pk_km"]}
    estimates=[]
    end_ids=dict(routes)
    for f in features:
        rid=f["properties"]["route_id"]; end=end_ids[rid]
        if end not in pk: continue
        line=shape(f["geometry"]); m=transform(xy,line)
        start_pk,end_pk=pk["barrancabermeja"],pk[end]
        if abs(m.length/1000-abs(end_pk-start_pk))>3: continue
        for sid,k in pk.items():
            fraction=(k-start_pk)/(end_pk-start_pk)
            if 0<fraction<1:
                point=m.interpolate(fraction,normalized=True)
                estimates.append({"route_id":rid,"station_id":sid,"pk_km":k,"lon":point.x/SX,"lat":point.y/SY,"status":"chainage_estimate_not_passenger_stop"})
    csvout(out/"chainage_candidates.csv",estimates,["route_id","station_id","pk_km","lon","lat","status"])
    # Retain ordered historical occurrences separately, including unresolved ones.
    historical=list(csv.DictReader((ROOT/"research/coopsercol/historical_stop_patterns.csv").open()))
    route_map={"UIS-1":"R03","UIS-2":"R01-puerto-berrio","UIS-3":"R02"}
    by_route={}
    for r in projected:
        by_route.setdefault((r["route_id"],r["station_id"]),[]).append(r)
    hist_review=[]
    for h in historical:
        rid=route_map[h["historical_route_id"]]
        found=by_route.get((rid,h["station_id"]),[])
        if found:
            for r in found:
                hist_review.append({**h,"reference_route":rid,"match_status":"geographic_candidate",
                    "candidate_source":r["source"],"candidate_id":r["id"],"distance_along_km":r["distance_along_km"],"offset_m":r["offset_m"]})
        else:
            hist_review.append({**h,"reference_route":rid,"match_status":"unresolved"})
    csvout(out/"historical_stop_review.csv",hist_review,["historical_route_id","stop_sequence","station_id","source_name","source_id","year","status","reference_route","match_status","candidate_source","candidate_id","distance_along_km","offset_m"])
    print("Historical stop review:",len(historical),"occurrences,",sum(1 for h in historical if by_route.get((route_map[h["historical_route_id"]],h["station_id"]))),"with geographic candidates")
    dump(out/"route_shapes.geojson",{"type":"FeatureCollection","features":features})
    dump(out/"summary.json",{"upit_station_count":len(inventory),"upit_track_count":len(track_features),"osm_graph_nodes":graph.number_of_nodes(),"osm_graph_edges":graph.number_of_edges(),"station_matches":len(matches),"routes":result,"attribution":"OpenStreetMap contributors (ODbL); UPIT"})
    print((out/"summary.json").read_text())
    print("Station candidates and routes are infrastructure evidence, not confirmed passenger services.")

if __name__=="__main__": main()
