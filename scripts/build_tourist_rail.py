"""Build current tourist rail research GTFS using continuous mapped rail paths.
Separate from COOPSERCOL and UPIT. No fabricated straight-line shapes.
"""
import argparse
import csv, io, json, math, os, time, zipfile
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/tourist"
DATA=json.loads((ROOT/"research/tourist_rail/services_2026.json").read_text())
STOPS={s["id"]:s for s in DATA["stops"]}
def seconds(t):
    h,m=map(int,t.split(":"));assert 0<=h<48 and 0<=m<60
    return h*3600+m*60
def check():
    ids=set()
    for s in DATA["services"]:
        assert s["source"] in DATA["sources"]
        assert s["id"] not in ids;ids.add(s["id"])
        c=s["calendar"];assert date.fromisoformat(c["start"])<=date.fromisoformat(c["end"])
        assert all(c["start"]<=d<=c["end"] for d in c["exclude"])
        for t in s["trips"]:
            last=-1
            for sid,arr,dep,pick,drop in t["stops"]:
                assert sid in STOPS and pick in (0,1) and drop in (0,1)
                assert last<=seconds(arr)<=seconds(dep)
                last=seconds(dep)
    print("Schedule evidence:",len(DATA["services"]),"services,",sum(len(s["trips"]) for s in DATA["services"]),"trip patterns,",len(STOPS),"station references,",len(DATA["pending_services"]),"pending Paz del Río patterns")
def xy(p):return (p[0]*110900,p[1]*110574)
def distance(a,b):return math.dist(xy(a),xy(b))
def rail_graph(bbox):
    import networkx as nx
    endpoint=os.environ["OVERPASS_URL"].rstrip("/")
    if not endpoint.endswith("/interpreter"):endpoint+="/interpreter"
    q='[out:json][timeout:90];way["railway"~"^(rail|narrow_gauge)$"]('+bbox+');out body geom;'
    req=Request(endpoint,data=urlencode({"data":q}).encode(),headers={"User-Agent":"ColombiaTransit rail research"})
    for i in range(3):
        try:
            with urlopen(req,timeout=100) as r:data=json.load(r)
            if not data.get("elements"):raise ValueError("Empty OSM data")
            break
        except Exception as e:
            print("Tourist Overpass attempt",i+1,type(e).__name__)
            if i==2:raise
            time.sleep(2**i)
    graph=nx.Graph();coords={}
    for e in data["elements"]:
        tags=e.get("tags",{})
        if tags.get("disused")=="yes" or tags.get("abandoned")=="yes":continue
        nodes=e.get("nodes",[]);points=[(p["lon"],p["lat"]) for p in e.get("geometry",[])]
        if len(nodes)!=len(points):continue
        coords.update(zip(nodes,points))
        for a,b in zip(nodes,nodes[1:]):
            d=distance(coords[a],coords[b])
            if d:graph.add_edge(a,b,weight=d*(1.4 if tags.get("service") else 1))
    return graph,coords
def snapshot_graph(snapshot, service_id):
    """Restore the reviewed OSM path segments for one seasonal service."""
    import networkx as nx

    graph = nx.Graph()
    coords = {}
    for feature in snapshot["features"]:
        if feature["properties"]["service_id"] != service_id:
            continue
        points = [tuple(point) for point in feature["geometry"]["coordinates"]]
        coords.update((point, point) for point in points)
        for start, end in zip(points, points[1:]):
            if start != end:
                graph.add_edge(start, end, weight=distance(start, end))
    if not graph or not nx.is_connected(graph):
        raise ValueError(f"{service_id}: missing or disconnected reviewed rail snapshot")
    return graph, coords


