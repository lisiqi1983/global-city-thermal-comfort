"""Build the outdoor comfort tables from hourly weather and environment_weights.

Run with the hourly archive from pipeline/download.py and the published data:
    python pipeline/comfort_outlook.py --workers 4

The default build uses a temporary directory for unpacked weather and UTCI.
--split-archive-root follows outdoor_windows.py. To reuse existing arrays, pass
--weather-cache and --utci-cache together. Weather arrays are named VAR.npy in
each area subdirectory (world, or mainland and world for a split cache).
UTCI arrays, 16 grid cells per batch, are AREA-START.npy with four-digit
zero-based offsets. Grid ordering is latitude then longitude within each area.
All results are checked against the independently published Li-13 exposures.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import thermofeel as tf

import outdoor_windows as ow
import weather_io
from model import li13_cold, local_window, penalties, thermal_interval
from outdoor_scores import DATA, GRID, MIN_COVERAGE_PCT, YEARS
from rebuild_monthly import VARS

OUT = DATA / "outdoor" / "comfort"
BATCH = 16
N_HOURS = int((ow.STOP - ow.START) / ow.HOUR)
MONTH = np.asarray(ow.DATES.month)
PERIODS = np.arange(13)  # 0 = entire archive, then the twelve calendar months
SCALE = 100 / 3
TRACE = 0.1 + 1e-8
SCORES = ["thermal", "travel_outdoor", "travel", "travel_flex", "travel_flex_outdoor"]
TRIPS = [f"trip_{n}" for n in range(4)] + [
    "trip_2plus", "trip_2plus_3h", "trip_2plus_light", "trip_2plus_sun", "trip_2plus_precip"
]


def totals(values, months=MONTH):
    result = np.bincount(months, weights=values, minlength=13)
    result[0] = result.sum()
    return result


TARGET = totals(np.ones(len(MONTH))).astype(int)
TRIP_TARGET = totals(np.ones(len(MONTH)-2), MONTH[:-2]).astype(int)


def averaged(values, valid, counts):
    sums = totals(values[valid], MONTH[:len(valid)][valid])
    return np.divide(sums, counts, out=np.full(13, np.nan), where=counts > 0)


def local(series, index, fraction):
    first = series[index].astype(float)
    if fraction is None:
        return first
    return np.where(fraction == 0, first, (1-fraction)*first + fraction*series[index+1])


def hit(values, length=4):
    """At least one contiguous run of the requested length in each day."""
    return np.logical_and.reduce([values[:, j:j+16-length] for j in range(length)]).any(axis=1)


def trip_count(good):
    """Keep the first day's month. Never compress missing days out of the calendar."""
    return good[:-2].astype(np.int8) + good[1:-1] + good[2:]


def rain_cost(rain):
    x = np.clip((rain - .1) / 2.4, 0, 1)
    y = sum(x / (a + (1-a)*x) for a in (.60, .32, .30)) / 3
    return np.where(rain <= TRACE, 0., y)


def daily_costs(base, utci):
    q = base * (1 + np.clip((13-utci) / 13, 0, 1))
    windows = sum(q[:, i:i+12] for i in range(4)) / 4
    flex = windows.copy()
    for step in (1, 2):
        np.minimum(flex[:, :-step], windows[:, step:], out=flex[:, :-step])
        np.minimum(flex[:, step:], windows[:, :-step], out=flex[:, step:])
    return windows.min(1)*SCALE, flex.mean(1)*SCALE, q.mean(1)*SCALE


@lru_cache(maxsize=4)
def heat_clock(zone):
    times = pd.date_range(ow.START, periods=N_HOURS-1, freq="h")
    selected, overlap, months = local_window(times, zone)
    return selected, overlap, months % 12 + 1


def thermal_exposure(utci, clock):
    """Apply nonlinear penalties in the original UTC intervals, before local pooling."""
    selected, overlap, months = clock
    u = utci[selected]
    valid = np.isfinite(u)
    penalty = np.where(valid, li13_cold(u) + penalties(u)[1], 0)
    return (totals(penalty * overlap, months), totals(valid * overlap, months),
            totals(((u > 32) & valid) * overlap, months), totals(((u < 0) & valid) * overlap, months))


