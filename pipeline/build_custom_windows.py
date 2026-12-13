"""Exact custom outings for half-degree UTCI bands. See OUTDOOR_METHODS.md."""
import gzip
import struct
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from outdoor_windows import DATES, EPS, HOUR, START, STOP, local_weather
PROJECT = Path(__file__).resolve().parents[1]
GRID = ["grid_lat", "grid_lon"]
KEY = ["city_id", *GRID]
BLOCK = ((DATES.year.to_numpy() - 2006) // 5 * 12 + DATES.month.to_numpy() - 1)
LOW, HIGH, PERIODS = 33, 25, 48
SHAPE = (LOW, HIGH, PERIODS, 2, 3)


def counts(u, r, valid, periods=BLOCK):
    """Count each day once per duration, rain rule and inclusive band.

    For each possible lower limit, keep only the smallest upper limit that
    would admit any window. Suffix minima avoid testing every band against
    every possible start time. Prefix sums count all higher upper limits.
    """
    complete = valid.all(axis=1)
    u = np.where(complete[:, None], u, 0)
    lo = np.floor(2 * np.clip(u - 6, -1, 16)).astype(np.int16)
    hi = np.ceil(2 * np.clip(u - 18, 0, 13)).astype(np.int16)
    wet = (r >= 0.1 - EPS).astype(np.int8)
    heavy = r >= 0.5 - EPS
    out = np.empty(SHAPE, np.uint8)
    base = (periods[:, None] * LOW + np.arange(LOW)) * (HIGH + 1)
    n_days = len(u)
    for n in (2, 3, 4):
        def slide(a, length=n):
            return np.lib.stride_tricks.sliding_window_view(a, length, axis=1)
        lower = slide(lo).min(axis=2)
        upper = slide(hi).max(axis=2)
        use = (lower >= 0) & (upper < HIGH)
        spaced = ~slide((wet[:, 1:] & wet[:, :-1]).astype(bool), n-1).any(axis=2)
        shower = spaced & (slide(wet).sum(axis=2) <= n//2) & ~slide(heavy).any(axis=2)
        for mode, keep in enumerate((use, use & shower)):
            best = np.full((n_days, LOW), HIGH, np.int16)
            day, start = np.nonzero(keep)
            np.minimum.at(best, (day, lower[day, start]), upper[day, start])
            np.minimum.accumulate(best[:, ::-1], axis=1, out=best[:, ::-1])
            hist = np.bincount((base + best).ravel(), minlength=PERIODS * LOW * (HIGH + 1))
            hist = hist.reshape(PERIODS, LOW, HIGH+1)[:, :, :HIGH]
            out[:, :, :, mode, n-2] = np.cumsum(hist, axis=2, dtype=np.uint8).transpose(1, 2, 0)
    return out, np.bincount(periods[complete], minlength=PERIODS)


def calculate_chunk(job):
    import weather_io
    from model import thermal_interval
    from rebuild_monthly import VARS

    source, folder, points, usage, offset, cached, target, size = job
    weather_io.ROOT = source
    met = [np.load(folder / (v + ".npy"), mmap_mode="r") for v in VARS]
    if cached:
        stored = np.load(cached, mmap_mode="r")
    else:
        radiant = weather_io.radiant_temperature(points, START, STOP - HOUR)
    output = np.memmap(target, dtype="u1", mode="r+", shape=(size, *SHAPE))
    checks = []
    for i, point in enumerate(points):
        j = offset + i
        if cached:
            u = stored[i]
            valid = np.isfinite(u)
        else:
            _, _, u, valid = thermal_interval(*(field[j] for field in met[:4]), radiant[i])
        rain = np.maximum(0, met[4][j, 1:] - met[5][j, 1:])
        for zone, indices in usage[i].items():
            vals, complete = counts(*local_weather(u, rain, valid & np.isfinite(rain), zone)[:3])
            output[indices] = vals
            checks.append((indices, complete))
    return checks


def generate(target, workers, archives, inputs, hourly=None):
    from rebuild_monthly import VARS

    env = pd.read_parquet(PROJECT / "data/outdoor/environment_weights.parquet").sort_values(KEY)
    cities = pd.read_csv(PROJECT / "data/cities.csv")
    usage = env[KEY].reset_index(drop=True).merge(cities[["city_id","timezone","eligibility_basis"]],
                                                 on="city_id", validate="many_to_one", how="left")
    assert usage[KEY].equals(env[KEY].reset_index(drop=True)) and not usage.isna().any().any()
    size = len(usage)
    raw = np.memmap(target, dtype="u1", mode="w+", shape=(size, *SHAPE))
    complete = np.zeros((size, PERIODS), dtype=int)
    jobs = []
    groups = usage.groupby(usage.eligibility_basis.eq("administrative_urban_residents")) if archives else [(False, usage)]
    for mainland, group in groups:
        name = "mainland" if mainland else "world"
        source = (archives / "china_revision" if mainland else archives) if archives else PROJECT / "cache"
        folder = inputs / name if archives else inputs
        points = group[GRID].drop_duplicates().sort_values(GRID).to_numpy()
        if not folder.exists() or not all((folder / (v + ".npy")).is_file() for v in VARS):
            import weather_io
            from outdoor_windows import unpack
            if folder.exists() and any(folder.glob("*.npy")):
                raise ValueError("Partial input cache, use an empty folder")
            folder.mkdir(parents=True, exist_ok=True)
            weather_io.ROOT = source
            for variable in VARS:
                unpack((variable, points, folder))
        by_point = group.groupby(GRID)
        uses = [by_point.get_group(tuple(pt)).groupby("timezone").groups for pt in points]
        for j in range(0, len(points), 16):
            cache = hourly / f"{name}-{j:04d}.npy" if hourly else None
            jobs.append((source, folder, points[j:j+16], uses[j:j+16], j, cache, target, size))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for j, chunk in enumerate(pool.map(calculate_chunk, jobs), 1):
            for indices, values in chunk:
                complete[indices] = values
            if j % 10 == 0 or j == len(jobs):
                print(f"Calculated {j}/{len(jobs)} batches", flush=True)
    raw.flush()
    return raw, complete


def verify(raw, complete, reference):
    """Audit the new calculation against every published duration and denominator."""
    df = pd.read_parquet(reference)
    dates = pd.to_datetime(df.month)
    df["period"] = (dates.dt.year - 2006) // 5 * 12 + dates.dt.month - 1
    keys = KEY + ["period"]
    columns = ["complete", "thermal2", "thermal3", "thermal4", "shower2", "shower3", "shower4"]
    if df.duplicated(KEY + ["month"]).any() or not (df.groupby(keys).size() == 5).all():
        raise ValueError("Incomplete reference history")
    grouped = df.groupby(keys)[columns].sum()
    env = pd.read_parquet(PROJECT / "data/outdoor/environment_weights.parquet").sort_values(KEY)
    if not grouped.index.droplevel(-1).unique().equals(pd.MultiIndex.from_frame(env[KEY])):
        raise ValueError("Unexpected grid order")
    refs = grouped.to_numpy().reshape(len(raw), PERIODS, 7)
    np.testing.assert_array_equal(complete, refs[:, :, 0])
    np.testing.assert_array_equal(raw[:, 14, 16].reshape(len(raw), PERIODS, 6), refs[:, :, 1:])
    for row in raw:
        if (np.any(row[1:] > row[:-1]) or np.any(row[:, 1:] < row[:, :-1]) or
                np.any(row[..., 1, :] > row[..., 0, :]) or np.any(row[..., 1:] > row[..., :-1])):
            raise ValueError("Inconsistent band, rain or duration counts")
    if np.any(raw[:, 0, -1, :, 0, 0] > complete):
        raise ValueError("More opportunities than complete days")


def pack(raw, complete, out):
    """Small independent tiles. One unsigned byte holds a five-year calendar month (<=155)."""
    out.mkdir(parents=True, exist_ok=True)

    def write(name, lo, hi, values):
        header = struct.pack("<4sHHII", b"WIN1", lo, hi, len(raw), PERIODS)
        with (out / (name + ".zbin")).open("wb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, compresslevel=6, mtime=0) as gz:
                gz.write(header)
                gz.write(values.tobytes())

    days = np.bincount(BLOCK)
    if np.any(complete > days) or np.any(days > 155) or np.any(complete < 0):
        raise ValueError("Invalid day count")
    write("calendar", 0, 0, np.vstack([days, complete]).astype("u1"))
    for lo in range(6, 23):
        for hi in range(max(18, lo + 3), 31):
            i, j = 2 * (lo - 6), 2 * (hi - 18)
            # Tile axes: lower, upper, rain, duration, grid, calendar period.
            tile = raw[:, i:i+2, j:j+2].transpose(1, 2, 4, 5, 0, 3).copy()
            # Reversible unsigned byte differences, including rain and duration.
            for axis in range(4):
                a = np.moveaxis(tile, axis, 0)
                a[1:] -= a[:-1]
            write(f"{lo}-{hi}", lo, hi, tile)


def main():
    import argparse
    from tempfile import TemporaryDirectory

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="weather_by_year_month.parquet from outdoor_windows.py")
    parser.add_argument("--split-archive-root", type=Path, help="Original and china_revision archives")
    parser.add_argument("--inputs", type=Path, help="Reuse unpacked .npy inputs in sorted weather-grid order")
    parser.add_argument("--hourly", type=Path, help="Optional validity-masked UTCI arrays in 16-grid batches")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--temp-dir", type=Path)
    parser.add_argument("--output", type=Path, default=PROJECT / "site/custom-data/outdoor-v1/windows")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    with TemporaryDirectory(dir=args.temp_dir) as temp:
        path = Path(temp)
        raw, complete = generate(path / "counts.dat", args.workers, args.split_archive_root,
                                 args.inputs or path, args.hourly)
        try:
            verify(raw, complete, args.history)
            pack(raw, complete, args.output)
        finally:
            del raw


if __name__ == "__main__":
    main()