def build(s,graph,coords):
    import networkx as nx
    import holidays
    from shapely.geometry import LineString,Point
    from shapely.ops import substring
    # Snap to nearest edge, rather than a possibly distant node. Insert virtual
    # vertices, preserving the original graph so several stations can share an edge.
    graph=graph.copy();coords=dict(coords)
    used={row[0] for t in s["trips"] for row in t["stops"]}
    anchors={}
    for sid in sorted(used):
        st=STOPS[sid];p=Point(xy((st["lon"],st["lat"])))
        candidates=[]
        for a,b,e in graph.edges(data=True):
            edge=LineString([xy(coords[a]),xy(coords[b])])
            candidates.append((edge.distance(p),str(a),str(b),a,b,edge,e["weight"]))
        off,_,__,a,b,edge,weight=min(candidates,key=lambda x:x[:3])
        if off>150:raise ValueError(f"{sid}: station reference {off:.1f}m from active rail")
        d=edge.project(p);near=edge.interpolate(d)
        if d<.01:n=a
        elif edge.length-d<.01:n=b
        else:
            n="station:"+sid;coords[n]=(near.x/110900,near.y/110574)
            graph.remove_edge(a,b);graph.add_edge(a,n,weight=weight*d/edge.length);graph.add_edge(n,b,weight=weight*(edge.length-d)/edge.length)
        anchors[sid]=n
        print("Tourist station",sid,"offset_m",round(off,1),"rail_point",coords[n])
    agency=s["agency"];c=s["calendar"];start=date.fromisoformat(c["start"]);end=date.fromisoformat(c["end"])
    dt=lambda d:d.strftime("%Y%m%d")
    agency_name="Turistren" if agency=="turistren" else "Turistren Boyacá Turística"
    seasonal = s["id"].startswith("navidad-")
    description = "Servicio turístico de temporada. " if seasonal else "Reconstrucción de investigación. "
    version = DATA["as_of"] + ("-seasonal" if seasonal else "-tourist-research")
    tables={
      "agency.txt":[["agency_id","agency_name","agency_url","agency_timezone","agency_lang"],[agency,agency_name,"https://turistren.com.co/","America/Bogota","es"]],
      "routes.txt":[["route_id","agency_id","route_short_name","route_long_name","route_type","route_desc","route_url"],[s["id"],agency,"",s["name"],2,description+s["notes"],DATA["sources"][s["source"]]]],
      "stops.txt":[["stop_id","stop_name","stop_lat","stop_lon","stop_desc"]]+[[sid,STOPS[sid]["name"],coords[anchors[sid]][1],coords[anchors[sid]][0],"Ubicación aproximada junto a la vía; "+STOPS[sid]["source"]] for sid in sorted(used)],
      "calendar.txt":[["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"],[s["id"],*[int(i in c["weekdays"]) for i in range(7)],dt(start),dt(end)]],
      "calendar_dates.txt":[["service_id","date","exception_type"]],
      "trips.txt":[["route_id","service_id","trip_id","trip_headsign","direction_id","shape_id"]],
      "stop_times.txt":[["trip_id","arrival_time","departure_time","stop_id","stop_sequence","pickup_type","drop_off_type","timepoint","shape_dist_traveled"]],
      "shapes.txt":[["shape_id","shape_pt_lat","shape_pt_lon","shape_pt_sequence","shape_dist_traveled"]],
      "feed_info.txt":[["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version","feed_contact_url"],["ColombiaTransit","https://colombiatransit.co/","es",dt(start),dt(end),version,"https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"]],
      "attributions.txt":[["attribution_id","organization_name","is_producer","attribution_url"],["OSM","OpenStreetMap contributors",1,"https://www.openstreetmap.org/copyright"]]
    }
    for day in c["exclude"]:tables["calendar_dates.txt"].append([s["id"],dt(date.fromisoformat(day)),2])
    if c.get("holiday_country"):
        h=holidays.country_holidays(c["holiday_country"],years=range(start.year,end.year+1))
        for day in sorted(h):
            if start<=day<=end and day.weekday() not in c["weekdays"] and day.isoformat() not in c["exclude"]:
                tables["calendar_dates.txt"].append([s["id"],dt(day),1])
    for t in s["trips"]:
        tid=t["id"];rows=t["stops"];path=[];stop_dist=[];total=0
        for i,row in enumerate(rows):
            n=anchors[row[0]]
            if not path:path=[n]
            else:
                part=nx.shortest_path(graph,path[-1],n,weight="weight")
                d=sum(distance(coords[a],coords[b]) for a,b in zip(part,part[1:]))
                direct=distance(coords[path[-1]],coords[n])
                if d<10 or d>max(5000,3*direct):raise ValueError(f"{tid}: implausible rail segment {d:.0f}m vs {direct:.0f}m")
                total+=d;path.extend(part[1:])
            stop_dist.append(total)
        total=0
        for i,n in enumerate(path):
            if i:total+=distance(coords[path[i-1]],coords[n])
            lon,lat=coords[n];tables["shapes.txt"].append([tid,lat,lon,i+1,round(total,3)])
        headsign=STOPS[rows[-1][0]]["name"] if rows[0][0]!=rows[-1][0] else s["name"]
        tables["trips.txt"].append([s["id"],s["id"],tid,headsign,t["direction"],tid])
        for i,(sid,arr,dep,pick,drop) in enumerate(rows):
            tables["stop_times.txt"].append([tid,arr+":00",dep+":00",sid,i+1,pick,drop,1,round(stop_dist[i],3)])
        print("Tourist trip",tid,"length_km",round(total/1000,3),"stops",len(rows))
    OUT.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(OUT/(s["id"]+".gtfs.zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            f=io.StringIO();csv.writer(f,lineterminator="\n").writerows(rows);z.writestr(name,f.getvalue())
def main():
    check()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--shape-snapshot", type=Path, help="Build selected services from reviewed OSM shapes")
    parser.add_argument("--service", action="append", choices=[s["id"] for s in DATA["services"]])
    args = parser.parse_args()
    if args.check:
        return
    selected = set(args.service or [s["id"] for s in DATA["services"]])
    if args.shape_snapshot is not None:
        snapshot = json.loads(args.shape_snapshot.read_text(encoding="utf-8"))
        for service in DATA["services"]:
            if service["id"] in selected:
                graph, coords = snapshot_graph(snapshot, service["id"])
                build(service, graph, coords)
        return
    corridors = {
        "4.60,-74.16,5.08,-73.94": {"sabana", "navidad-bogota"},
        "5.65,-73.20,5.88,-72.85": {"navidad-boyaca"},
    }
    for bbox, service_ids in corridors.items():
        if not selected & service_ids:
            continue
        graph, coords = rail_graph(bbox)
        for service in DATA["services"]:
            if service["id"] in selected & service_ids:
                build(service, graph, coords)
if __name__=="__main__":main()
