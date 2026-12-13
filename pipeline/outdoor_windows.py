"""Rebuild local-day outdoor opportunity counts from the ranking's hourly caches.

Run with --out-dir and optionally --split-archive-root pointing at a project with
separate original and china_revision archives. The default uses the pipeline's
unified cache. The temporary directory holds about 11 GB of unpacked inputs.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

START = pd.Timestamp("2005-12-31")
STOP = pd.Timestamp("2026-01-02")
DAY0 = pd.Timestamp("2006-01-01")
DATES = pd.date_range(DAY0, "2025-12-31", freq="D")
MONTHS = np.r_[0, np.flatnonzero(DATES.month[1:] != DATES.month[:-1]) + 1]
HOUR = pd.Timedelta(hours=1)
EPS = 1e-6


def unpack(job):
    """Write only the footprint grid points, keeping full time series contiguous."""
    import weather_io

    variable, points, folder = job
    size = int((STOP - START) / HOUR)
    buf = np.lib.format.open_memmap(folder / (variable + ".npy"), mode="w+",
                                    dtype="float32", shape=(len(points), size))
    ordered = pd.MultiIndex.from_arrays(points.T)
    offset = 0
    for path, start, end in weather_io.source_partitions(variable, START, STOP):
        if start != START + offset * HOUR:
            raise ValueError(f"Nonconsecutive weather archive at {path}")
        width = int((end - start) / HOUR)
        with np.load(path) as archive:
            labels = pd.MultiIndex.from_arrays([archive["lat"], archive["lon"]])
            indices = labels.get_indexer(ordered)
            if np.any(indices < 0):
                raise ValueError(f"Missing grid in {path}")
            values = archive["values"]
            if values.shape != (len(labels), width):
                raise ValueError(f"Unexpected weather dimensions in {path}")
            if "start" in archive and pd.Timestamp(archive["start"].item()) != start:
                raise ValueError(f"Unexpected weather timestamp in {path}")
            buf[:, offset:offset + width] = values[indices]
        offset += width
    if offset != size:
        raise ValueError("Incomplete 2006–2025 hourly inputs")
    buf.flush()


@lru_cache(maxsize=4)
def local_slots(zone):
    # A civil-hour slot starting at e.g. 07:00 in Kathmandu covers the final
    # 45 minutes of one UTC bin and the first 15 of the next one.
    local = (DATES.to_numpy()[:, None] + np.arange(7, 22)[None, :].astype("timedelta64[h]")).ravel()
    starts = pd.DatetimeIndex(local).tz_localize(zone, ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    if starts.isna().any():
        raise ValueError(f"Ambiguous or missing daytime clock-hour in {zone}; inspect timezone history")
    mins = ((starts.tz_localize(None) - START) / pd.Timedelta(minutes=1)).to_numpy(dtype=np.int64)
    indices = (mins // 60).reshape(-1, 15)
    frac = ((mins % 60) / 60).reshape(-1, 15)
    if np.any(np.diff(mins.reshape(-1, 15), axis=1) != 60):
        raise ValueError(f"Offset changed inside the daytime window in {zone}")
    middle = starts + pd.Timedelta(minutes=30)
    hour = middle.hour.to_numpy() + middle.minute.to_numpy() / 60
    gamma = (2*np.pi / np.where(middle.is_leap_year, 366, 365)
             * (middle.day_of_year.to_numpy() - 1 + (hour-12)/24))
    eq = 229.18*(0.000075 + 0.001868*np.cos(gamma) - 0.032077*np.sin(gamma)
                 - 0.014615*np.cos(2*gamma) - 0.040849*np.sin(2*gamma))
    dec = (0.006918 - 0.399912*np.cos(gamma) + 0.070257*np.sin(gamma) - 0.006758*np.cos(2*gamma)
           + 0.000907*np.sin(2*gamma) - 0.002697*np.cos(3*gamma) + 0.00148*np.sin(3*gamma))
    hour_angle = np.deg2rad((hour*60 + eq)/4 - 180)
    return indices, (frac if np.any(frac) else None), np.sin(dec), np.cos(dec), hour_angle


def spells(days):
    starts = days[:-2] & days[1:-1] & days[2:]
    included = np.zeros_like(days)
    for offset in range(3):
        included[offset:offset + len(starts)] |= starts
    return included


BITS = np.left_shift(np.int32(1), np.arange(15, dtype=np.int32))


def window_counts(utci, rain, valid, sun, wet_duration, cold9_duration, cold13_duration):
    """Pack each day's 15 hourly flags; intersect adjacent bits to find windows."""
    complete = valid.all(axis=1)
    comfortable = (utci >= 13) & (utci <= 26)
    thermal = comfortable @ BITS
    dry = (comfortable & (rain < 0.1-EPS)) @ BITS
    mild = (comfortable & (rain < 0.5-EPS)) @ BITS
    daylight = sun @ BITS
    out = dict(days=np.ones(len(utci), dtype=np.int32), complete=complete,
               cold_rain_hours=cold9_duration, cold13_rain_hours=cold13_duration)
    all_thermal, all_dry, all_mild, all_sun = thermal.copy(), dry.copy(), mild.copy(), daylight.copy()
    for n in (2, 3, 4):
        all_thermal &= thermal >> (n-1)
        all_dry &= dry >> (n-1)
        all_mild &= mild >> (n-1)
        all_sun &= daylight >> (n-1)
        # In two hours at least one dry; in three at least two dry. In four,
        # the only admissible pairs of wet slots are (1,3), (1,4), (2,4).
        if n == 2:
            spaced = dry | (dry >> 1)
        elif n == 3:
            spaced = (dry & (dry >> 1)) | (dry & (dry >> 2)) | ((dry >> 1) & (dry >> 2))
        else:
            spaced = ((dry >> 1) & (dry >> 3)) | ((dry >> 1) & (dry >> 2)) | (dry & (dry >> 2))
        shower = all_mild & spaced
        groups = {"thermal": all_thermal, "sun_thermal": all_sun & all_thermal,
                  "dry": all_dry, "shower": shower, "light": all_mild,
                  "sun_dry": all_sun & all_dry, "sun": all_sun & shower, "sun_light": all_sun & all_mild}
        for mode, hits in groups.items():
            out[f"{mode}{n}"] = complete & (hits != 0)
    blocked = out["thermal2"] & ~out["shower2"]
    out["rain_blocked_days"] = blocked
    out["rain_spell_days"] = spells(blocked)
    out["wet_no_window_spell_days"] = spells(complete & ~out["shower2"] & (wet_duration >= 6))
    return out


