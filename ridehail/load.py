import csv
import hashlib
import io
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from ridehail import db
from ridehail.validate import validate

UPSERT_CITY = """
INSERT INTO core.cities (city, voivodeship) VALUES (%s, %s)
ON CONFLICT (city) DO UPDATE SET voivodeship = EXCLUDED.voivodeship
"""

UPSERT_DRIVER = """
INSERT INTO core.drivers (driver_id, name, home_city, commission_rate, joined_at)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (driver_id) DO UPDATE SET
    name            = EXCLUDED.name,
    home_city       = EXCLUDED.home_city,
    commission_rate = EXCLUDED.commission_rate,
    joined_at       = EXCLUDED.joined_at
"""

INSERT_RAW_TRIP = """
INSERT INTO raw.trips (source_file, line_no, trip_id, driver_id, city, requested_at,
                       completed_at, updated_at, distance_km, fare_pln, status)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

INSERT_RAW_REJECTED = """
INSERT INTO raw.rejected (source_file, line_no, reason, raw_row)
VALUES (%s, %s, %s, %s::jsonb)
"""

UPSERT_CORE_TRIPS = """
INSERT INTO core.trips (trip_id, driver_id, city, requested_at, completed_at,
                        updated_at, distance_km, fare_pln, status)
SELECT DISTINCT ON (trip_id)
       trip_id, driver_id, city, requested_at, completed_at,
       updated_at, distance_km, fare_pln, status
FROM raw.trips
WHERE source_file = %s
ORDER BY trip_id, updated_at DESC, line_no DESC
ON CONFLICT (trip_id) DO UPDATE SET
    driver_id    = EXCLUDED.driver_id,
    city         = EXCLUDED.city,
    requested_at = EXCLUDED.requested_at,
    completed_at = EXCLUDED.completed_at,
    updated_at   = EXCLUDED.updated_at,
    distance_km  = EXCLUDED.distance_km,
    fare_pln     = EXCLUDED.fare_pln,
    status       = EXCLUDED.status
WHERE EXCLUDED.updated_at > core.trips.updated_at
"""

INSERT_LOADED_FILE = """
INSERT INTO raw.loaded_files (file_name, sha256, loaded_at) VALUES (%s, %s, now())
"""


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_reference(reference_dir: Path) -> None:
    cities = [
        (r["city"].strip(), r["voivodeship"].strip())
        for r in read_csv(reference_dir / "cities.csv")
    ]
    drivers = [
        (
            r["driver_id"].strip(),
            r["name"].strip(),
            r["home_city"].strip(),
            Decimal(r["commission_rate"].strip()),
            date.fromisoformat(r["joined_at"].strip()),
        )
        for r in read_csv(reference_dir / "drivers.csv")
    ]
    db.run_in_transaction([
        db.many(UPSERT_CITY, cities),
        db.many(UPSERT_DRIVER, drivers),
    ])


def load_trip_file(path: Path) -> None:
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()

    if db.fetch_one("SELECT 1 AS x FROM raw.loaded_files WHERE sha256 = %s", (sha,)):
        print(f"{path.name}  skipped (already loaded)")
        return

    valid_cities = {r["city"] for r in db.fetch_all("SELECT city FROM core.cities")}

    good, bad = [], []
    text = io.StringIO(data.decode("utf-8-sig"), newline="")
    for line_no, row in enumerate(csv.DictReader(text), start=2):
        parsed, reason = validate(row, valid_cities)
        if reason:
            bad.append((path.name, line_no, reason, json.dumps(row, ensure_ascii=False)))
        else:
            good.append((
                path.name, line_no, parsed["trip_id"], parsed["driver_id"], parsed["city"],
                parsed["requested_at"], parsed["completed_at"], parsed["updated_at"],
                parsed["distance_km"], parsed["fare_pln"], parsed["status"],
            ))

    db.run_in_transaction([
        db.many(INSERT_RAW_TRIP, good),
        db.many(INSERT_RAW_REJECTED, bad),
        db.once(UPSERT_CORE_TRIPS, (path.name,)),
        db.once(INSERT_LOADED_FILE, (path.name, sha)),
    ])
    print(f"{path.name}  lines={len(good) + len(bad)}  loaded={len(good)}  rejected={len(bad)}")