def local_heat(loss, hours, pooled_rate, expected):
    """Fill unavailable cell-hours with the city-period mean to retain population weights.

    Sum(w * (loss + (expected-hours)*pooled_rate)) / expected = pooled_rate.
    Weather availability cannot change the resident elevation or pollution mix.
    """
    return 100 - SCALE * (loss + (expected-hours)*pooled_rate) / expected


@lru_cache(maxsize=4)
def night_clock(zone):
    """Enumerate real UTC instants at local whole hours 22 through 06, including DST folds."""
    ticks = pd.date_range(ow.START, ow.STOP, freq="15min", inclusive="left", tz="UTC")
    wall = ticks.tz_convert(zone).tz_localize(None).to_numpy(dtype="datetime64[m]")
    minutes = (wall - np.datetime64("2006-01-01T22:00", "m")).astype(np.int64)
    if np.any(minutes % 15):
        raise ValueError(f"Offset not aligned to the quarter-hour grid in {zone}")
    day = minutes // 1440
    ix = np.flatnonzero((day >= 0) & (day < len(MONTH)) & (minutes % 1440 < 540) & (minutes % 60 == 0))
    labels, starts = np.unique(day[ix], return_index=True)
    np.testing.assert_array_equal(labels, np.arange(len(MONTH)))
    if np.any(np.diff(day[ix]) < 0):
        raise ValueError("Decreasing local night labels")
    return ix // 4, (ix % 4) / 4., starts


def diagnostics(air, dew, ix, frac, zone):
    def midpoint(x):
        return (x[:-1].astype(float) + x[1:]) / 2

    temp = midpoint(air)
    td = np.minimum(temp, midpoint(dew))
    es = tf.calculate_saturation_vapour_pressure
    rh = local(100 * es(td+273.15) / es(temp+273.15), ix, frac)
    nights, offsets, starts = night_clock(zone)
    low = np.minimum.reduceat(local(air, nights, offsets), starts)
    if not (np.isfinite(low).all() and np.isfinite(rh).all() and rh.min() >= 0 and rh.max() <= 100+1e-8):
        raise ValueError("Incomplete or invalid hourly temperature or humidity")
    return totals((rh < 30).mean(axis=1)) / TARGET, totals(low >= 25.) / YEARS


def trip_rates(u, rain, snow, sun, good_start, n):
    mild = (u >= 13) & (u <= 26)
    ok = mild & (rain <= TRACE)
    days = trip_count(hit(ok))
    cases = [days == i for i in range(4)] + [
        days >= 2,
        trip_count(hit(ok, 3)) >= 2,
        trip_count(hit(mild & (rain <= .2+1e-8))) >= 2,
        trip_count(hit(ok & sun)) >= 2,
        trip_count(hit(mild & (rain + snow <= TRACE))) >= 2,
    ]
    return {key: averaged(values, good_start, n) for key, values in zip(TRIPS, cases, strict=True)}


def batch_path(folder, area, start):
    return folder / f"{area}-{start:04d}.npy"


@lru_cache(maxsize=2)
def weather(folder):
    return [np.load(folder / f"{v}.npy", mmap_mode="r") for v in VARS]


@lru_cache(maxsize=8)
def read_batch(path):
    arr = np.load(path, mmap_mode="r")
    if arr.shape[1] != N_HOURS-1:
        raise ValueError(f"Wrong UTCI length in {path}")
    return arr


def prepare_batch(job):
    source, folder, out, area, points, start = job
    weather_io.ROOT = source
    met = weather(folder)
    rad = weather_io.radiant_temperature(points, ow.START, ow.STOP-ow.HOUR)
    arr = np.empty(rad.shape, dtype=float)
    for i, radiation in enumerate(rad):
        _, _, u, valid = thermal_interval(*(x[start+i] for x in met[:4]), radiation)
        arr[i] = np.where(valid, u, np.nan)
    np.save(batch_path(out, area, start), arr)


