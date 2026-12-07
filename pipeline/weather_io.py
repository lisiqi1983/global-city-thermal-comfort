"""Read the public archive subsets and interpolate absorbed flux onto the ERA5 grid."""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from fetch_radiation import EPOCH as SOLAR_EPOCH, interpolation

ROOT = Path(__file__).resolve().parents[1] / "cache"
HOUR = pd.Timedelta(hours=1)
UTC0 = pd.Timestamp("1970-01-01")


def source_partitions(var, start, stop):
    folder = ROOT / "data" / "hourly" / var
    for year in range(start.year, (stop - HOUR).year + 1):
        begin = pd.Timestamp(year, 1, 1)
        end = pd.Timestamp(year + 1, 1, 1)
        if year == 2005:
            yield folder / "chunks" / "first_edge.npz", pd.Timestamp("2005-12-31"), end
        elif year <= 2021:
            yield folder / f"{year}.npz", begin, end
    if stop > pd.Timestamp("2022-01-01"):
        begin = max(start, pd.Timestamp("2022-01-01"))
        for k in range(
            int((begin - UTC0) / HOUR) // 504,
            int((stop - HOUR - UTC0) / HOUR) // 504 + 1,
        ):
            b = max(UTC0 + k * 504 * HOUR, pd.Timestamp("2022-01-01"))
            e = min(UTC0 + (k + 1) * 504 * HOUR, pd.Timestamp("2026-01-02"))
            if b < e:
                yield folder / "chunks" / f"{k}.npz", b, e


def read_met(var, start, stop, points):
    n = int((stop - start) / HOUR)
    result = np.empty((len(points), n), np.float32)
    covered = np.zeros(n, bool)
    for path, b, e in source_partitions(var, start, stop):
        i = max(b, start)
        j = min(e, stop)
        if i >= j:
            continue
        dst = slice(int((i - start) / HOUR), int((j - start) / HOUR))
        src = slice(int((i - b) / HOUR), int((j - b) / HOUR))
        with np.load(path) as z:
            assert np.array_equal(z["lat"], points[:, 0]) and np.array_equal(
                z["lon"], points[:, 1]
            )
            if "start" in z:
                assert pd.Timestamp(z["start"].item()) == b
            a = z["values"]
            assert a.shape == (len(points), int((e - b) / HOUR))
            result[:, dst] = a[:, src]
        assert not covered[dst].any()
        covered[dst] = True
    assert covered.all(), (var, start, stop, np.where(~covered)[0][:4])
    return result


def solar_paths(points, start, stop):
    links = defaultdict(list)
    for gid, (la, lo) in enumerate(points):
        for y, x, w in interpolation(la, lo):
            links[(y // 4, x // 4)].append((gid, y, x, w))
    z0 = int((start - SOLAR_EPOCH) / HOUR)
    z1 = int((stop - SOLAR_EPOCH) / HOUR)
    for t in range(z0 // 96000, (z1 - 1) // 96000 + 1):
        for (yb, xb), items in links.items():
            yield ROOT / "data" / "ceres" / f"{t}_{yb}_{xb}.npz", items, t, z0, z1


def radiant_temperature(points, start, stop):
    flux = np.zeros((len(points), int((stop - start) / HOUR)), np.float32)
    totals = np.zeros(len(points))
    for path, items, t, z0, z1 in solar_paths(points, start, stop):
        with np.load(path) as z:
            pos = int(z["start_hour"])
            left = max(t * 96000, z0)
            right = min((t + 1) * 96000, z1)
            dst = slice(left - z0, right - z0)
            a = z["flux"][:, left - pos : right - pos]
            vals = np.where(a == -32768, np.nan, a.astype(np.float32) / 10)
            row = {
                (int(y), int(x)): i for i, (y, x) in enumerate(zip(z["iy"], z["ix"]))
            }
            for gid, y, x, w in items:
                flux[gid, dst] += w * vals[row[(y, x)]]
                if t == z0 // 96000:
                    totals[gid] += w
    assert np.allclose(totals, 1)
    return (flux / np.float32(5.67e-8)) ** np.float32(0.25)
