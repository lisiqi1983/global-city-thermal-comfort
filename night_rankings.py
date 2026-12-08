"""Reproduce outdoor thermal comfort rankings for evenings starting in 2006–2025."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from calendar_rankings import score_metrics, verify_csv
from rank import DATA, METADATA
from seasonal_rankings import quarter_temperatures


def read_inputs(path=DATA / "night_inputs.csv"):
    cities = pd.read_csv(DATA / "cities.csv", keep_default_na=False).set_index("city_id")
    inputs = pd.read_csv(path, float_precision="round_trip")
    sums = inputs.set_index(["city_id", "calendar_month"]).sort_index()
    expected = pd.MultiIndex.from_product([cities.index.sort_values(), range(1, 13)], names=sums.index.names)
    pd.testing.assert_index_equal(sums.index, expected, exact=False)
    if not np.isfinite(sums.to_numpy()).all() or (sums.drop(columns="air_degree_hours") < 0).any().any():
        raise ValueError("Night exposure sums must be finite and counts and penalties nonnegative.")
    if (sums.valid_hours <= 0).any() or (sums.valid_hours > sums.target_hours + 1e-7).any():
        raise ValueError("Invalid nighttime coverage.")
    np.testing.assert_allclose(sums.valid_hours, sums.cool_hours + sums.warm_hours + sums.comfortable_hours,
                               rtol=0, atol=1e-7)
    np.testing.assert_allclose(sums.air_hours, sums.target_hours, rtol=0, atol=1e-7)
    return sums, cities


def ranking(sums, cities, period, start, end):
    ids = sums.index.get_level_values("city_id")
    months = sums.index.get_level_values("calendar_month")
    first = start.loc[ids].to_numpy() if isinstance(start, pd.Series) else start
    last = end.loc[ids].to_numpy() if isinstance(end, pd.Series) else end
    included = (months - first) % 12 <= (last - first) % 12
    pooled = sums[included].groupby(level="city_id").sum()
    result = score_metrics(pooled.cold_sum, pooled.heat_sum, pooled.cool_hours, pooled.warm_hours,
                           pooled.comfortable_hours, pooled)
    result["target_hours"] = pooled.target_hours
    result["mean_air_c"] = pooled.air_degree_hours / pooled.air_hours
    result["period"], result["start_month"], result["end_month"] = period, start, end
    result = result.join(cities[METADATA[1:]]).reset_index()
    result["rank"] = result.comfort_score.rank(ascending=False, method="min").astype(int)
    by_country = result.groupby("iso3").comfort_score
    result["country_rank"] = by_country.rank(ascending=False, method="min").astype(int)
    result["country_count"] = by_country.transform("size")
    columns = ["period", "start_month", "end_month", "rank", "country_rank", "country_count",
               *METADATA, "comfort_score", "cold_loss", "heat_loss", "neutral_fraction",
               "cold_fraction", "heat_fraction", "valid_hours", "target_hours", "coverage", "mean_air_c"]
    return result[columns].sort_values(["rank", "city_id"], ignore_index=True)


def standard_tables(sums, cities):
    yield ranking(sums, cities, "annual", 1, 12)
    for month in range(1, 13):
        yield ranking(sums, cities, f"month-{month:02}", month, month)
    temperatures = quarter_temperatures(sums)
    for period, starts in [("local-cold", temperatures.idxmin(axis=1)), ("local-hot", temperatures.idxmax(axis=1))]:
        yield ranking(sums, cities, period, starts, (starts + 1) % 12 + 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Check the 15 published comparisons.")
    mode.add_argument("--write", action="store_true", help="Regenerate the 15 published comparisons.")
    mode.add_argument("--range", nargs=2, type=int, choices=range(1, 13), metavar=("START", "END"),
                      help="Generate a shared inclusive month range; December to February is 12 2.")
    parser.add_argument("--out", type=Path, help="Destination CSV for a requested month range.")
    parser.add_argument("--inputs", type=Path, default=DATA / "night_inputs.csv",
                        help="Use a separately rebuilt city-by-month exposure file.")
    args = parser.parse_args()
    if bool(args.out) != bool(args.range):
        parser.error("--range and --out must be used together.")
    sums, cities = read_inputs(args.inputs)
    if args.range:
        first, last = args.range
        table = ranking(sums, cities, f"range-{first:02}-{last:02}", first, last)
        table.to_csv(args.out, index=False)
    else:
        table = pd.concat(standard_tables(sums, cities), ignore_index=True)
        path = DATA / "night_rankings.csv"
        if args.check:
            verify_csv(table, path)
        else:
            table.to_csv(path, index=False)
    print(f"{len(table):,} night ranking rows.")