def build_jobs(args, root):
    cities = pd.read_csv(DATA / "cities.csv")
    weights = pd.read_csv(DATA / "grid_weights.csv")
    env = pd.read_parquet(DATA / "outdoor/environment_weights.parquet")
    pd.testing.assert_index_equal(env.set_index(GRID).sort_index().index, weights.set_index(GRID).sort_index().index)
    if env.duplicated(GRID).any() or env[["missing_pm", "missing_f"]].to_numpy().any():
        raise ValueError("This version requires complete elevation and air coverage")
    np.testing.assert_allclose(env.groupby("city_id").weight.sum(), 1., atol=1e-10, rtol=0)
    # Keep the point order and 16-cell batches identical across split and
    # unified archives. At CERES tile boundaries, changing a batch can reorder
    # float32 additions. A prebuilt world-only cache uses a single grid index.
    grouped = not args.weather_cache or (args.weather_cache / "mainland").exists()
    mainland = cities.eligibility_basis.eq("administrative_urban_residents")
    groups = cities.groupby(mainland) if grouped else [(False, cities)]
    batches, jobs = [], []
    for inland, group in groups:
        area = "mainland" if inland else "world"
        folder = (args.weather_cache or root) / area
        out = args.utci_cache or root
        uses = env.merge(group[["city_id","timezone"]], on="city_id", validate="many_to_one")
        points = uses[GRID[1:]].drop_duplicates().sort_values(GRID[1:]).to_numpy()
        if not args.weather_cache:
            source = args.split_archive_root or DATA.parent / "cache"
            if inland and args.split_archive_root:
                source = source / "china_revision"
            folder.mkdir()
            weather_io.ROOT = source
            with ThreadPoolExecutor(max_workers=min(4, args.workers)) as pool:
                list(pool.map(ow.unpack, [(v, points, folder) for v in VARS]))
            batches.extend((source,folder,out,area,points[i:i+BATCH],i) for i in range(0,len(points),BATCH))
        for field in weather(folder):
            if field.shape != (len(points), N_HOURS):
                raise ValueError(f"Wrong shape for {field.filename}")
        weather.cache_clear()
        del field
        index = {tuple(p):i for i,p in enumerate(points)}
        for (zone,cid), cells in uses.groupby(["timezone","city_id"]):
            grids = [(index[r.grid_lat,r.grid_lon], r._asdict()) for r in cells.itertuples(index=False)]
            jobs.append((cid, zone, area, folder, out, grids))
    if batches:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(prepare_batch, batches))
    return jobs


