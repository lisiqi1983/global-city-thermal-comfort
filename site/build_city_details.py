"""Build the small, on-demand city profiles used by the Pages explorer.

The 12 daytime and nighttime entries follow the local calendar from January.
Each triple stores global rank, country/area rank and published score. Seasonal
records add the first and last months of the default local quarter.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DEST = ROOT / "site/city-data/v1.4.4"


def read(path):
    with (DATA / path).open(encoding="utf-8", newline="") as source:
        yield from csv.DictReader(source)


def ranked(rows):
    """Use the published competition ranks to reproduce ties inside each group."""
    totals = defaultdict(int)
    last = {}
    for row in rows:
        iso = row["iso3"]
        rank = int(row["rank"])
        totals[iso] += 1
        if iso not in last or last[iso][0] != rank:
            last[iso] = (rank, totals[iso])
        yield row, [rank, last[iso][1], float(row["comfort_score"])]


def build():
    cities = {}
    counts = defaultdict(int)
    for r, summary in ranked(read("ranking.csv")):
        cities[r["city_id"]] = {"annual":summary, "day":[None]*12, "night":[None]*12, "seasons":{}}
        counts[r["iso3"]] += 1
    for r in read("cities.csv"):
        cities[r["city_id"]]["count"] = counts[r["iso3"]]
    by_month = defaultdict(list)
    for r in read("calendar_rankings.csv"):
        by_month[int(r["calendar_month"])-1].append(r)
    for month, rows in by_month.items():
        for r, summary in ranked(rows):
            cities[r["city_id"]]["day"][month] = summary
    for r in read("night_rankings.csv"):
        if r["period"].startswith("month-"):
            month = int(r["start_month"])-1
            cities[r["city_id"]]["night"][month] = [int(r["rank"]), int(r["country_rank"]), float(r["comfort_score"])]
    seasons = defaultdict(list)
    for r in read("seasonal/preference-2.csv"):
        if r["period"] == "local_quarter":
            seasons[r["aim"]].append(r)
    for aim, rows in seasons.items():
        for r, summary in ranked(rows):
            cities[r["city_id"]]["seasons"][aim] = summary + [int(r["start_month"]), int(r["end_month"])]
    for city in cities.values():
        assert all(city["day"]) and all(city["night"]) and len(city["seasons"]) == 2
    return cities


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the checked-in profiles.")
    check = parser.parse_args().check
    cities = build()
    if not check:
        DEST.mkdir(parents=True, exist_ok=True)
    for city_id, data in cities.items():
        target = DEST / (city_id + ".json")
        encoded = (json.dumps(data, separators=(",",":"), allow_nan=False) + "\n").encode()
        if check:
            if not target.is_file() or target.read_bytes() != encoded:
                raise SystemExit(f"Missing or stale city profile: {target}")
        else:
            target.write_bytes(encoded)
    if {p.stem for p in DEST.glob("*.json")} != set(cities):
        raise SystemExit("Unexpected city profile files")
    print(f"{'Checked' if check else 'Built'} {len(cities)} city profiles")
