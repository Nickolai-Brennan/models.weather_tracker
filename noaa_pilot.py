"""Diagnostic acquisition only: station proximity and quality must be verified."""
import json,csv,io,hashlib
from free_pilot import noaa_station_year,save,ROOT
def main():
    # Honolulu airport candidate GHCNh identifier; not an on-course station.
    station="USW00022521"
    report={"station":station,"verified":False,"gust_coverage":None,"season_release":False}
    try:
        raw,sha=noaa_station_year(station,2026)
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        report["columns"]=reader.fieldnames
        report["snapshot_sha256"]=sha
        report["rows"]=sum(1 for _ in reader)
    except Exception as e:
        report["error"]=str(e)
    data=json.dumps(report,indent=2).encode()
    save(ROOT/"validation"/("noaa-"+hashlib.sha256(data).hexdigest()+".json"),data)
    print(data.decode())
    return int("error" in report)
if __name__=="__main__": raise SystemExit(main())
