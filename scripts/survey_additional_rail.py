"""Find mapped continuous corridors and alternative station/siding evidence.
Produces review GeoJSON only: no invented boarding points or frequency."""
import csv,json,math,os,time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import networkx as nx
from shapely.geometry import Point,LineString,mapping
from shapely.ops import transform
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/rail_survey"
def fetch(bbox,allow=False):
    ep=os.environ["OVERPASS_URL"].rstrip("/")
    if not ep.endswith("/interpreter"):ep+="/interpreter"
    query='[out:json][timeout:75];(way["railway"~"^(rail|narrow_gauge'+('|disused' if allow else '')+')$"]('+bbox+');'
    if allow:query+='way["disused:railway"="rail"]('+bbox+');'
    query+='nwr["railway"~"^(station|halt|platform|switch)$"]('+bbox+');nwr["name"~"Nazaret|Fernandez|Fernández|Brujit|Bruja|Corrales|Peña Blanca",i]('+bbox+'););out body geom;'
    req=Request(ep,data=urlencode({"data":query}).encode(),headers={"User-Agent":"ColombiaTransit rail survey"})
    with urlopen(req,timeout=85) as r:data=json.load(r)
    if not data.get("elements"):raise ValueError("Empty Overpass response")
    return data["elements"]
def xy(x,y,z=None):return x*110900,y*110574
def ll(x,y,z=None):return x/110900,y/110574
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    spec=json.loads((ROOT/"research/tourist_rail/coverage_survey.json").read_text())
    allf=[];results=[]
    for g in spec["groups"]:
        try:
            es=fetch(g["bbox"],g["allow_disused"]);graph=nx.Graph();coords={}
            for e in es:
                tags=e.get("tags",{})
                if e["type"]!="way" or not (tags.get("railway") in ("rail","narrow_gauge","disused") or tags.get("disused:railway")=="rail"):continue
                if not g["allow_disused"] and (tags.get("railway")=="disused" or tags.get("disused")=="yes" or tags.get("abandoned")=="yes"):continue
                nodes=e.get("nodes",[]);pts=[(p["lon"],p["lat"]) for p in e.get("geometry",[])]
                if len(nodes)!=len(pts):continue
                coords.update(zip(nodes,pts))
                for a,b in zip(nodes,nodes[1:]):
                    d=math.dist(xy(*coords[a]),xy(*coords[b]))
                    if d:graph.add_edge(a,b,weight=d*(1.4 if tags.get("service") else 1))
            candidates=[]
            for e in es:
                tags=e.get("tags",{})
                if not tags.get("name"):continue
                if e["type"]=="node":pt=Point(e["lon"],e["lat"])
                elif e.get("geometry"):pt=LineString([(p["lon"],p["lat"]) for p in e["geometry"]]).centroid
                else:continue
                candidates.append({"id":f'{e["type"]}/{e["id"]}',"name":tags["name"],"railway":tags.get("railway",""),"lon":pt.x,"lat":pt.y})
            (OUT/(g["id"]+"_named_features.json")).write_text(json.dumps(candidates,ensure_ascii=False,indent=2))
            anchors={};review=[]
            for s in g["stops"]:
                p=Point(xy(s["lon"],s["lat"]))
                def edge_item(e):
                    a,b=e;line=LineString([xy(*coords[a]),xy(*coords[b])]);return line.distance(p),a,b,line
                off,a,b,line=min((edge_item(e) for e in graph.edges),key=lambda x:x[0])
                d=line.project(p);near=line.interpolate(d);q=ll(near.x,near.y)
                status="search_anchor_only"
                review.append({"id":s["id"],"source":s["source"],"kind":s["kind"],"offset_m":round(off,1),"rail_lon":q[0],"rail_lat":q[1],"status":status})
                if off>s["max_offset_m"]:continue
                if d<.01:n=a
                elif line.length-d<.01:n=b
                else:
                    n="anchor:"+s["id"];coords[n]=q;weight=graph.edges[a,b]["weight"];graph.remove_edge(a,b);graph.add_edge(a,n,weight=weight*d/line.length);graph.add_edge(n,b,weight=weight*(line.length-d)/line.length)
                anchors[s["id"]]=n
            for a,b in g["paths"]:
                try:
                    path=nx.shortest_path(graph,anchors[a],anchors[b],weight="weight");line=LineString([coords[n] for n in path]);km=transform(xy,line).length/1000
                    props={"group":g["id"],"from":a,"to":b,"length_km":round(km,3),"status":"candidate_physical_rail_not_verified_boarding_or_service"}
                    allf.append({"type":"Feature","properties":props,"geometry":mapping(line)});print("Rail corridor candidate",json.dumps(props))
                except (KeyError,nx.NetworkXNoPath) as e:print("No candidate path",g["id"],a,b,type(e).__name__)
            results.append({"group":g["id"],"status":"survey_completed","named_features":len(candidates),"anchors":review})
        except Exception as e:
            results.append({"group":g["id"],"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]})
    (OUT/"candidate_corridors.geojson").write_text(json.dumps({"type":"FeatureCollection","features":allf},indent=2))
    (OUT/"survey_status.json").write_text(json.dumps(results,indent=2));print("Rail survey status",json.dumps(results))
if __name__=="__main__":main()