def calculate(job):
    cid, zone, area, folder, out, grids = job
    air, dew, _, _, total, snowfall = weather(folder)
    ix, frac, sin_dec, cos_dec, angle = ow.local_slots(zone)
    complete = np.ones(len(MONTH), dtype=bool)
    rain = np.zeros(ix.shape)
    snow = np.zeros(ix.shape)
    pooled = np.zeros((4, 13))
    fields = defaultdict(lambda: np.zeros(13))
    cells = []
    for j, grid in grids:
        w = grid["weight"]
        raw = read_batch(batch_path(out, area, j // BATCH * BATCH))[j % BATCH]
        u = local(raw, ix, frac)
        complete &= np.isfinite(u).all(axis=1)
        # Accumulations are labelled by interval end. A city has one regional
        # rain series, but cold amplification and usable windows vary by cell.
        rain += w * local(np.maximum(0, total[j, 1:] - snowfall[j, 1:]), ix, frac)
        snow += w * local(snowfall[j, 1:], ix, frac)
        exposure = thermal_exposure(raw, heat_clock(zone))
        pooled += w * np.asarray(exposure)
        cells.append((grid, u, *exposure[:2]))
        dry, nights = diagnostics(air[j], dew[j], ix, frac, zone)
        fields["rh_below30"] += w * dry
        fields["hot_nights"] += w * nights

    if not np.isfinite(rain + snow).all():
        raise ValueError(f"Incomplete precipitation for city {cid}")
    days = totals(complete).astype(int)
    starts = trip_count(complete) == 3
    trips = totals(starts, MONTH[:-2]).astype(int)
    base = rain_cost(rain)
    losses, hours, hot, cold = pooled
    rate = losses / hours
    for grid, u, loss, available in cells:
        w = grid["weight"]
        heat = local_heat(loss, available, rate, 15 * TARGET)
        best, flex, routine = (averaged(x, complete, days) for x in daily_costs(base, u))
        # Clip the final period score in each cell. Hourly and daily deficits
        # still count in full. Environmental weights already include population.
        outdoor = np.clip(heat - best, 0, 100)
        limited = np.clip(heat - flex, 0, 100)
        daily = np.clip(heat - routine, 0, 100)
        fields["thermal"] += w * np.clip(heat, 0, 100)
        fields["travel_outdoor"] += w * outdoor
        fields["travel"] += grid["w_f"] * outdoor
        fields["travel_flex_outdoor"] += w * limited
        fields["travel_flex"] += grid["w_f"] * limited
        fields["relocation_outdoor"] += w * daily
        fields["relocation"] += .8 * grid["w_f2_lo"] * daily + .2 * grid["w_air_f2_lo"]
        lat, lon = np.deg2rad([grid["grid_lat"], grid["grid_lon"]])
        sun = (np.sin(lat)*sin_dec + np.cos(lat)*cos_dec*np.cos(angle + lon) > 0).reshape(ix.shape)
        for key, values in trip_rates(u, rain, snow, sun, starts, trips).items():
            fields[key] += w * values

    for key in TRIPS + ["rh_below30"]:
        fields[key] = np.clip(fields[key], 0, 1)
    for key in SCORES + ["relocation", "relocation_outdoor"]:
        fields[key] = np.where(fields[key] <= 1e-10, 0., fields[key])
    return pd.DataFrame(dict(city_id=cid, month=PERIODS, valid_days=days, target_days=TARGET,
                             trip_starts=trips, trip_target=TRIP_TARGET, thermal_raw=100-SCALE*rate,
                             thermal_hours=hours, hot_hours=hot/hours, cold_hours=cold/hours, **fields))


def coverage(n, target):
    return n * 100 >= MIN_COVERAGE_PCT * target


def toughest(monthly):
    """Find the lowest outdoor score over a cycle of three climatological months."""
    def months(key):
        return monthly.pivot(index="city_id", columns="month", values=key).reindex(columns=range(1, 13))

    def quarters(table):
        x = table.to_numpy()
        return x + np.roll(x, -1, axis=1) + np.roll(x, -2, axis=1)

    days = months("valid_days")
    valid = coverage(days, months("target_days")).all(axis=1)
    scores = quarters(days * months("relocation_outdoor")) / quarters(days)
    result = pd.DataFrame(dict(tough_start=scores.argmin(1)+1, tough_outdoor=scores.min(1)), index=days.index)
    return result.loc[valid]


def check_thermal(frame):
    keys = ["city_id", "month"]
    base = pd.read_parquet(DATA / "monthly.parquet", columns=keys + ["valid_hours", "heat_sum"])
    li = pd.read_parquet(DATA / "li13/v1/monthly.parquet", columns=keys + ["cold13_sum"])
    raw = base.merge(li, on=keys, validate="one_to_one")
    raw["month"] = raw.month.dt.month
    ref = raw.groupby(keys).sum()
    actual = frame[frame.month > 0].set_index(keys).sort_index()
    pd.testing.assert_index_equal(ref.index, actual.index, exact=False)
    expected = 100 - SCALE * (ref.heat_sum + ref.cold13_sum) / ref.valid_hours
    # The Li-13 build interpolated radiant flux for the entire grid at once.
    # Its float32 summation order can differ slightly from batched interpolation.
    np.testing.assert_allclose(actual.thermal_raw, expected, rtol=0, atol=1e-6)
    np.testing.assert_allclose(actual.thermal_hours, ref.valid_hours, rtol=0, atol=1e-8)
    yearly = pd.read_csv(DATA / "li13/v1/ranking.csv").set_index("city_id").sort_index()
    annual = frame[frame.month == 0].set_index("city_id").sort_index()
    pd.testing.assert_index_equal(annual.index, yearly.index)
    np.testing.assert_allclose(annual.thermal_raw, yearly.comfort_score, rtol=0, atol=1e-6)


def tables(frame):
    check_thermal(frame)
    if not np.isfinite(frame.to_numpy()).all():
        raise ValueError("Missing or nonfinite data before coverage checks")
    np.testing.assert_allclose(frame[TRIPS[:4]].sum(axis=1), 1., atol=1e-10, rtol=0)
    np.testing.assert_allclose(frame.trip_2 + frame.trip_3, frame.trip_2plus, atol=1e-10, rtol=0)
    for lower, upper in [("travel", "travel_outdoor"), ("travel_outdoor", "thermal"),
                         ("travel_flex", "travel_flex_outdoor"), ("travel_flex", "travel"),
                         ("travel_flex_outdoor", "travel_outdoor"), ("relocation_outdoor", "thermal"),
                         ("trip_2plus_sun", "trip_2plus"), ("trip_2plus_precip", "trip_2plus"),
                         ("trip_2plus", "trip_2plus_3h"), ("trip_2plus", "trip_2plus_light")]:
        if (frame[lower] > frame[upper] + 1e-10).any():
            raise ValueError(f"Unexpected {lower} exceeding {upper}")
    ok = coverage(frame.valid_days, frame.target_days)
    frame.loc[~ok, SCORES[1:] + ["relocation", "relocation_outdoor"]] = np.nan
    frame.loc[~coverage(frame.trip_starts, frame.trip_target), TRIPS] = np.nan
    for metric in ("travel", "travel_flex"):
        frame["rank_" + metric] = frame.groupby("month")[metric].rank(ascending=False, method="min").astype("Int64")
    annual = frame[frame.month == 0].drop(columns="month").sort_values("city_id")
    annual["rank_relocation"] = annual.relocation.rank(ascending=False, method="min").astype("Int64")
    monthly = frame[frame.month != 0].sort_values(["city_id", "month"])
    annual = annual.join(toughest(monthly), on="city_id", validate="one_to_one")
    annual["tough_start"] = annual.tough_start.astype("Int64")
    common = ["valid_days", "target_days", "trip_starts", "trip_target", *SCORES, "rank_travel",
              "rank_travel_flex", *TRIPS, "rh_below30", "hot_nights", "hot_hours", "cold_hours",
              "thermal_raw", "thermal_hours"]
    extra = ["relocation_outdoor", "relocation", "rank_relocation", "tough_start", "tough_outdoor"]
    return annual[["city_id", *common, *extra]], monthly[["city_id", "month", *common]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUT)
    parser.add_argument("--split-archive-root", type=Path)
    parser.add_argument("--weather-cache", type=Path)
    parser.add_argument("--utci-cache", type=Path)
    parser.add_argument("--temp-dir", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if bool(args.weather_cache) != bool(args.utci_cache) or (args.weather_cache and args.split_archive_root):
        parser.error("Supply both caches, or use the original archive")
    with TemporaryDirectory(dir=args.temp_dir) as temp:
        jobs = build_jobs(args, Path(temp))
        frames = []
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for i, frame in enumerate(pool.map(calculate, jobs, chunksize=3), 1):
                frames.append(frame)
                if i % 100 == 0:
                    print(f"Calculated {i}/{len(jobs)} cities", flush=True)
    annual, monthly = tables(pd.concat(frames, ignore_index=True))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    annual.to_csv(args.out_dir / "annual.csv", index=False, lineterminator="\n")
    monthly.to_csv(args.out_dir / "monthly.csv", index=False, lineterminator="\n")
    print(f"Verified {len(annual)} annual and {len(monthly)} monthly records")


if __name__ == "__main__":
    main()
