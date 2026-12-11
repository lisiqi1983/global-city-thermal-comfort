"""Build and check tourism and relocation rankings from released grid summaries."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "outdoor"
GRID = ["city_id", "grid_lat", "grid_lon"]
YEARS = 20
MIN_COVERAGE_PCT = 90
SCENARIOS = {
    "activity_dry": "dry", "activity_shower": "shower", "activity_light": "light",
    "daylight_dry": "sun_dry", "daylight_shower": "sun", "daylight_light": "sun_light",
}
DEFAULT = "activity_shower"
THERMAL = {"activity": "thermal", "daylight": "sun_thermal"}
WINDOWS = [f"{prefix}{n}" for prefix in (*SCENARIOS.values(), *THERMAL.values()) for n in (2, 3, 4)]
COUNTS = ["days", "complete", "cold13_rain_hours", "rain_blocked_days", "wet_no_window_spell_days", *WINDOWS]


def altitude_factor(height):
    """Fitness score, calibrated to the lowland/4,100 m study and capped at 2,000 m."""
    def denominator(m):
        return 0.95 + 0.05 * np.exp(0.65 * ((m - 2500) / 1000))

    power = np.log(36.62 / 46.84) / np.log(denominator(0) / denominator(4100))
    f = (denominator(2000) / denominator(height.clip(lower=2000))) ** power
    return f.where(height.le(5100) & np.isfinite(height))


def air_score(c):
    """Score a five-year mean concentration in micrograms per cubic metre."""
    return 100 * 1.095 ** (-((c - 5).clip(lower=0)) / 10)


def weighted_median(values, weights):
    if values.isna().any():
        return np.nan
    order = values.to_numpy().argsort()
    cum = np.cumsum(weights.to_numpy()[order])
    return values.iloc[order[np.searchsorted(cum, weights.sum() / 2)]]


def environment_summaries(cells, weights):
    if (cells.weight <= 0).any() or not np.isfinite(cells.weight).all():
        raise ValueError("Positive finite population weights are required.")
    if cells.duplicated(["city_id", "lat", "lon"]).any():
        raise ValueError("Duplicate population cell within an urban area.")
    actual = cells.groupby(GRID).weight.sum().sort_index()
    expected = weights.set_index(GRID).weight.sort_index()
    pd.testing.assert_index_equal(actual.index, expected.index, exact=False)
    np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=1e-6)
    np.testing.assert_allclose(actual.groupby("city_id").sum(), 1, atol=1e-8, rtol=0)
    if not cells.pm_source.isin(["fine", "coarse", "missing"]).all():
        raise ValueError("Unknown PM source code.")
    if not cells.pm_source.eq("missing").equals(cells.pm25.isna()):
        raise ValueError("PM missing flags disagree with the concentration field.")
    for name in ("pm25", "pm25_coarse", "pm25_long"):
        if (~np.isfinite(cells[name].dropna())).any() or cells[name].dropna().lt(0).any():
            raise ValueError(f"Invalid concentration in {name}.")

    f = altitude_factor(cells.elevation_m)
    a = air_score(cells.pm25)
    np.testing.assert_allclose(cells.F, f, equal_nan=True, atol=1e-9)
    np.testing.assert_allclose(cells.air_score, a, equal_nan=True, atol=1e-5)
    w = cells.weight
    factors = cells[GRID + ["weight"]].copy()
    factors["w_f"] = w * f.fillna(0)
    factors["w_f2_lo"] = w * f.fillna(0) ** 2
    factors["w_f2_hi"] = w * f.fillna(1) ** 2
    factors["w_valid_f"] = w * f.notna()
    factors["w_valid_air"] = w * a.notna()
    factors["w_fine"] = w * cells.pm_source.eq("fine")
    factors["w_pm"] = w * cells.pm25.fillna(0)
    factors["w_air"] = w * a.fillna(0)
    for variant, score in (("", a), ("_coarse", air_score(cells.pm25_coarse)),
                           ("_long", air_score(cells.pm25_long))):
        factors[f"w_air_f2_lo{variant}"] = w * score.fillna(0) * f.fillna(0) ** 2
        factors[f"w_air_f2_hi{variant}"] = w * score.fillna(100) * f.fillna(1) ** 2
        factors[f"missing_pm{variant}"] = score.isna().astype(int)
    factors["missing_f"] = f.isna().astype(int)
    factors = factors.groupby(GRID, as_index=False).sum()
    summaries = []
    for city, group in cells.groupby("city_id"):
        elevation = group.elevation_m
        weight = group.weight
        summaries.append({
            "city_id": city, "elevation_m": weighted_median(elevation, weight),
            "above_2000_pct": (100 * weight[elevation.gt(2000)].sum() / weight.sum()
                               if elevation.notna().all() else np.nan),
        })
    return factors, pd.DataFrame(summaries)


def check_weather(weather, factors):
    keys = GRID + ["calendar_month"]
    if weather.duplicated(keys).any() or weather.calendar_month.isna().any():
        raise ValueError("Weather grid and calendar month must be unique.")
    if not weather.calendar_month.isin(range(1, 13)).all():
        raise ValueError("Unknown calendar month.")
    periods = weather.groupby(GRID).size().sort_index()
    pd.testing.assert_index_equal(periods.index, factors.set_index(GRID).sort_index().index, exact=False)
    if not periods.eq(12).all() or not np.isfinite(weather[COUNTS]).all().all():
        raise ValueError("Every grid requires twelve months of finite counts.")
    if (weather[COUNTS] < 0).any().any() or (weather.complete > weather.days).any():
        raise ValueError("Invalid weather observation counts.")
    if (weather[WINDOWS].gt(weather.complete, axis=0)).any().any():
        raise ValueError("A window count exceeds the number of complete days.")
    for prefix in (*SCENARIOS.values(), *THERMAL.values()):
        if ((weather[f"{prefix}4"] > weather[f"{prefix}3"]) |
                (weather[f"{prefix}3"] > weather[f"{prefix}2"])).any():
            raise ValueError(f"Window counts are not nested for {prefix}.")
    for duration in (2, 3, 4):
        for lo, hi in (("dry", "shower"), ("shower", "light"), ("sun_dry", "sun"),
                       ("sun", "sun_light"), ("sun_dry", "dry"), ("sun", "shower"), ("sun_light", "light"),
                       ("light", "thermal"), ("sun_light", "sun_thermal"), ("sun_thermal", "thermal")):
            if (weather[f"{lo}{duration}"] > weather[f"{hi}{duration}"]).any():
                raise ValueError(f"Window counts disagree for {lo}, {hi}.")
    target = pd.date_range("2006-01-01", "2025-12-31", freq="D")
    expected = pd.Series(target.month).value_counts()
    if not (weather.days == weather.calendar_month.map(expected)).all():
        raise ValueError("Calendar day counts disagree with the reference period.")


def score_period(counts, factors, city_environment, monthly):
    grid = counts.merge(factors, on=GRID, validate="many_to_one")
    keys = ["city_id", "month"] if monthly else ["city_id"]
    values = grid[keys].copy()
    values["weight"] = grid.weight
    values["missing_weather"] = grid.complete.eq(0).astype(int)
    values["missing_f"] = grid.missing_f
    # An exact perfect score must remain 100 for every footprint, even when
    # summing floating-point population weights rounds in opposite directions.
    perfect = {}
    group_keys = [grid[key] for key in keys]
    no_altitude_loss = grid.w_f.eq(grid.weight) & grid.missing_f.eq(0)
    perfect["weather_coverage_pct"] = grid.complete.eq(grid.days).groupby(group_keys).all()
    values["weather_coverage_pct"] = 100 * grid.weight * grid.complete / grid.days
    for name, col in (("wet_spell_days", "wet_no_window_spell_days"),
                      ("rain_blocked_days", "rain_blocked_days"), ("cold_rain_hours", "cold13_rain_hours")):
        values[name] = grid.weight * grid[col] / YEARS
    denominator = 3 * grid.complete.where(grid.complete > 0)
    for time, prefix in THERMAL.items():
        count = grid[[f"{prefix}{n}" for n in (2, 3, 4)]].sum(axis=1)
        thermal = 100 * count / denominator
        column = f"outdoor_thermal_{time}"
        values[column] = grid.weight * thermal.fillna(0)
        perfect[column] = count.eq(denominator).groupby(group_keys).all()
    for scenario, prefix in SCENARIOS.items():
        total_windows = grid[[f"{prefix}{n}" for n in (2, 3, 4)]].sum(axis=1)
        rate = 100 * total_windows / denominator
        values[f"outdoor_{scenario}"] = grid.weight * rate.fillna(0)
        values[f"travel_{scenario}"] = grid.w_f * rate.fillna(0)
        all_windows = total_windows.eq(denominator)
        perfect[f"outdoor_{scenario}"] = all_windows.groupby(group_keys).all()
        perfect[f"travel_{scenario}"] = (all_windows & no_altitude_loss).groupby(group_keys).all()
        values[f"days2_{scenario}"] = grid.weight * grid[f"{prefix}2"] / YEARS
        if scenario == DEFAULT:
            base = rate
    values["outdoor"] = grid.weight * base.fillna(0)
    perfect["outdoor"] = perfect[f"outdoor_{DEFAULT}"]
    if not monthly:
        perfect["air_coverage_pct"] = grid.missing_pm.eq(0).groupby(group_keys).all()
        perfect["altitude_coverage_pct"] = grid.missing_f.eq(0).groupby(group_keys).all()
        perfect["fine_air_coverage_pct"] = grid.w_fine.eq(grid.weight).groupby(group_keys).all()
        values["altitude_coverage_pct"] = 100 * grid.w_valid_f
        values["air_coverage_pct"] = 100 * grid.w_valid_air
        values["fine_air_coverage_pct"] = 100 * grid.w_fine
        values["w_valid_air"] = grid.w_valid_air
        values["w_pm"] = grid.w_pm
        values["w_air"] = grid.w_air
        # When weather fails the coverage rule, bound its contribution over all
        # calendar days: unobserved windows may all fail or all qualify.
        fraction = grid.complete / grid.days
        observed = base.fillna(0)
        values["weather_adjust_lo"] = 0.8 * (fraction * observed - observed) * grid.w_f2_lo
        values["weather_adjust_hi"] = (0.8 * (fraction * observed + 100 * (1 - fraction) - base.fillna(100))
                                       * grid.w_f2_hi)
        for variant in ("", "_coarse", "_long"):
            values[f"missing_pm{variant}"] = grid[f"missing_pm{variant}"]
            values[f"relocation_low{variant}"] = (0.8 * base.fillna(0) * grid.w_f2_lo
                                                  + 0.2 * grid[f"w_air_f2_lo{variant}"])
            values[f"relocation_high{variant}"] = (0.8 * base.fillna(100) * grid.w_f2_hi
                                                   + 0.2 * grid[f"w_air_f2_hi{variant}"])
    sums = values.groupby(keys).sum()
    total_weight = sums.weight
    missing_weather = sums.missing_weather.gt(0) | (sums.weather_coverage_pct / total_weight < MIN_COVERAGE_PCT)
    missing_f = sums.missing_f.gt(0)
    result = sums.drop(columns=["weight", "missing_weather", "missing_f"]).div(total_weight, axis=0)
    for column, is_perfect in perfect.items():
        result.loc[is_perfect, column] = 100
    for scenario in SCENARIOS:
        result.loc[missing_weather | missing_f, f"travel_{scenario}"] = np.nan
    outdoor_cols = [c for c in result if c == "outdoor" or c.startswith("outdoor_")]
    result.loc[missing_weather, outdoor_cols] = np.nan
    if not monthly:
        known = sums.w_valid_air.where(sums.w_valid_air > 0)
        result["pm25"] = sums.w_pm / known
        result["air_score"] = sums.w_air / known
        result = result.drop(columns=["w_pm", "w_air", "w_valid_air"])
        for variant in ("", "_coarse", "_long"):
            result.loc[missing_weather, f"relocation_low{variant}"] += result.loc[missing_weather, "weather_adjust_lo"]
            result.loc[missing_weather, f"relocation_high{variant}"] += result.loc[missing_weather, "weather_adjust_hi"]
            absent = missing_weather | missing_f | sums[f"missing_pm{variant}"].gt(0)
            # Rank point estimates only when all positive-weight cells have inputs.
            result[f"relocation{variant}"] = result[f"relocation_low{variant}"].where(~absent)
            result = result.drop(columns=f"missing_pm{variant}")
        result = result.drop(columns=["weather_adjust_lo", "weather_adjust_hi"])
        result = result.join(city_environment.set_index("city_id"), validate="one_to_one")
        result["rank_relocation"] = result.relocation.rank(method="min", ascending=False).astype("Int64")
    default_travel = result["travel_" + DEFAULT]
    if monthly:
        default_travel = default_travel.groupby(level="month")
    result["rank_travel"] = default_travel.rank(method="min", ascending=False).astype("Int64")
    result = result.reset_index()
    if monthly:
        result["month"] = result.month.astype("int64")
    return result


def tables(source):
    weather = pd.read_parquet(source / "window_counts.parquet")
    factors = pd.read_parquet(source / "environment_weights.parquet")
    city_environment = pd.read_csv(source / "elevation_summary.csv")
    check_weather(weather, factors)
    annual_counts = weather.groupby(GRID, as_index=False)[COUNTS].sum()
    annual = score_period(annual_counts, factors, city_environment, False)
    monthly = score_period(weather.rename(columns={"calendar_month": "month"}), factors, city_environment, True)
    return {"annual": annual, "monthly": monthly}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=OUT, help="Directory for public inputs and outputs.")
    parser.add_argument("--weights", type=Path, default=DATA / "grid_weights.csv")
    parser.add_argument("--environment", type=Path, help="Sampled population-cell Parquet from the upstream rebuild.")
    parser.add_argument("--weather", type=Path, help="Weather-grid count Parquet from the upstream rebuild.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Write rankings, optionally refreshing their upstream inputs.")
    mode.add_argument("--check", action="store_true", help="Recompute and compare every released CSV field.")
    args = parser.parse_args()
    if bool(args.environment) != bool(args.weather) or (args.environment and args.check):
        parser.error("--weather and --environment must be supplied together with --write")
    if args.environment:
        args.data.mkdir(exist_ok=True, parents=True)
        factors, city_environment = environment_summaries(pd.read_parquet(args.environment), pd.read_csv(args.weights))
        weather = pd.read_parquet(args.weather, columns=GRID + ["calendar_month"] + COUNTS)
        check_weather(weather, factors)
        weather.sort_values(GRID + ["calendar_month"]).to_parquet(args.data / "window_counts.parquet", index=False)
        factors.to_parquet(args.data / "environment_weights.parquet", index=False)
        city_environment.to_csv(args.data / "elevation_summary.csv", index=False, lineterminator="\n")
    for name, table in tables(args.data).items():
        path = args.data / f"{name}.csv"
        if args.write:
            table.to_csv(path, index=False, lineterminator="\n")
        else:
            ranks = {c: "Int64" for c in table if c.startswith("rank_")}
            expected = pd.read_csv(path, dtype=ranks)
            pd.testing.assert_frame_equal(table, expected, rtol=1e-12, atol=1e-12)
        print(f"{name}: {len(table):,} rows")


if __name__ == "__main__":
    main()
