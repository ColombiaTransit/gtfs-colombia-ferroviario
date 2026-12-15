"""Download complete national UPIT railway layers. No dependencies."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://gis.upit.gov.co/wa_server/rest/services/"
LAYERS = {
    "stations": ["Transporte/Red_Ferrea_Estaciones/MapServer/0"],
    "tracks": ["Transporte/Red_Ferrea_Tramos/MapServer/0", "Ferreo/Red_Ferrea_Tramos/MapServer/0"],
}

def fetch(url, params):
    for attempt in range(3):
        try:
            request = Request(url+"?"+urlencode(params), headers={"User-Agent":"ColombiaTransit-rail-research/1.0"})
            with urlopen(request, timeout=90) as response:
                data = json.load(response)
            if "error" in data:
                raise ValueError(str(data["error"]))
            return data
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2**attempt)

def download(url):
    meta = fetch(url, {"f":"json"})
    query = url + "/query"
    ids = fetch(query, {"where":"1=1","returnIdsOnly":"true","f":"json"})
    expected = sorted(set(ids["objectIds"]))
    oid = ids["objectIdFieldName"]
    features = []
    step = min(100, int(meta.get("maxRecordCount",100)))
    for i in range(0,len(expected),step):
        batch = expected[i:i+step]
        data = fetch(query, {"objectIds":",".join(map(str,batch)),"outFields":"*",
                            "returnGeometry":"true","outSR":"4326","returnZ":"false","f":"geojson"})
        if data.get("type") != "FeatureCollection":
            raise ValueError("Not a GeoJSON FeatureCollection")
        features.extend(data["features"])
    actual = [f["properties"][oid] for f in features]
    if sorted(actual) != expected or not expected:
        raise ValueError("Missing or duplicated source IDs, or empty layer")
    for f in features:
        if not f.get("geometry"):
            raise ValueError("Null geometry: inspect source")
    return {"type":"FeatureCollection","features":features},meta

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("out/upit"))
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    failed=[]
    for name, candidates in LAYERS.items():
        for path in candidates:
            url=BASE+path
            try:
                data,meta=download(url)
                (args.out/(name+".geojson")).write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
                (args.out/(name+".metadata.json")).write_text(json.dumps({"url":url,"retrieved_at":datetime.now(timezone.utc).isoformat(),"count":len(data["features"]),"metadata":meta},ensure_ascii=False,indent=2),encoding="utf-8")
                print(name,len(data["features"]),"features",url)
                break
            except Exception as exc:
                print(name,url,type(exc).__name__,str(exc)[:300])
        else:
            failed.append(name)
    if failed:
        raise SystemExit("Failed layers: "+", ".join(failed))

if __name__=="__main__":
    main()
