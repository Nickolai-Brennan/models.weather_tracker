"""Public-data pilot; raw cache is content-addressed, never player-specific."""
import csv, datetime as dt, hashlib, json, pathlib, urllib.request, urllib.parse, uuid, math
ROOT=pathlib.Path("weather-archive")
def digest(b): return hashlib.sha256(b).hexdigest()
def save(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        with path.open("xb") as f: f.write(data)
    except FileExistsError:
        if path.read_bytes()!=data: raise RuntimeError("Immutable collision")
def fetch(url):
    key=digest(url.encode())
    index=ROOT/"cache"/key
    if index.exists():
        sha=index.read_text()
        raw=(ROOT/"raw"/sha).read_bytes()
        if digest(raw)!=sha: raise ValueError("Corrupt cache")
        return raw,sha
    with urllib.request.urlopen(url,timeout=120) as response: raw=response.read()
    sha=digest(raw)
    save(ROOT/"raw"/sha,raw)
    save(index,sha.encode())
    return raw,sha
def nasa_day(lat,lon,day):
    fields="T2M,RH2M,WS10M,WD10M,PRECTOTCORR"
    url="https://power.larc.nasa.gov/api/temporal/hourly/point?"+urllib.parse.urlencode(dict(parameters=fields,community="RE",latitude=lat,longitude=lon,start=day,end=day,format="JSON",**{"time-standard":"UTC"}))
    raw,sha=fetch(url)
    p=json.loads(raw)["properties"]["parameter"]
    rows={}
    for hour in range(24):
        key=day+f"{hour:02d}"
        values=[p[f].get(key) for f in fields.split(",")]
        if all(isinstance(v,(int,float)) and math.isfinite(v) and v!=-999 for v in values):
            rows[key]=dict(zip(fields.split(","),values))
    return rows,sha
def noaa_station_year(station,year):
    # GHCNh station-year archive; preserve source bytes before parsing.
    if not station.isalnum(): raise ValueError("Invalid station ID")
    url=f"https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/{year}/{station}.csv"
    return fetch(url)
def main():
    report={"event":"R2026006","course":"006","coordinate_revision":"candidate-v1","coordinates":[21.274332,-157.772781],"provider":"NASA POWER","attribution":"NASA Langley Research Center POWER Project","expected_hours":120,"valid_hours":0,"snapshots":[],"errors":[],"formula_source_hash":None,"season_release":False}
    for day in range(15,20):
        try:
            rows,sha=nasa_day(*report["coordinates"],f"202601{day}")
            report["valid_hours"]+=len(rows)
            report["snapshots"].append(sha)
        except Exception as e: report["errors"].append(str(e))
    report["coverage"]=report["valid_hours"]/120
    report["hourly_gate"]=report["coverage"]>=.95
    # Candidate coordinates and missing gust/tee-time validation prevent release.
    save(ROOT/"validation"/(uuid.uuid4().hex+".json"),json.dumps(report,indent=2).encode())
    print(json.dumps(report,indent=2))
    return 0 if report["hourly_gate"] else 1
if __name__=="__main__": raise SystemExit(main())
