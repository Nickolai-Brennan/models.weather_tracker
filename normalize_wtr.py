"""Normalize NASA POWER and NOAA GHCNh fields; missing values remain null."""
import math, csv, datetime as dt
def number(value):
    try:
        x=float(value)
        return x if math.isfinite(x) and x not in (-999,-9999) else None
    except (ValueError,TypeError): return None
def nasa(row):
    t,h,w,p=(number(row.get(k)) for k in ("T2M","RH2M","WS10M","PRECTOTCORR"))
    return dict(temp_f=None if t is None else t*1.8+32,humidity=h,wind_mph=None if w is None else w*2.236936,precip_mm=p,gust_mph=None)
def noaa(row, mapping):
    # Explicit station-file mapping: (column, multiplier, offset).
    # Caller must verify units and quality flags against source metadata.
    result={}
    for field,(column,scale,offset) in mapping.items():
        v=number(row.get(column))
        result[field]=None if v is None else v*scale+offset
    return result
def wtr(row):
    t,h,w,p,g=(row.get(k) for k in ("temp_f","humidity","wind_mph","precip_mm","gust_mph"))
    scores=[
      (.25,None if t is None else 5 if 65<=t<=80 else 3 if 60<=t<=85 else 0 if 50<=t<=90 else -3 if 40<=t<=95 else -5),
      (.10,None if h is None or not 0<=h<=100 else 5 if 35<=h<=60 else 3 if 25<=h<=75 else 0 if 15<=h<=85 else -3),
      (.30,None if w is None or w<0 else 5 if w<=5 else 3 if w<=10 else 0 if w<=15 else -2 if w<=20 else -4 if w<=25 else -5),
      (.20,None if p is None or p<0 else 5 if p==0 else 2 if p<=.1 else -1 if p<=2.5 else -3 if p<=7.5 else -5),
      (.15,None if g is None or g<0 else 5 if g<=10 else 3 if g<=15 else 0 if g<=20 else -3 if g<=30 else -5)]
    coverage=sum(weight for weight,s in scores if s is not None)
    adjusted=sum(weight*s for weight,s in scores if s is not None)
    return dict(formula="WTR-v1-pilot",metric_coverage=coverage,observed=adjusted/coverage if coverage else None,adjusted=adjusted if coverage>=.5 else None)
def join_tee_times(rows,hourly):
    # UTC floor-hour join; input must already be scoped to one event/course.
    for row in rows:
        timestamp=dt.datetime.fromisoformat(row["tee_time"])
        if timestamp.tzinfo is None: timestamp=timestamp.replace(tzinfo=dt.timezone.utc)
        key=timestamp.astimezone(dt.timezone.utc).strftime("%Y%m%d%H")
        weather=hourly.get(key)
        yield dict(row,weather_hour=key,matched=weather is not None,**(wtr(weather) if weather is not None else {}))
