"""Download and summarize public Supertransporte rail operation records.
Records are not necessarily individual trips; municipal OD is not a stop pattern.
"""
import csv,json,time,unicodedata
from collections import Counter,defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/operations"
BASE="https://www.datos.gov.co"
ID="7atu-2b28"
WHERE="upper(operador) like '%COOPSERCOL%'"
def fetch(path,params=None):
    url=BASE+path+("?"+urlencode(params) if params else "")
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"ColombiaTransit public rail statistics research","Accept":"application/json"}),timeout=45) as r:
                return json.load(r)
        except Exception as e:
            print("Public API request attempt",attempt+1,type(e).__name__)
            if attempt==2:raise
            time.sleep(2**attempt)
def norm(x):return unicodedata.normalize("NFKD",str(x or "").upper()).encode("ascii","ignore").decode().strip()
def write(name,rows,fields):
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    metadata=fetch("/api/views/"+ID+".json")
    fields=[c["fieldName"] for c in metadata["columns"] if not c["fieldName"].startswith(":")]
    print("Source schema",json.dumps([(c["fieldName"],c.get("name")) for c in metadata["columns"]],ensure_ascii=False))
    required={"fecha_operacion","operador","municipio_origen","municipio_destino","tipo_carga"}
    if not required<=set(fields):raise ValueError("Unexpected source schema")
    query="/resource/"+ID+".json"
    count=int(fetch(query,{"$select":"count(*) as n","$where":WHERE})[0]["n"])
    rows=[]
    for offset in range(0,count,2000):
        batch=fetch(query,{"$where":WHERE,"$order":":id","$limit":2000,"$offset":offset})
        if not isinstance(batch,list):raise ValueError("Invalid source response")
        rows.extend(batch)
    if len(rows)!=count:raise ValueError(f"Incomplete source: {len(rows)} vs {count}")
    print("COOPSERCOL matched records",len(rows))
    write("coopsercol_operations.csv",rows,fields)
    (OUT/"source_metadata.json").write_text(json.dumps({"dataset":ID,"rows_retrieved":len(rows),"filter":WHERE,"rowsUpdatedAt":metadata.get("rowsUpdatedAt"),"fields":fields,"retrieved_utc":date.today().isoformat()},indent=2))
    print("Operator labels",json.dumps(Counter(r.get("operador","") for r in rows),ensure_ascii=False))
    print("Load categories",json.dumps(Counter(r.get("tipo_carga","") for r in rows),ensure_ascii=False))
    groups=defaultdict(list)
    for r in rows:
        day=r.get("fecha_operacion","")[:10]
        if not day:continue
        date.fromisoformat(day)
        a,b=norm(r.get("municipio_origen")),norm(r.get("municipio_destino"))
        category=norm(r.get("tipo_carga"))
        groups[(day[:4],a,b,category)].append((day,r))
    output=[]
    for (year,a,b,category),items in sorted(groups.items()):
        dates=sorted({d for d,_ in items})
        weekday_counts=Counter(date.fromisoformat(d).strftime("%A") for d in dates)
        row={"year":year,"origin":a,"destination":b,"load_category":category,"record_count":len(items),"distinct_operation_dates":len(dates),"first_date":dates[0],"last_date":dates[-1],"weekdays":json.dumps(weekday_counts,sort_keys=True)}
        output.append(row)
        if year>="2024":print("OD summary",json.dumps(row,ensure_ascii=False))
    write("annual_od_summary.csv",output,["year","origin","destination","load_category","record_count","distinct_operation_dates","first_date","last_date","weekdays"])
    monthly=Counter((d[:7],a,b,c) for (y,a,b,c),items in groups.items() for d,r in items)
    write("monthly_od_records.csv",[{"month":m,"origin":a,"destination":b,"load_category":c,"record_count":n} for (m,a,b,c),n in sorted(monthly.items())],["month","origin","destination","load_category","record_count"])
    daily=Counter((d,a,b,c) for (y,a,b,c),items in groups.items() for d,r in items)
    write("daily_od_records.csv",[{"date":d,"origin":a,"destination":b,"load_category":c,"record_count":n} for (d,a,b,c),n in sorted(daily.items())],["date","origin","destination","load_category","record_count"])
    print("Latest operation dates",json.dumps(sorted({d for d,a,b,c in daily},reverse=True)[:10]))
    # No assumption of passenger count, trip count or complete operation calendar.
if __name__=="__main__":main()
