"""Analyse reported railway OD data: holidays, direction, passenger stock and coordinates.
These are reporting statistics, not proof of departures or passenger boarding.
"""
import csv,json,math,statistics,hashlib
from pathlib import Path
from collections import Counter,defaultdict
from datetime import date
import holidays
from research_rail_operations import norm
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out/operations"
def read(p):
    with p.open(encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def write(name,rows,fields=None):
    if fields is None:
        if not rows:return
        fields=list(rows[0])
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def pair(r):return norm(r["municipio_origen"]),norm(r["municipio_destino"])
def value(r,k):return int(float(r[k])) if r.get(k) else None
def day(r):return date.fromisoformat(r["fecha_operacion"][:10])
def hav(a,b):
    lat1,lon1,lat2,lon2=map(math.radians,(*a,*b))
    return 6371000*2*math.asin(math.sqrt(math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2))
def main():
    rows=read(OUT/"coopsercol_operations.csv")
    h=holidays.country_holidays("CO",years=sorted({day(r).year for r in rows}))
    days=defaultdict(list);od=defaultdict(list);wagon=Counter();locations=Counter()
    for r in rows:
        a,b=pair(r);d=day(r);n=value(r,"cantidad_pasajeros");v=value(r,"vagones_pasajeros")
        od[(a,b)].append((d,n))
        days[(a,b,d)].append(n)
        wagon[(d.year,a,b,v,n is not None and n>0)]+=1
        for direction,name in (("origen",a),("destino",b)):
            lat=r.get("latitud_"+direction);lon=r.get("longitud_"+direction)
            if lat and lon:locations[(name,float(lat),float(lon))]+=1
    summary=[]
    for (a,b),values in sorted(od.items()):
        dates=[d for d,n in values];pos=[d for d,n in values if n is not None and n>0]
        record={"origin":a,"destination":b,"records":len(values),"first_reported":min(dates).isoformat(),"last_reported":max(dates).isoformat(),"last_positive":max(pos).isoformat() if pos else "","passengers_reported":sum(n for d,n in values if n is not None)}
        summary.append(record);print("OD lifetime",json.dumps(record,ensure_ascii=False))
    write("od_lifetime.csv",summary)
    weekday=defaultdict(list);zeros=[]
    for (a,b,d),ns in sorted(days.items()):
        if any(n is None for n in ns):continue
        n=sum(ns);holiday=h.get(d,"")
        weekday[(d.year,a,b,d.weekday(),bool(holiday))].append(n)
        if n==0:zeros.append({"date":d.isoformat(),"origin":a,"destination":b,"weekday":d.weekday(),"holiday":holiday})
    write("zero_passenger_dates.csv",zeros)
    write("weekday_holiday_summary.csv",[{"year":y,"origin":a,"destination":b,"weekday":w,"holiday":hol,"reported_dates":len(ns),"positive_dates":sum(n>0 for n in ns),"passengers":sum(ns),"mean_per_reported_date":round(statistics.mean(ns),2)} for (y,a,b,w,hol),ns in sorted(weekday.items())])
    write("wagon_counts.csv",[{"year":y,"origin":a,"destination":b,"reported_passenger_wagons":v,"positive_passenger_record":p,"records":n} for (y,a,b,v,p),n in sorted(wagon.items(),key=lambda x:str(x[0]))])
    st={r["station_id"]:r for r in read(ROOT/"research/coopsercol/southern_stop_snapshot.csv")}
    sid={"BARRANCABERMEJA":"barrancabermeja","PUERTO BERRIO":"puerto-berrio","PUERTO PARRA":"carare"}
    loc=[]
    for (name,lat,lon),n in sorted(locations.items()):
        s=st.get(sid.get(name,""))
        off=round(hav((lat,lon),(float(s["lat"]),float(s["lon"]))),1) if s else ""
        loc.append({"municipal_label":name,"lat":lat,"lon":lon,"records":n,"candidate_stop":sid.get(name,""),"offset_m":off,"status":"municipal_reference_not_verified_boarding"})
    write("coordinate_comparison.csv",loc)
    print("Coordinates",json.dumps(loc,ensure_ascii=False))
    a="BARRANCABERMEJA";p="PUERTO BERRIO";q="PUERTO PARRA"
    results=[]; holiday_review=[]
    for year in sorted({d.year for _,_,d in days}):
        ds=sorted({d for aa,b,d in days if aa==a and d.year==year and b==p}&{d for aa,b,d in days if aa==a and d.year==year and b==q})
        pairs=[(sum(days[a,p,d]),sum(days[a,q,d]),d) for d in ds if None not in days[a,p,d] and None not in days[a,q,d]]
        if not pairs:continue
        for x,y,d in pairs:
            if d in h:
                holiday_review.append({"date":d.isoformat(),"holiday":h[d],"puerto_berrio":x,"puerto_parra":y,"both_zero":x==y==0,"interpretation":"reported_passengers_not_confirmed_cancellation"})
        xx,yy=zip(*[(x,y) for x,y,d in pairs])
        try:r=round(statistics.correlation(xx,yy),4)
        except statistics.StatisticsError:r=None
        both_zero=[d.isoformat() for x,y,d in pairs if x==y==0]
        row={"year":year,"paired_dates":len(pairs),"pearson":r,"both_positive":sum(x>0 and y>0 for x,y,d in pairs),"both_zero":both_zero,"both_zero_holidays":[d for d in both_zero if date.fromisoformat(d) in h],"only_berrio_zero":sum(x==0 and y>0 for x,y,d in pairs),"only_parra_zero":sum(y==0 and x>0 for x,y,d in pairs)}
        results.append(row);print("Paired OD",json.dumps(row,ensure_ascii=False))
    write("paired_holiday_review.csv",holiday_review)
    digest=hashlib.sha256(("\n".join(sorted(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(",",":")) for r in rows))+"\n").encode("utf-8")).hexdigest()
    snapshot={"canonical_rows_sha256":digest,"rows":len(rows),"latest_operation_date":max(day(r) for r in rows).isoformat(),"od":summary,"paired":results}
    (OUT/"quality_summary.json").write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n")
    baseline=json.loads((ROOT/"research/coopsercol/operations_baseline.json").read_text())
    report={"baseline_rows":baseline["rows"],"current_rows":len(rows),"row_change":len(rows)-baseline["rows"],"baseline_latest_date":baseline["latest_operation_date"],"current_latest_date":snapshot["latest_operation_date"],"new_od":[[x["origin"],x["destination"]] for x in summary if [x["origin"],x["destination"]] not in baseline["od_pairs"]]}
    report.update(baseline_sha256=baseline["canonical_rows_sha256"],current_sha256=digest,content_changed=digest!=baseline["canonical_rows_sha256"])
    (OUT/"baseline_comparison.json").write_text(json.dumps(report,indent=2)+"\n");print("Baseline comparison",json.dumps(report))
    # A missing year, zero passengers, wagon counts, or correlated OD do not prove cancellation or distinct vehicles.
if __name__=="__main__":main()
