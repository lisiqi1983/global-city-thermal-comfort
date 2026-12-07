"""Read time chunks for 2022–2025 and the boundary hours not in annual OM files."""

from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
import argparse
import os
import numpy as np
import pandas as pd
from omfiles import OmFileReader
from fetch_open_era5 import BASE, ROOT, OmRanges, read_range

FIRST = pd.Timestamp("2022-01-01")
STOP = pd.Timestamp("2026-01-02")
EPOCH = pd.Timestamp("1970-01-01")
HOUR = pd.Timedelta(hours=1)


class Subset:
    def __init__(self, backend):
        self.backend = backend
        self.planning = True
        self.pending = None
        self.starts = []
        self.parts = []

    def size(self, path):
        return self.backend.length

    def cat_file(self, path, start, end):
        if start >= self.backend.tail_start:
            return self.backend.tail[
                start - self.backend.tail_start : end - self.backend.tail_start
            ]
        if self.planning:
            self.pending = (start, end)
            raise ValueError("planned payload range")
        i = bisect_right(self.starts, start) - 1
        if i < 0 or end > self.starts[i] + len(self.parts[i]):
            raise IOError(f"Unscheduled bytes {start}:{end}")
        return self.parts[i][start - self.starts[i] : end - self.starts[i]]


def extract(var, label, points, threads, merge_gap):
    dest = ROOT / "data" / "hourly" / var / "chunks"
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / f"{label}.npz"
    if path.exists():
        return
    annual = label == "first_edge"
    k = 0 if annual else int(label)
    url = BASE + "/" + var + "/" + ("year_2005.om" if annual else f"chunk_{k}.om")
    raw = OmRanges(url)
    source = Subset(raw)
    reader = OmFileReader.from_fsspec(source, url)
    ny, nx, nt = reader.shape
    cy, cx, ct = reader.chunks
    assert (ny, nx, cy) == (721, 1440, 1)
    if not annual:
        assert nt == 504 and ct == 504
    origin = pd.Timestamp("2005-01-01") if annual else EPOCH + k * 504 * HOUR
    lo = nt - 24 if annual else max(0, int((FIRST - origin) / HOUR))
    hi = nt if annual else min(nt, int((STOP - origin) / HOUR))
    yy = ((points.grid_lat.to_numpy() + 90) * 4).astype(int)
    xx = ((points.grid_lon.to_numpy() + 180) * 4).astype(int)
    groups = pd.DataFrame({"y": yy, "xb": xx // cx}).groupby(["y", "xb"]).indices
    intervals = []
    for y, xb in groups:
        source.pending = None
        try:
            reader[int(y), int(xb * cx), lo]
        except RuntimeError:
            if source.pending is None:
                raise
            intervals.append(source.pending)
    merged = []
    for a, b in sorted(intervals):
        if (
            merged
            and a - merged[-1][1] < merge_gap
            and b - merged[-1][0] < max(524288, 8 * merge_gap)
        ):
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    with ThreadPoolExecutor(threads) as ex:
        source.parts = list(ex.map(lambda ab: read_range(url, *ab), merged))
    source.starts = [a for a, b in merged]
    source.planning = False
    vals = np.empty((len(points), hi - lo), np.float32)
    for (y, xb), idx in groups.items():
        vals[idx] = reader[int(y), int(xb * cx) : int((xb + 1) * cx), lo:hi][
            xx[idx] % cx
        ]
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    with temp.open("wb") as f:
        np.savez_compressed(
            f,
            values=vals,
            start=np.datetime64(origin + lo * HOUR, "h"),
            lat=points.grid_lat.to_numpy(),
            lon=points.grid_lon.to_numpy(),
        )
    temp.replace(path)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("variables", nargs="+")
    p.add_argument("--threads", type=int, default=20)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--start-chunk", type=int)
    p.add_argument("--end-chunk", type=int)
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--merge-gap", type=int, default=20000)
    args = p.parse_args()
    points = (
        pd.read_csv(ROOT.parent / "data" / "grid_weights.csv")[["grid_lat", "grid_lon"]]
        .drop_duplicates()
        .sort_values(["grid_lat", "grid_lon"])
        .reset_index(drop=True)
    )
    labels = ["first_edge"] + list(
        range(
            int((FIRST - EPOCH) / HOUR) // 504,
            (int((STOP - EPOCH) / HOUR) - 1) // 504 + 1,
        )
    )
    if args.start_chunk is not None:
        labels = [k for k in labels if isinstance(k, int) and k >= args.start_chunk]
    if args.end_chunk is not None:
        labels = [k for k in labels if k == "first_edge" or k <= args.end_chunk]
    if args.reverse:
        labels.reverse()
    jobs = [(v, k) for k in labels for v in args.variables]
    with ThreadPoolExecutor(args.jobs) as ex:
        for i, _ in enumerate(
            ex.map(
                lambda job: extract(*job, points, args.threads, args.merge_gap), jobs
            ),
            1,
        ):
            if i % 12 == 0:
                print("OM subsets", i, "/", len(jobs), flush=True)
