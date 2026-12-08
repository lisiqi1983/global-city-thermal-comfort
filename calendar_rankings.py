"""Reproduce the twelve calendar-month rankings from released city exposures."""
import argparse

import pandas as pd

from rank import COUNTS, DATA, METADATA, validate_monthly


def calendar_totals(monthly, cities):
    validate_monthly(monthly, cities)
    by_month = monthly.assign(calendar_month=monthly.month.dt.month.astype("int64"))
    return by_month.groupby(["city_id", "calendar_month"])[COUNTS].sum()


def score_metrics(cold, heat, cool_hours, warm_hours, neutral_hours, sums):
    valid = sums.valid_hours
    return pd.DataFrame({
        "comfort_score": (100 * (1 - (cold + heat) / (3 * valid))).clip(lower=0),
        "cold_loss": 100 * cold / (3 * valid),
        "heat_loss": 100 * heat / (3 * valid),
        "neutral_fraction": neutral_hours / valid,
        "cold_fraction": cool_hours / valid,
        "heat_fraction": warm_hours / valid,
        "valid_hours": valid,
        "coverage": valid / sums.target_hours,
    })


def calendar_ranking(monthly, cities):
    sums = calendar_totals(monthly, cities)
    result = score_metrics(sums.cold_sum, sums.heat_sum, sums.cool_hours, sums.warm_hours,
                           sums.comfortable_hours, sums)
    result["rank"] = result.groupby(level="calendar_month").comfort_score.rank(
        method="min", ascending=False).astype(int)
    measures = list(result.columns.drop("rank"))
    result = result.reset_index().merge(cities[METADATA], on="city_id", validate="many_to_one")
    return result[["calendar_month", "rank", *METADATA, *measures]].sort_values(
        ["calendar_month", "rank", "city_id"], ignore_index=True)


def verify_csv(table, path, nullable_ranks=()):
    reference = pd.read_csv(path, keep_default_na=False)
    for column in nullable_ranks:
        reference[column] = pd.to_numeric(reference[column].replace("", pd.NA)).astype("Int64")
    pd.testing.assert_frame_equal(table, reference, rtol=1e-12, atol=1e-10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="Check all published rows.")
    action.add_argument("--write", action="store_true", help="Regenerate the published CSV.")
    args = parser.parse_args()
    cities = pd.read_csv(DATA / "cities.csv", keep_default_na=False)
    table = calendar_ranking(pd.read_parquet(DATA / "monthly.parquet"), cities)
    path = DATA / "calendar_rankings.csv"
    if args.write:
        table.to_csv(path, index=False)
    else:
        verify_csv(table, path)
    print(f"{len(table):,} city and calendar-month results.")
