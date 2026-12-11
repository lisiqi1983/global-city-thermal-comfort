"""Cross-check the released outdoor tables with each other and the hourly pilot."""
import calendar
import gzip
import json
import struct
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MODES = ("dry", "shower", "light")
PERIODS = ("activity", "daylight")
TRAVEL = [f"travel_{period}_{mode}" for period in PERIODS for mode in MODES]
DAYS = [f"days2_{period}_{mode}" for period in PERIODS for mode in MODES]
EPS = 1e-8

# Published-city IDs, followed by independently computed diagnostics from all
# 7,305 local dates. These checks do not use the new terrain or PM2.5 product.
# Columns: outdoor score; qualifying 2-hour days/year; days/year in wet spells.
PILOT = {
    530100: (78.440393, 316.349661, 4.617381),
    530300: (74.168378, 294.750000, 5.200000),
    2524: (77.070655, 335.174821, 3.553886),
    5386: (54.736226, 217.908689, 54.449939),
}
# Separate reads of the 2020–2024 fine PM rasters, sampled by bounding window
# for the same populations. Columns: PM in µg/m³, travel score, relocation score.
FINE_PM_REGRESSION = {
    530100: (24.438130, 78.440393, 79.519890),
    530300: (28.025941, 74.168260, 75.563416),
    2524: (15.187367, 73.246156, 72.171128),
    5386: (6.340543, 54.736226, 63.547201),
}


def close(actual, expected, name, atol=EPS):
    np.testing.assert_allclose(actual, expected, atol=atol, rtol=0, equal_nan=True,
                               err_msg=name)


def bounded(frame, columns, upper):
    for name in columns:
        values = frame[name]
        bad = values.notna() & ((values < -EPS) | (values > upper + EPS))
        assert not bad.any(), (name, frame.index[bad].tolist()[:5])


def check_scenarios(frame, max_days):
    bounded(frame, TRAVEL + ["weather_coverage_pct"], 100)
    bounded(frame, DAYS, max_days)
    for fields in (TRAVEL, DAYS):
        # An unavailable scenario must not become a zero or a rank.
        assert (frame[fields].isna().nunique(axis=1) == 1).all(), fields
    for score in ("travel", "days2"):
        for period in PERIODS:
            dry, shower, light = (frame[f"{score}_{period}_{mode}"] for mode in MODES)
            assert not ((dry > shower + EPS) | (shower > light + EPS)).any(), (score, period)
        for mode in MODES:
            assert not (frame[f"{score}_daylight_{mode}"] >
                        frame[f"{score}_activity_{mode}"] + EPS).any(), (score, mode)
    for period in PERIODS:
        for mode in MODES:
            outdoor = frame[f"outdoor_{period}_{mode}"]
            assert not (frame[f"travel_{period}_{mode}"] > outdoor + EPS).any()
            assert not (outdoor > frame[f"outdoor_thermal_{period}"] + EPS).any()
    thin = frame.weather_coverage_pct < 90-EPS
    assert frame.loc[thin, TRAVEL + ["outdoor", "rank_travel"]].isna().all().all()


def check_rank(frame, name, score, group=None):
    values = frame[score] if group is None else frame.groupby(level=group)[score]
    expected = values.rank(method="min", ascending=False)
    close(frame[name], expected, name)


