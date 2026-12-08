"""Rebuild 20:00–02:00 local evening-date exposures from the project's hourly archives."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from model import penalties, thermal_interval
from night_window import night_window
from rebuild_monthly import GRID, HOUR, PROJECT, VARS, accumulate_window

MEASURES = ["target_hours", "valid_hours", "cold_sum", "heat_sum", "cool_hours", "warm_hours",
            "comfortable_hours", "air_degree_hours", "air_hours"]


def night_measures(air, dew, u, v, radiant):
    temp, _, utci, valid = thermal_interval(air, dew, u, v, radiant)
    cold, heat = penalties(utci)
    finite = np.isfinite(temp)
    return (np.ones_like(temp), valid, np.where(valid, cold, 0), np.where(valid, heat, 0),
            valid & (utci < 9), valid & (utci > 26), valid & (utci >= 9) & (utci <= 26),
            np.where(finite, temp, 0), finite)


def year_totals(year, cities, weights, points):
    start = pd.Timestamp(year, 1, 1) - (24 if year == 2006 else 0) * HOUR
    stop = pd.Timestamp(year + 1, 1, 1) + (16 if year == 2025 else 0) * HOUR
    return accumulate_window(start, stop, cities, weights, points, night_window, VARS[:4],
                             night_measures, len(MEASURES))


def pool_months(totals, city_ids):
    index = pd.MultiIndex.from_product([city_ids, range(1, 13)], names=["city_id", "calendar_month"])
    values = totals.reshape(len(city_ids), 20, 12, len(MEASURES)).sum(axis=1)
    return pd.DataFrame(values.reshape(-1, len(MEASURES)), index=index, columns=MEASURES).reset_index()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=PROJECT / "recomputed-night-inputs.csv")
    args = cli.parse_args()
    cities = pd.read_csv(PROJECT / "data/cities.csv")
    weights = pd.read_csv(PROJECT / "data/grid_weights.csv", float_precision="round_trip")
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    totals = np.zeros((len(cities), 240, len(MEASURES)))
    for year in range(2006, 2026):
        totals += year_totals(year, cities, weights, points)
        print(f"Processed UTC year {year}", flush=True)
    pool_months(totals, cities.city_id).sort_values(["city_id", "calendar_month"]).to_csv(args.out, index=False)
