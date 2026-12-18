"""Time-weighted WTR over supplied UTC start/end; no fabricated actual durations."""
from datetime import timedelta, timezone
from normalize_wtr import wtr
def exposure(start,end,hourly,estimated=False):
    if start.tzinfo is None or end.tzinfo is None or end<=start:
        raise ValueError("Require ordered timezone-aware timestamps")
    start,end=start.astimezone(timezone.utc),end.astimezone(timezone.utc)
    total=(end-start).total_seconds()
    cursor=start
    weighted=covered=metric=0
    while cursor<end:
        boundary=min(end,cursor.replace(minute=0,second=0,microsecond=0)+timedelta(hours=1))
        seconds=(boundary-cursor).total_seconds()
        row=hourly.get(cursor.strftime("%Y%m%d%H"))
        if row is not None:
            rating=wtr(row)
            if rating["adjusted"] is not None:
                covered+=seconds
                weighted+=seconds*rating["adjusted"]
                metric+=seconds*rating["metric_coverage"]
        cursor=boundary
    return {"duration_minutes":total/60,"time_coverage":covered/total,"formula_coverage":metric/total,"adjusted_wtr":weighted/total if covered/total>=.5 else None,"estimated":estimated}