def check_missing_inputs():
    from outdoor_scores import GRID, WINDOWS, environment_summaries, score_period

    # Two low-altitude grids with unequal populations. One grid is
    # comfortable on all ten observed days and the other on none.
    cells = pd.DataFrame({"city_id": [1, 1], "grid_lat": [1, 2], "grid_lon": [1, 2],
                          "lat": [1, 2], "lon": [1, 2], "weight": [.25, .75],
                          "elevation_m": [0, 1000], "F": [1., 1.], "pm_source": ["fine", "missing"],
                          "pm25": [5., np.nan], "pm25_coarse": [5., np.nan],
                          "pm25_long": [5., np.nan], "air_score": [100., np.nan]})
    counts = cells[GRID].assign(days=10, complete=10, cold13_rain_hours=0,
                                rain_blocked_days=0, wet_no_window_spell_days=0)
    for name in WINDOWS:
        counts[name] = [10, 0]
    factors, city = environment_summaries(cells, cells[GRID + ["weight"]])
    row = score_period(counts, factors, city, False).iloc[0]
    close(row[["outdoor", "travel_activity_shower", "air_coverage_pct", "relocation_low", "relocation_high"]]
          .to_numpy(dtype=float), [25, 25, 25, 25, 40], "partial air coverage")
    assert pd.isna(row.relocation) and pd.isna(row.rank_relocation) and row.rank_travel == 1

    counts.loc[1, "complete"] = 0
    row = score_period(counts, factors, city, False).iloc[0]
    close([row.weather_coverage_pct, row.relocation_low, row.relocation_high],
          [25, 25, 100], "partial weather coverage")
    assert pd.isna(row.outdoor) and pd.isna(row.rank_travel) and pd.isna(row.rank_relocation)

    counts.loc[1, "complete"] = 8
    row = score_period(counts, factors, city, False).iloc[0]
    close([row.weather_coverage_pct, row.relocation_low, row.relocation_high],
          [85, 25, 52], "known and unknown days in a low-coverage city")
    assert pd.isna(row.outdoor) and pd.isna(row.rank_travel)


def check_custom_blocks(released):
    public = ROOT / "site" / "custom-data" / "outdoor-v1"
    keys = ["city_id", "grid_lat", "grid_lon"]
    fields = ["city_id", "weight", "w_f", "w_f2_lo", "w_air", "w_air_f2_lo", "missing_pm", "missing_f"]
    env = pd.read_parquet(released / "environment_weights.parquet").sort_values(keys)
    meta = json.loads((public / "cells.json").read_text(encoding="utf-8"))
    assert meta["version"] == 1 and meta["columns"] == fields
    np.testing.assert_array_equal(np.asarray(meta["cells"]), env[fields].to_numpy())
    counts = pd.read_parquet(released / "window_counts.parquet").sort_values(keys + ["calendar_month"])
    expected_index = env[keys].merge(pd.DataFrame({"calendar_month": range(1, 13)}), how="cross")
    pd.testing.assert_frame_equal(counts[keys + ["calendar_month"]].reset_index(drop=True),
                                  expected_index, check_dtype=False)
    for mode in ("thermal", "shower"):
        counts[mode] = counts[[f"{mode}{n}" for n in (2, 3, 4)]].sum(axis=1)
    columns = ["days", "complete", "thermal", "shower"]
    total = np.zeros((len(env), 12, 4), dtype="int32")
    for start in (2006, 2011, 2016, 2021):
        with gzip.open(public / f"opportunities-{start}-{start+4}.zbin", "rb") as fp:
            assert struct.unpack("<4sHHII", fp.read(16)) == (b"OUT1", 1, start, len(env), 4)
            block = np.frombuffer(fp.read(), dtype="<u2").reshape(total.shape)
        month_days = [sum(calendar.monthrange(y, m)[1] for y in range(start, start+5))
                      for m in range(1, 13)]
        assert (block[:, :, 0] == month_days).all()
        assert (block[:, :, 1] <= block[:, :, 0]).all()
        assert (block[:, :, 2] <= 3 * block[:, :, 1]).all()
        assert (block[:, :, 3] <= block[:, :, 2]).all()
        total += block
    np.testing.assert_array_equal(total.reshape(-1, 4), counts[columns].to_numpy())


