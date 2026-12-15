"""Explicit calendar sensitivity policy, not an operator-confirmed exception list."""
from datetime import date,timedelta
from dateutil.easter import easter
import holidays

def recurring_zero_dates(start,end,policy):
    co=holidays.country_holidays("CO",years=range(start.year,end.year+1))
    candidates={}
    for year in range(start.year,end.year+1):
        for month,day in policy["fixed_month_days"]:
            d=date(year,month,day)
            if start<=d<=end:
                assert d in co, d
                candidates[d]=str(co[d])
        for offset in policy["easter_offsets_days"]:
            d=easter(year)+timedelta(days=offset)
            if start<=d<=end:
                assert d in co,d
                candidates[d]=str(co[d])
    return dict(sorted(candidates.items()))
