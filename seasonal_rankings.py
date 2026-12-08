"""Reproduce warm-winter and cool-summer comparisons from released city aggregates."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from rank import DATA, METADATA
from calendar_rankings import calendar_totals, score_metrics, verify_csv

PROFILES = {
    "preference-2": (True, 2),
    "baseline": (False, 1),
    "weighted-2": (False, 2),
    "preference-1.5": (True, 1.5),
    "preference-3": (True, 3),
}
AIMS = ("winter_warmth", "summer_coolness")


def seasonal_totals(monthly, cities, extra):
    sums = calendar_totals(monthly, cities)
    extra = extra.set_index(["city_id", "calendar_month"]).sort_index()
    pd.testing.assert_index_equal(sums.index, extra.index, exact=False)
    if not np.isfinite(extra.to_numpy()).all():
        raise ValueError("Non-finite seasonal inputs.")
    if (extra.drop(columns="air_degree_hours") < 0).any().any():
        raise ValueError("Seasonal counts and penalties must be nonnegative.")
    np.testing.assert_allclose(extra.utci_valid_hours, sums.valid_hours, atol=1e-7, rtol=0)
    np.testing.assert_allclose(extra.air_hours, sums.target_hours, atol=1e-7, rtol=0)
    for below, above in [(sums.cool_hours, extra.below18_hours), (sums.warm_hours, extra.above23_hours),
                         (extra.below18_hours + extra.above23_hours, sums.valid_hours)]:
        if (below > above + 1e-7).any():
            raise ValueError("Inconsistent seasonal threshold hours.")
    return sums.join(extra, validate="one_to_one")


def quarter_temperatures(sums):
    degree_hours = sums.air_degree_hours.unstack()
    hours = sums.air_hours.unstack()
    candidates = {}
    for start in range(1, 13):
        months = [(start - 1 + delta) % 12 + 1 for delta in range(3)]
        candidates[start] = degree_hours[months].sum(axis=1) / hours[months].sum(axis=1)
    return pd.DataFrame(candidates)


def period_inputs(sums, temperatures, aim):
    start = temperatures.idxmin(axis=1) if aim == "winter_warmth" else temperatures.idxmax(axis=1)
    ids = sums.index.get_level_values("city_id")
    offsets = (sums.index.get_level_values("calendar_month") - start.loc[ids].to_numpy()) % 12
    quarter = sums[offsets < 3].groupby(level="city_id").sum()
    yield "local_quarter", start, (start + 1) % 12 + 1, quarter
    for month in range(1, 13):
        yield f"{month:02d}", month, month, sums.xs(month, level="calendar_month")


def comparison(sums, roster, aim, period, start, end, spread, narrow, weight):
    winter = aim == "winter_warmth"
    cold, heat = sums.cold_sum, sums.heat_sum
    low, high = sums.cool_hours, sums.warm_hours
    if narrow and winter:
        cold, low = sums.cold18_sum, sums.below18_hours
    if narrow and not winter:
        heat, high = sums.heat23_sum, sums.above23_hours
    cw, hw = (weight, 1) if winter else (1, weight)
    inside = (sums.valid_hours - low - high).clip(lower=0)
    result = score_metrics(cw * cold, hw * heat, low, high, inside, sums).rename(columns={
        "neutral_fraction": "target_fraction", "cold_fraction": "below_target_fraction",
        "heat_fraction": "above_target_fraction"})
    result["rank"] = result.comfort_score.rank(method="min", ascending=False).astype(int)
    inland = roster.eligibility_basis.eq("administrative_urban_residents")
    result["mainland_rank"] = result.loc[inland, "comfort_score"].rank(method="min", ascending=False).astype("Int64")
    result["mean_air_c"] = sums.air_degree_hours / sums.air_hours
    result["local_season_range_c"] = spread
    result["start_month"], result["end_month"] = start, end
    result["aim"], result["period"] = aim, period
    result["target_low_c"] = 18 if narrow and winter else 9
    result["target_high_c"] = 23 if narrow and not winter else 26
    result["cold_weight"], result["heat_weight"] = cw, hw
    result = result.join(roster[METADATA[1:]]).reset_index()
    first = ["aim", "period", "start_month", "end_month", "rank", "mainland_rank", *METADATA]
    return result[first + list(result.columns.drop(first))].sort_values(["rank", "city_id"])


def seasonal_tables(sums, cities):
    temperatures = quarter_temperatures(sums)
    spread = temperatures.max(axis=1) - temperatures.min(axis=1)
    roster = cities.set_index("city_id")
    for profile, (narrow, weight) in PROFILES.items():
        tables = []
        for aim in AIMS:
            for period, start, end, values in period_inputs(sums, temperatures, aim):
                tables.append(comparison(values, roster, aim, period, start, end, spread, narrow, weight))
        yield profile, pd.concat(tables, ignore_index=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="Check all five published profiles.")
    action.add_argument("--write", action="store_true", help="Regenerate the five CSV files.")
    parser.add_argument("--inputs", type=Path, default=DATA / "seasonal_inputs.parquet")
    args = parser.parse_args()
    cities = pd.read_csv(DATA / "cities.csv", keep_default_na=False)
    sums = seasonal_totals(pd.read_parquet(DATA / "monthly.parquet"), cities, pd.read_parquet(args.inputs))
    folder = DATA / "seasonal"
    if args.write:
        folder.mkdir(exist_ok=True)
    for profile, table in seasonal_tables(sums, cities):
        path = folder / (profile + ".csv")
        if args.write:
            table.to_csv(path, index=False)
        else:
            verify_csv(table, path, nullable_ranks=["mainland_rank"])
        print(f"{profile}: {len(table):,} results.")
