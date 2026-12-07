"""Subset public Open-Meteo ERA5 annual OM archives at native 0.25-degree grid nodes."""

import argparse
import concurrent.futures as cf
from pathlib import Path
import threading
import time

import numpy as np
import pandas as pd
import requests
from omfiles import OmFileReader
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from filelock import FileLock

ROOT = Path(__file__).resolve().parents[1] / "cache"
local = threading.local()
BASE = "https://openmeteo.s3.us-west-2.amazonaws.com/data/copernicus_era5"


def session():
    if not hasattr(local, "session"):
        local.session = requests.Session()
        retry = Retry(
            total=5, backoff_factor=0.6, status_forcelist=(429, 500, 502, 503, 504)
        )
        local.session.mount("https://", HTTPAdapter(max_retries=retry))
    return local.session


def read_range(url, start, stop):
    for attempt in range(5):
        try:
            r = session().get(
                url, headers={"Range": f"bytes={start}-{stop - 1}"}, timeout=(12, 45)
            )
            r.raise_for_status()
            if r.status_code != 206 or len(r.content) != stop - start:
                raise IOError(f"Invalid byte range {start}:{stop} from {url}")
            return r.content
        except (requests.RequestException, IOError):
            if attempt == 4:
                raise
            time.sleep(1 + 2 * attempt)


class OmRanges:
    def __init__(self, url):
        self.url = url
        r = session().head(url, timeout=30)
        r.raise_for_status()
        self.length = int(r.headers["Content-Length"])
        self.tail_start = max(0, self.length - 4 * 1024**2)
        self.tail = read_range(url, self.tail_start, self.length)
        self.cache = threading.local()

    def size(self, path):
        return self.length

    def cat_file(self, path, start, end):
        if start >= self.tail_start:
            return self.tail[start - self.tail_start : end - self.tail_start]
        pos, buf = getattr(self.cache, "entry", (-1, b""))
        if pos <= start and end <= pos + len(buf):
            return buf[start - pos : end - pos]
        buf = read_range(path, start, min(self.length, max(end, start + 65536)))
        self.cache.entry = (start, buf)
        return buf[: end - start]


def extract_year(year, variable, points, workers, *, root=None):
    out = (root or ROOT) / "data" / "hourly" / variable
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{year}.npz"
    if target.exists():
        return
    url = f"{BASE}/{variable}/year_{year}.om"
    io = OmRanges(url)
    with OmFileReader.from_fsspec(io, url) as probe:
        ny, nx, nt = probe.shape
        cy, cx, ct = probe.chunks
    assert (ny, nx) == (721, 1440) and cy == 1 and nt in (8760, 8784)
    yy = ((points.grid_lat.to_numpy() + 90) * 4).astype(int)
    xx = ((points.grid_lon.to_numpy() + 180) * 4).astype(int)
    groups = (
        pd.DataFrame({"y": yy, "xblock": xx // cx}).groupby(["y", "xblock"]).indices
    )
    data = np.empty((len(points), nt), np.float32)
    tmpdir = out / f"{year}.parts"
    tmpdir.mkdir(exist_ok=True)

    def one(kv):
        (y, xb), idx = kv
        block = tmpdir / f"{y}_{xb}.npy"
        if block.exists():
            cached = np.load(block)
            if cached.shape == (len(idx), nt):
                data[idx] = cached
                return
        with OmFileReader.from_fsspec(io, url) as reader:
            vals = reader[int(y), int(xb * cx) : int((xb + 1) * cx), :][
                xx[idx] % cx
            ].copy()
        with block.with_suffix(".tmp").open("wb") as f:
            np.save(f, vals)
        block.with_suffix(".tmp").replace(block)
        data[idx] = vals

    start = time.monotonic()
    with cf.ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, groups.items()))
    with target.with_suffix(".tmp").open("wb") as f:
        np.savez_compressed(
            f,
            values=data,
            lat=points.grid_lat.to_numpy(),
            lon=points.grid_lon.to_numpy(),
        )
    target.with_suffix(".tmp").replace(target)
    for block in tmpdir.glob("*.npy"):
        block.unlink()
    tmpdir.rmdir()
    print(
        variable,
        year,
        nt,
        "hours",
        len(groups),
        "blocks",
        round(time.monotonic() - start),
        "s",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("variables", nargs="+")
    parser.add_argument("--start", type=int, default=2006)
    parser.add_argument("--end", type=int, default=2021)
    parser.add_argument("--workers", type=int, default=25)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    pts = (
        pd.read_csv(ROOT.parent / "data" / "grid_weights.csv")[["grid_lat", "grid_lon"]]
        .drop_duplicates()
        .sort_values(["grid_lat", "grid_lon"])
        .reset_index(drop=True)
    )
    years = (
        range(args.end, args.start - 1, -1)
        if args.reverse
        else range(args.start, args.end + 1)
    )
    for yr in years:
        for var in args.variables:
            lock_dir = ROOT / "data" / "locks"
            lock_dir.mkdir(parents=True, exist_ok=True)
            with FileLock(lock_dir / f"{var}_{yr}.lock"):
                extract_year(yr, var, pts, args.workers)
