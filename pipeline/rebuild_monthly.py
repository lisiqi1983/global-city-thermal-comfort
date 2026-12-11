"""Aggregate hourly public archive subsets into the released city-by-month statistics."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from model import MEASURES, SEASONAL_MEASURES, hourly_measures, local_window, seasonal_measures
from model import LI13_MEASURES, li13_measures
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


def accumulate(start, stop, cities, weights, archive_points, *, seasonal=False):
    """Return exposure sums for this UTC span, grouped by city and local month."""
    return accumulate_window(start, stop, cities, weights, archive_points, local_window,
                             VARS[:4] if seasonal else VARS,
                             seasonal_measures if seasonal else hourly_measures,
                             len(SEASONAL_MEASURES if seasonal else MEASURES))


def accumulate_window(start, stop, cities, weights, archive_points, window, variables, calculate, measure_count):
    """Pool interval measures by city and the reporting month assigned by window."""
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    archive_index = {tuple(point): idx for idx, point in enumerate(archive_points)}
    indices = [archive_index[tuple(point)] for point in points]
    met = [read_met(var, start, stop + HOUR, archive_points)[indices] for var in variables]
    radiant = radiant_temperature(points, start, stop)
    times = pd.date_range(start, stop, inclusive="left", freq="h")
    windows = {zone: window(times, zone) for zone in cities.timezone.unique()}
    cells = defaultdict(list)
    city_index = {
        row.city_id: (idx, row.timezone) for idx, row in enumerate(cities.itertuples())
    }
    for row in weights.itertuples():
        idx, zone = city_index[row.city_id]
        cells[row.grid_lat, row.grid_lon].append((idx, zone, row.weight))
    sums = np.zeros((len(cities), 240, measure_count), dtype=np.float64)
    for i, point in enumerate(points):
        measures = calculate(*(field[i] for field in met), radiant[i])
        for idx, zone, weight in cells[tuple(point)]:
            take, hours, months = windows[zone]
            for j, values in enumerate(measures):
                sums[idx, :, j] += weight * np.bincount(
                    months, weights=hours * values[take], minlength=240
                )
    return sums


def exposure_table(totals, city_ids, *, seasonal=False, li13=False):
    months = pd.date_range("2006-01-01", periods=240, freq="MS")
    index = pd.MultiIndex.from_product([city_ids, months], names=["city_id", "month"])
    names = LI13_MEASURES if li13 else SEASONAL_MEASURES if seasonal else MEASURES
    table = pd.DataFrame(totals.reshape(-1, len(names)), index=index, columns=names).reset_index()
    if seasonal:
        table["calendar_month"] = table.month.dt.month.astype("int64")
        table = table.groupby(["city_id", "calendar_month"])[names].sum().reset_index()
    return table


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--seasonal", action="store_true", help="Generate the additional seasonal exposure inputs.")
    group.add_argument("--li13", action="store_true", help="Generate monthly Li-13 cold exposures.")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    cities = pd.read_csv(PROJECT / "data/cities.csv")
    weights = pd.read_csv(PROJECT / "data/grid_weights.csv")
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    names = LI13_MEASURES if args.li13 else SEASONAL_MEASURES if args.seasonal else MEASURES
    totals = np.zeros((len(cities), 240, len(names)), dtype=np.float64)
    for year in range(2006, 2026):
        start = pd.Timestamp(year, 1, 1)
        stop = pd.Timestamp(year + 1, 1, 1)
        if year == 2006:
            start -= 24 * HOUR
        if year == 2025:
            stop += 12 * HOUR
        if args.li13:
            totals += accumulate_window(start, stop, cities, weights, points, local_window,
                                        VARS[:4], li13_measures, len(names))
        else:
            totals += accumulate(start, stop, cities, weights, points, seasonal=args.seasonal)
        print(f"Processed UTC year {year}", flush=True)
    table = exposure_table(totals, cities.city_id, seasonal=args.seasonal, li13=args.li13)
    default = "recomputed-seasonal-inputs.parquet" if args.seasonal else "recomputed-monthly.parquet"
    if args.li13:
        default = "recomputed-li13-monthly.parquet"
    table.to_parquet(args.out or PROJECT / default, compression="zstd", index=False)


if __name__ == "__main__":
    main()