def main():
    check_missing_inputs()
    released = ROOT / "data" / "outdoor"
    check_custom_blocks(released)
    ids = pd.read_csv(ROOT / "data" / "cities.csv").city_id
    # Round-trip parsing reproduces Python binary64 ranking, including near ties.
    annual = pd.read_csv(released / "annual.csv", float_precision="round_trip").set_index("city_id")
    months = pd.read_csv(released / "monthly.csv", float_precision="round_trip").set_index(["city_id", "month"])
    assert ids.is_unique and len(ids) == 689
    assert annual.index.is_unique and set(annual.index) == set(ids)
    expected_months = pd.MultiIndex.from_product([ids, range(1, 13)], names=months.index.names)
    assert months.index.is_unique and months.index.sort_values().equals(expected_months.sort_values())
    actual_days = pd.date_range("2006-01-01", "2025-12-31", freq="D")
    days_by_month = pd.Series(actual_days.month).value_counts().sort_index()/20
    max_days = months.index.get_level_values("month").map(days_by_month).to_numpy()
    check_scenarios(annual, len(actual_days)/20)
    check_scenarios(months, max_days)
    check_rank(annual, "rank_travel", "travel_activity_shower")
    check_rank(annual, "rank_relocation", "relocation")
    check_rank(months, "rank_travel", "travel_activity_shower", "month")

    bounded(annual, ["outdoor", "air_score", "relocation", "relocation_low", "relocation_high",
                     "above_2000_pct", "air_coverage_pct", "altitude_coverage_pct", "fine_air_coverage_pct"], 100)
    bounded(annual, ["wet_spell_days", "rain_blocked_days"], len(actual_days)/20)
    assert not (annual.pm25.dropna() < 0).any()
    assert not (annual.fine_air_coverage_pct > annual.air_coverage_pct + EPS).any()
    assert not (annual.travel_activity_shower > annual.outdoor + EPS).any()
    assert not (annual.relocation_low > annual.relocation_high + EPS).any()
    scored = annual.relocation.notna()
    assert annual.loc[scored, ["relocation_low", "relocation_high"]].notna().all().all()
    close(annual.loc[scored, "relocation"], annual.loc[scored, "relocation_low"], "lower bound at scored cities")
    close(annual.loc[scored, "relocation"], annual.loc[scored, "relocation_high"], "upper bound at scored cities")
    assert not ((annual.air_coverage_pct < 100-EPS) & scored).any()
    assert not ((annual.altitude_coverage_pct < 100-EPS) & scored).any()
    low = (annual.above_2000_pct == 0) & (annual.altitude_coverage_pct >= 100-EPS) & scored
    close(annual.loc[low, "relocation"], (0.8*annual.outdoor + 0.2*annual.air_score)[low],
          "low-altitude relocation identity")
    close(annual.loc[low, "travel_activity_shower"], annual.loc[low, "outdoor"],
          "low-altitude travel identity")
    base = 0.8 * annual.outdoor + 0.2 * annual.air_score
    assert not (annual.relocation > base + EPS).any()

    # Counts per year add across months even when denominators for scores vary.
    for field in DAYS:
        total = months[field].groupby(level="city_id").sum(min_count=12)
        common = annual.index[annual[field].notna() & total.reindex(annual.index).notna()]
        close(annual.loc[common, field], total.loc[common], field)
    for city_id, reference in PILOT.items():
        actual = annual.loc[city_id, ["outdoor", "days2_activity_shower", "wet_spell_days"]]
        close(actual.to_numpy(dtype=float), reference, f"four-city regression: {city_id}", atol=2e-5)
    for city_id, reference in FINE_PM_REGRESSION.items():
        actual = annual.loc[city_id, ["pm25", "travel_activity_shower", "relocation"]]
        close(actual.to_numpy(dtype=float), reference, f"fine PM regression: {city_id}", atol=2e-5)
    print(f"{len(annual)} annual and {len(months)} monthly records checked; "
          f"{annual.rank_travel.count()} annual travel and {annual.rank_relocation.count()} relocation ranks.")


if __name__ == "__main__":
    main()
