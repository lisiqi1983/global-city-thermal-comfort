"""Aggregate hourly public archive subsets into the released city-by-month statistics."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from model import MEASURES, hourly_measures, local_window
from weather_io import HOUR, radiant_temperature, read_met

PROJECT = Path(__file__).resolve().parents[1]
VARS = (
    "temperature_2m",
    "dew_point_2m",
    "wind_u_component_10m",
    "wind_v_component_10m",
    "precipitation",
    "snowfall_water_equivalent",
)
GRID = ["grid_lat", "grid_lon"]


def accumulate(start, stop, cities, weights, archive_points):
    """Return exposure sums for this UTC span, grouped by city and local month."""
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    archive_index = {tuple(point): idx for idx, point in enumerate(archive_points)}
    indices = [archive_index[tuple(point)] for point in points]
    met = [read_met(var, start, stop + HOUR, archive_points)[indices] for var in VARS]
    radiant = radiant_temperature(points, start, stop)
    times = pd.date_range(start, stop, inclusive="left", freq="h")
    windows = {zone: local_window(times, zone) for zone in cities.timezone.unique()}
    cells = defaultdict(list)
    city_index = {
        row.city_id: (idx, row.timezone) for idx, row in enumerate(cities.itertuples())
    }
    for row in weights.itertuples():
        idx, zone = city_index[row.city_id]
        cells[row.grid_lat, row.grid_lon].append((idx, zone, row.weight))
    sums = np.zeros((len(cities), 240, len(MEASURES)), dtype=np.float64)
    for i, point in enumerate(points):
        measures = hourly_measures(*(field[i] for field in met), radiant[i])
        for idx, zone, weight in cells[tuple(point)]:
            take, hours, months = windows[zone]
            for j, values in enumerate(measures):
                sums[idx, :, j] += weight * np.bincount(
                    months, weights=hours * values[take], minlength=240
                )
    return sums


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=PROJECT / "recomputed-monthly.parquet")
    args = cli.parse_args()
    cities = pd.read_csv(PROJECT / "data/cities.csv")
    weights = pd.read_csv(PROJECT / "data/grid_weights.csv")
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    totals = np.zeros((len(cities), 240, len(MEASURES)), dtype=np.float64)
    for year in range(2006, 2026):
        start = pd.Timestamp(year, 1, 1)
        stop = pd.Timestamp(year + 1, 1, 1)
        if year == 2006:
            start -= 24 * HOUR
        if year == 2025:
            stop += 12 * HOUR
        totals += accumulate(start, stop, cities, weights, points)
        print(f"Processed UTC year {year}", flush=True)
    months = pd.date_range("2006-01-01", periods=240, freq="MS")
    index = pd.MultiIndex.from_product(
        [cities.city_id, months], names=["city_id", "month"]
    )
    table = pd.DataFrame(
        totals.reshape(-1, len(MEASURES)), index=index, columns=MEASURES
    )
    table.reset_index().to_parquet(args.out, compression="zstd", index=False)


if __name__ == "__main__":
    main()