def local_weather(utci, rain, valid, zone):
    """Shared civil-hour overlap rule for reference and custom outing windows."""
    ix, frac, *_ = local_slots(zone)
    def exposure(raw):
        first = raw[ix]
        if frac is None:
            return first
        # A zero overlap must not propagate NaN from an unrelated second bin.
        return np.where(frac == 0, first, (1-frac)*first + frac*raw[ix+1])
    v = valid[ix] if frac is None else valid[ix] & ((frac == 0) | valid[ix+1])
    return exposure(utci), exposure(rain), v, exposure


def local_counts(utci, rain, valid, point, zone):
    ix, _, sin_dec, cos_dec, hour_angle = local_slots(zone)
    latitude, longitude = np.deg2rad(point)
    sun = (np.sin(latitude) * sin_dec + np.cos(latitude) * cos_dec * np.cos(hour_angle + longitude)) > 0
    u, r, v, exposure = local_weather(utci, rain, valid, zone)
    wet = rain >= 0.1 - EPS
    return window_counts(u, r, v, sun.reshape(ix.shape),
                         exposure(wet).sum(axis=1), exposure(valid & wet & (utci < 9)).sum(axis=1),
                         exposure(valid & wet & (utci < 13)).sum(axis=1))


def process_chunk(job):
    import weather_io
    from model import thermal_interval
    from rebuild_monthly import VARS

    source, folder, points, wx_indices, uses = job
    weather_io.ROOT = source
    met = [np.load(folder / (v + ".npy"), mmap_mode="r") for v in VARS]
    radiant = weather_io.radiant_temperature(points, START, STOP-HOUR)
    pieces = []
    for i, point in enumerate(points):
        j = wx_indices[i]
        _, _, u, valid = thermal_interval(*(field[j] for field in met[:4]), radiant[i])
        rain = np.maximum(0, met[4][j, 1:] - met[5][j, 1:])
        for zone, group in uses[i].groupby("timezone"):
            counts = local_counts(u, rain, valid & np.isfinite(rain), point, zone)
            df = pd.DataFrame({name: np.add.reduceat(values, MONTHS) for name, values in counts.items()})
            df["month"] = DATES[MONTHS]
            df["grid_lat"], df["grid_lon"] = point
            for city_id in group.city_id:
                pieces.append(df.assign(city_id=city_id))
    return pd.concat(pieces, ignore_index=True)


