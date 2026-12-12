"""Check both comfort tables using only the released data and core dependencies."""
from pathlib import Path

import numpy as np
import pandas as pd

from outdoor_scores import MIN_COVERAGE_PCT

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = DATA / "outdoor" / "comfort"
TRIPS = ["trip_0", "trip_1", "trip_2", "trip_3", "trip_2plus", "trip_2plus_sun",
         "trip_2plus_light", "trip_2plus_precip", "trip_2plus_3h"]


def check_table(table, monthly):
    def require(mask, message):
        if not np.asarray(mask).all():
            raise ValueError(f"{'Monthly' if monthly else 'Annual'} table: {message}")

    require(~np.isinf(table.to_numpy()).any(), "infinite value")
    days = table.valid_days
    target = table.target_days
    starts = table.trip_starts
    ok = 100 * days >= MIN_COVERAGE_PCT * target
    trips = 100 * starts >= MIN_COVERAGE_PCT * table.trip_target
    require(days.between(0, target) & starts.between(0, days), "invalid counts")
    require(starts <= table.trip_target, "invalid number of starts")
    require(table[TRIPS].notna().eq(trips, axis=0), "incorrect trip coverage gate")
    check = table.loc[trips]
    require((check[TRIPS] >= 0) & (check[TRIPS] <= 1), "invalid trip fraction")
    np.testing.assert_allclose(check[TRIPS[:4]].sum(axis=1), 1, atol=1e-10, rtol=0)
    np.testing.assert_allclose(check.trip_2 + check.trip_3, check.trip_2plus, atol=1e-10, rtol=0)
    for key in ["3h", "light", "sun", "precip"]:
        delta = check["trip_2plus_" + key] - check.trip_2plus
        require(delta >= -1e-10 if key in ("3h", "light") else delta <= 1e-10, key)
    for field in ("rh_below30", "cold_hours", "hot_hours"):
        require(table[field].between(0, 1), field)
    require(table.hot_nights.between(0, target / 20 + 1e-9), "hot nights")
    require(table.thermal.between(0, 100 + 1e-9), "thermal bounds")
    require(table.thermal_hours.between(15 * days - 1e-8, 15 * target + 1e-8), "hour bounds")
    for field in ("travel", "travel_flex") if monthly else ("travel", "travel_flex", "relocation"):
        score = table[field]
        outdoor = table[field + "_outdoor"]
        require((score.notna() == ok) & (outdoor.notna() == ok), field + " coverage")
        require(score[ok].between(0, 100 + 1e-9), field + " score bounds")
        require(outdoor[ok].between(0, table.thermal[ok] + 1e-9), field + " rain loss")
        if field != "relocation":
            require(score[ok] <= outdoor[ok] + 1e-9, field + " elevation")
        ranks = score.groupby(level="month") if monthly else score
        np.testing.assert_equal(table["rank_" + field].to_numpy(dtype=float),
                                ranks.rank(method="min", ascending=False).to_numpy(dtype=float))
    require(table.travel_flex[ok] <= table.travel[ok] + 1e-9, "limited vs. free schedule")
    return ok


def main():
    year = pd.read_csv(SOURCE / "annual.csv").set_index("city_id").sort_index()
    keys = ["city_id", "month"]
    month = pd.read_csv(SOURCE / "monthly.csv").set_index(keys).sort_index()
    cities = pd.read_csv(DATA / "cities.csv").city_id.sort_values()
    pd.testing.assert_index_equal(year.index, pd.Index(cities))
    pd.testing.assert_index_equal(month.index, pd.MultiIndex.from_product([cities, range(1, 13)], names=keys))
    dates = pd.date_range("2006-01-01", "2025-12-31")
    for field, index in [("target_days", dates), ("trip_target", dates[:-2])]:
        np.testing.assert_equal(year[field].to_numpy(), len(index))
        np.testing.assert_equal(month[field].to_numpy(), np.tile(np.bincount(index.month)[1:], len(year)))
    check_table(year, False)
    covered = check_table(month, True).groupby(level="city_id").all()
    for field in ["tough_start", "tough_outdoor"]:
        np.testing.assert_equal(year[field].notna().to_numpy(), covered.to_numpy())
    for field in ["valid_days", "thermal_hours", "trip_starts", "hot_nights"]:
        np.testing.assert_allclose(month[field].groupby(level="city_id").sum(), year[field], rtol=0, atol=1e-8)
    for field, weight in [("thermal_raw", "thermal_hours"), ("rh_below30", "target_days"),
                          ("hot_hours", "thermal_hours"), ("cold_hours", "thermal_hours")]:
        pooled = (month[field] * month[weight]).groupby(level="city_id").sum() / year[weight]
        np.testing.assert_allclose(pooled, year[field], atol=1e-8, rtol=0)
    original = pd.read_csv(DATA / "li13/v1/ranking.csv").set_index("city_id").sort_index()
    np.testing.assert_allclose(year.thermal_raw, original.comfort_score, atol=1e-6, rtol=0)
    print(f"Verified {len(year)} annual and {len(month)} city-month comfort records, ranks and coverage.")


if __name__ == "__main__":
    main()
