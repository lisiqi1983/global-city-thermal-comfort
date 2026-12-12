"""Build lossless, on-demand views of the published outdoor CSV tables."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DEST = ROOT / "site" / "outdoor-data"

# Include only the fields used for sorting, display and individual city details.
CITY = "city_id city country_or_area iso3 province climate_area".split()
ENV = ("pm25 air_score elevation_m above_2000_pct air_coverage_pct altitude_coverage_pct "
       "fine_air_coverage_pct outdoor travel_activity_shower relocation relocation_low relocation_high").split()
WINDOWS = ("weather_coverage_pct wet_spell_days rain_blocked_days cold_rain_hours "
           "outdoor_thermal_activity outdoor_thermal_daylight").split() + [
    f"{field}_{time}_{rain}" for time in ("activity", "daylight") for rain in ("dry", "shower", "light")
    for field in ("travel", "outdoor", "days2")
]
COMFORT = ("valid_days target_days trip_starts trip_target thermal travel_outdoor travel "
           "travel_flex travel_flex_outdoor trip_0 trip_1 trip_2 trip_3 trip_2plus trip_2plus_3h "
           "trip_2plus_light trip_2plus_sun trip_2plus_precip rh_below30 hot_hours cold_hours").split()
RESIDENT = "relocation relocation_outdoor tough_start tough_outdoor hot_nights".split()


def _read(filename):
    """Index rows by city within each period, rejecting duplicate IDs."""
    periods = {}
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = int(row.get("month", "0"))
            by_city = periods.setdefault(month, {})
            cid = row["city_id"]
            if cid in by_city:
                raise ValueError(f"Repeated city {cid} in {filename} month {month}")
            by_city[cid] = row
    return periods


def _numbers(rows, keys, city_ids):
    if rows.keys() != set(city_ids):
        raise ValueError("Outdoor table does not match the city register")
    # A JSON number round-trips the same binary64 value as Number(csvField).
    # Missing observations must stay distinct from actual zero scores.
    return {k: [float(rows[c][k]) if rows[c][k] else None for c in city_ids] for k in keys}


def _save(name, columns, fingerprint):
    raw = json.dumps([name, columns], separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    fingerprint.update(raw)
    path = DEST / (name + ".zbin")
    # Deflate output can differ across Python/zlib releases. Compare the
    # decoded stream to avoid rewriting a valid file on another platform.
    if path.is_file() and gzip.decompress(path.read_bytes()) == raw:
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))


def build_outdoor_data():
    """Generate one small shared file plus a file per method and selected period."""
    fingerprint = hashlib.sha256()
    cities = _read("cities.csv")[0]
    ids = list(cities)
    windows = _read("outdoor/annual.csv")[0]
    comfort = _read("outdoor/comfort/annual.csv")[0]
    pairs = _read("li13/v1/comparison.csv")[0]
    common = {k: [cities[c][k] for c in ids] for k in CITY}
    common.update(_numbers(windows, ENV, ids))
    common.update(_numbers(pairs, ["original_score", "li13_score"], ids))
    common.update({"comfort_" + key: col for key, col in _numbers(comfort, ["travel", "relocation"], ids).items()})
    _save("common", common, fingerprint)

    for mode, annual, folder, keys, extra in [
        ("windows", windows, "outdoor", WINDOWS, ["relocation"]),
        ("comfort", comfort, "outdoor/comfort", COMFORT, RESIDENT),
    ]:
        monthly = _read(folder + "/monthly.csv")
        if set(monthly) != set(range(1, 13)):
            raise ValueError(f"Expected all twelve months in {folder}")
        for index, rows in [(0, annual), *sorted(monthly.items())]:
            period = f"{index:02d}" if index else "annual"
            values = _numbers(rows, keys if index else keys + extra, ids)
            _save(f"{mode}/{period}", {"city_id": ids, **values}, fingerprint)
    return fingerprint.hexdigest()[:12]


if __name__ == "__main__":
    print(build_outdoor_data())