def calculate(cities, weights, source, folder, workers):
    import weather_io
    from rebuild_monthly import GRID, VARS

    weather_io.ROOT = source
    usage = weights.merge(cities[["city_id", "timezone"]], on="city_id", validate="many_to_one")
    points = usage[GRID].drop_duplicates().sort_values(GRID).to_numpy()
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=min(4, workers)) as pool:
        list(pool.map(unpack, [(variable, points, folder) for variable in VARS]))
    return aggregate_cache(usage, points, source, folder, workers)


def aggregate_cache(usage, points, source, folder, workers):
    from rebuild_monthly import GRID

    groups = usage.groupby(GRID)
    uses = [groups.get_group(tuple(pt))[["timezone", "city_id"]] for pt in points]
    jobs = [(source, folder, points[i:i+12], range(i, i+len(points[i:i+12])), uses[i:i+12])
            for i in range(0, len(points), 12)]
    parts = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for j, piece in enumerate(pool.map(process_chunk, jobs), 1):
            parts.append(piece)
            if j % 10 == 0 or j == len(jobs):
                print(f"{source}: {j}/{len(jobs)} batches", flush=True)
    return pd.concat(parts, ignore_index=True)


def save(all_rows, weights, out):
    from rebuild_monthly import GRID, PROJECT

    detailed = pd.concat(all_rows, ignore_index=True).sort_values(["city_id", *GRID, "month"])
    key = ["city_id", *GRID]
    if detailed.duplicated(key+["month"]).any() or not (detailed.groupby(key).days.sum() == len(DATES)).all():
        raise ValueError("Duplicate months or incomplete grid-day count")
    if len(detailed) != len(weights)*240:
        raise ValueError("Missing city, grid or month")
    if not detailed.complete.between(0, detailed.days).all():
        raise ValueError("Invalid number of complete observation days")
    check = detailed.merge(weights, on=key, validate="many_to_one")
    observed = (check.cold_rain_hours*check.weight).groupby([check.city_id, check.month]).sum().sort_index()
    expected = pd.read_parquet(PROJECT / "data/monthly.parquet").set_index(["city_id","month"]).cold_rain_hours.sort_index()
    if not observed.index.equals(expected.index):
        raise ValueError("Unexpected cities or dates in monthly quality check")
    np.testing.assert_allclose(observed, expected, rtol=0, atol=1e-6)
    for n in (2, 3, 4):
        for subset, superset in (("dry","shower"),("shower","light"),("light","thermal"),
                                 ("sun_dry","dry"),("sun","shower"),("sun_light","light"),
                                 ("sun_dry","sun"),("sun","sun_light"),("sun_light","sun_thermal"),
                                 ("sun_thermal","thermal")):
            assert (detailed[f"{subset}{n}"] <= detailed[f"{superset}{n}"]).all()
    for mode in ("thermal", "dry", "shower", "light", "sun_thermal", "sun_dry", "sun", "sun_light"):
        assert detailed[f"{mode}2"].between(detailed[f"{mode}3"], detailed.complete).all()
        assert detailed[f"{mode}4"].between(0, detailed[f"{mode}3"]).all()
    counts = [c for c in detailed if c not in key+["month"]]
    compact = (detailed.assign(calendar_month=detailed.month.dt.month)
               .groupby(key+["calendar_month"], as_index=False)[counts].sum())
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in (("weather_by_year_month", detailed), ("weather", compact)):
        path = out / (name + ".parquet")
        tmp = path.with_suffix(".parquet.tmp")
        frame.to_parquet(tmp, index=False, compression="zstd")
        tmp.replace(path)
    print(f"Checked {len(observed)} city-months against published cold-rain hours.", flush=True)


def main():
    from rebuild_monthly import PROJECT

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split-archive-root", type=Path,
                     help="Use separate original and revised mainland hourly caches from this root")
    cli.add_argument("--out-dir", type=Path, required=True)
    cli.add_argument("--temp-dir", type=Path, help="Parent directory for temporary unpacked hour grids")
    cli.add_argument("--workers", type=int, default=6)
    args = cli.parse_args()
    if args.workers < 1:
        cli.error("--workers must be positive")
    cities = pd.read_csv(PROJECT / "data/cities.csv")
    weights = pd.read_csv(PROJECT / "data/grid_weights.csv", float_precision="round_trip")
    split = cities.eligibility_basis.eq("administrative_urban_residents")
    groups = cities.groupby(split) if args.split_archive_root else [(False, cities)]
    parts = []
    for inland, group in groups:
        source = args.split_archive_root if args.split_archive_root else (PROJECT / "cache")
        if inland:
            source = source / "china_revision"
        with TemporaryDirectory(dir=args.temp_dir) as temp:
            parts.append(calculate(group, weights, source, Path(temp), args.workers))
    save(parts, weights, args.out_dir)


if __name__ == "__main__":
    main()
