"""Live preflight: fail closed; no player-specific requests."""
import os, hashlib, uuid, datetime as dt
import boto3
import requests
from botocore.exceptions import ClientError
import pytest

def test_sony_archive():
    # Coordinates must be independently verified before setting these variables.
    assert os.environ["SONY_COORDINATE_VERIFIED"] == "true"
    fields = {"temperature_2m":"°F","relative_humidity_2m":"%","precipitation":"mm","wind_speed_10m":"mp/h","wind_gusts_10m":"mp/h"}
    response = requests.get(os.environ["OPEN_METEO_ARCHIVE_URL"], params={
        "latitude":float(os.environ["SONY_LATITUDE"]),
        "longitude":float(os.environ["SONY_LONGITUDE"]),
        "start_date":"2026-01-15","end_date":"2026-01-19",
        "hourly":",".join(fields),"models":"era5","timezone":"GMT",
        "temperature_unit":"fahrenheit","wind_speed_unit":"mph"},timeout=90)
    response.raise_for_status()
    data=response.json()
    assert data["utc_offset_seconds"] == 0
    h=data["hourly"]
    expected={(dt.datetime(2026,1,15)+dt.timedelta(hours=i)).isoformat(timespec="minutes") for i in range(120)}
    times=h["time"]
    assert len(times)==len(set(times))
    assert set(times)<=expected
    for field,unit in fields.items():
        assert data["hourly_units"][field]==unit
        assert len(h[field])==len(times)
    valid=sum(all(isinstance(h[f][i],(int,float)) for f in fields) for i in range(len(times)))
    assert valid/120>=0.95

def test_minio_retention():
    # Dedicated integration bucket only; retained probe is intentionally not cleaned up.
    s=boto3.client("s3",endpoint_url=os.environ["MINIO_ENDPOINT"])
    bucket=os.environ["MINIO_TEST_BUCKET"]
    assert s.get_object_lock_configuration(Bucket=bucket)["ObjectLockConfiguration"]["ObjectLockEnabled"]=="Enabled"
    assert s.get_bucket_versioning(Bucket=bucket)["Status"]=="Enabled"
    key="integration-probes/"+str(uuid.uuid4())
    body=b"GolfDB+ retention probe"
    result=s.put_object(Bucket=bucket,Key=key,Body=body,ObjectLockMode="COMPLIANCE",ObjectLockRetainUntilDate=dt.datetime.now(dt.timezone.utc)+dt.timedelta(days=1))
    version=result["VersionId"]
    stored=s.get_object(Bucket=bucket,Key=key,VersionId=version)["Body"].read()
    assert hashlib.sha256(stored).digest()==hashlib.sha256(body).digest()
    assert s.get_object_retention(Bucket=bucket,Key=key,VersionId=version)["Retention"]["Mode"]=="COMPLIANCE"
    with pytest.raises(ClientError) as error:
        s.delete_object(Bucket=bucket,Key=key,VersionId=version)
    assert error.value.response["Error"]["Code"] in ("AccessDenied","InvalidRequest")
