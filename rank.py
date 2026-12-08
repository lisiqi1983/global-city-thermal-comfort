"""Rebuild and check the city rankings from the published monthly exposures."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
ANNUAL_HOURS = 365 * 15
MONTHS = pd.date_range("2006-01-01", "2025-12-01", freq="MS")
METADATA = ["city_id", "city", "country_or_area", "iso3", "province", "climate_area"]
COUNTS = [
    "target_hours",
    "valid_hours",
    "cold_sum",
    "heat_sum",
    "cool_hours",
    "warm_hours",
    "comfortable_hours",
    "cold_rain_hours",
    "rain_valid",
    "calm_hours",
]


def validate_monthly(monthly, cities):
    expected = pd.MultiIndex.from_product(
        [cities.city_id, MONTHS], names=["city_id", "month"]
    )
    observed = monthly.set_index(["city_id", "month"]).index
    if (
        not cities.city_id.is_unique
        or not observed.is_unique
        or not expected.sort_values().equals(observed.sort_values())
    ):
        raise ValueError(
            "Expected one row per city for each of the 240 local calendar months."
        )
    values = monthly[COUNTS].to_numpy()
    if not np.isfinite(values).all() or (values < -1e-9).any():
        raise ValueError("Expected nonnegative, finite monthly measures.")
    np.testing.assert_allclose(
        monthly.target_hours, monthly.month.dt.days_in_month * 15, atol=1e-7, rtol=0
    )
    np.testing.assert_allclose(
        monthly.valid_hours,
        monthly.cool_hours + monthly.warm_hours + monthly.comfortable_hours,
    )
    if (monthly.valid_hours > monthly.target_hours + 1e-7).any() or (
        monthly.valid_hours <= 0
    ).any():
        raise ValueError("Invalid monthly coverage.")


def rebuild(monthly, cities):
    validate_monthly(monthly, cities)
    sums = monthly.groupby("city_id")[COUNTS].sum().astype("float64")
    result = pd.DataFrame(index=sums.index)
    result["cold_penalty"] = ANNUAL_HOURS * sums.cold_sum / sums.valid_hours
    result["heat_penalty"] = ANNUAL_HOURS * sums.heat_sum / sums.valid_hours
    result["annual_penalty"] = result.cold_penalty + result.heat_penalty
    # Average the unbounded hourly penalties first. Only the city score has a floor.
    mean_penalty = result.annual_penalty / ANNUAL_HOURS
    result["comfort_score"] = (100 * (1 - mean_penalty / 3)).clip(lower=0)
    result["neutral_fraction"] = sums.comfortable_hours / sums.valid_hours
    result["cold_fraction"] = sums.cool_hours / sums.valid_hours
    result["heat_fraction"] = sums.warm_hours / sums.valid_hours
    result["coverage"] = sums.valid_hours / sums.target_hours
    result["rank"] = (
        result.comfort_score.rank(ascending=False, method="min").astype(int)
    )
    result = cities[METADATA].merge(result, on="city_id", validate="one_to_one")
    columns = [
        "rank",
        *METADATA,
        "comfort_score",
        "annual_penalty",
        "cold_penalty",
        "heat_penalty",
        "neutral_fraction",
        "cold_fraction",
        "heat_fraction",
        "coverage",
    ]
    return result[columns].sort_values(["rank", "city_id"]).reset_index(drop=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--monthly", type=Path, default=DATA / "monthly.parquet")
    cli.add_argument(
        "--out",
        type=Path,
        help="Write a separate CSV with the rebuilt rank and components.",
    )
    cli.add_argument(
        "--check", action="store_true", help="Compare every result to data/ranking.csv."
    )
    args = cli.parse_args()
    cities = pd.read_csv(DATA / "cities.csv", keep_default_na=False)
    ranking = rebuild(pd.read_parquet(args.monthly), cities)
    if args.check:
        reference = pd.read_csv(DATA / "ranking.csv", keep_default_na=False)
        pd.testing.assert_frame_equal(ranking, reference, rtol=1e-12, atol=1e-10)
        weights = pd.read_csv(DATA / "grid_weights.csv")
        if (
            weights.duplicated(["city_id", "grid_lat", "grid_lon"]).any()
            or (weights.weight <= 0).any()
        ):
            raise ValueError("Invalid city-to-grid weights.")
        per_city = weights.groupby("city_id").weight
        np.testing.assert_allclose(per_city.sum(), 1, rtol=0, atol=1e-10)
        pd.testing.assert_series_equal(
            per_city.size(),
            cities.set_index("city_id").weather_cell_count.sort_index(),
            check_names=False,
        )
        print(
            f"Verified all {len(ranking)} ranks and numerical results against the release."
        )
    if args.out:
        ranking.to_csv(args.out, index=False)
    if not args.check and not args.out:
        print(
            ranking[["rank", "city", "comfort_score"]].head(10).to_string(index=False)
        )
