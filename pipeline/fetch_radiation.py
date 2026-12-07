"""Build population-area radiation inputs from the public hourly NASA POWER CERES archive."""

import concurrent.futures as cf
from pathlib import Path
import time
import numpy as np
import pandas as pd
from numcodecs import get_codec
from fetch_open_era5 import session

ROOT = Path(__file__).resolve().parents[1] / "cache"
BASE = "https://nasa-power.s3.us-west-2.amazonaws.com/syn1deg/temporal/power_syn1deg_hourly_temporal_utc.zarr"
NAMES = [
    "ALLSKY_SFC_SW_DIFF",
    "ALLSKY_SFC_SW_UP",
    "ALLSKY_SFC_SW_DNI",
    "ALLSKY_SFC_LW_DWN",
    "ALLSKY_SFC_LW_UP",
    "SZA",
]
FIRST = pd.Timestamp("2005-12-31")
STOP = pd.Timestamp("2026-01-02")
EPOCH = pd.Timestamp("2000-12-31")
START_H = int((FIRST - EPOCH) / pd.Timedelta(hours=1))
STOP_H = int((STOP - EPOCH) / pd.Timedelta(hours=1))


def interpolation(lat, lon):
    y, x = lat + 89.5, lon + 179.5
    iy, ix = int(np.floor(y)), int(np.floor(x))
    for dy, wy in [(0, 1 - (y - iy)), (1, y - iy)]:
        for dx, wx in [(0, 1 - (x - ix)), (1, x - ix)]:
            if wy * wx > 0:
                yield iy + dy, (ix + dx) % 360, wy * wx


def main(points_file=None):
    dest = ROOT / "data" / "ceres"
    dest.mkdir(parents=True, exist_ok=True)
    response = session().get(BASE + "/.zmetadata", timeout=30)
    response.raise_for_status()
    (dest / "zmetadata.json").write_bytes(response.content)
    meta = response.json()["metadata"]
    assert meta["time/.zattrs"]["units"] == "hours since 2000-12-31 00:00:00"
    points = (
        pd.read_csv(
            points_file
            if points_file is not None
            else ROOT.parent / "data" / "grid_weights.csv"
        )[["grid_lat", "grid_lon"]]
        .drop_duplicates()
        .to_numpy()
    )
    nodes = sorted({(iy, ix) for y, x in points for iy, ix, w in interpolation(y, x)})
    blocks = {}
    for iy, ix in nodes:
        blocks.setdefault((iy // 4, ix // 4), []).append((iy, ix))

    # Each chunk is decoded using the archive metadata, including its scale/offset filter.
    def process(job):
        t, (yb, xb), locs = job
        target = dest / f"{t}_{yb}_{xb}.npz"
        if target.exists():
            return
        s0, s1 = max(t * 96000, START_H), min((t + 1) * 96000, STOP_H)
        rr, cc = np.asarray(locs).T

        def get(var):
            spec = meta[var + "/.zarray"]
            assert spec["chunks"] == [96000, 4, 4] and meta[var + "/.zattrs"][
                "_ARRAY_DIMENSIONS"
            ] == ["time", "lat", "lon"]
            url = f"{BASE}/{var}/{t}.{yb}.{xb}"
            for attempt in range(5):
                try:
                    r = session().get(url, timeout=(10, 65))
                    r.raise_for_status()
                    raw = get_codec(spec["compressor"]).decode(r.content)
                    a = (
                        np.frombuffer(raw, dtype=spec["dtype"])
                        .reshape(spec["chunks"])[
                            s0 - t * 96000 : s1 - t * 96000, rr % 4, cc % 4
                        ]
                        .T.copy()
                    )
                    for filt in reversed(spec["filters"] or []):
                        a = get_codec(filt).decode(a.copy(order="C")).reshape(a.shape)
                    return np.where((a >= 0) & np.isfinite(a), a, np.nan)
                except Exception:
                    if attempt == 4:
                        raise
                    time.sleep(1 + attempt)

        diffuse, reflected, direct, down, up, zenith = (get(v) for v in NAMES)
        elev = 90 - np.minimum(zenith, 90)
        fp = 0.308 * np.cos(np.deg2rad(elev * (0.998 - elev**2 / 50000)))
        # Body-absorbed flux, Di Napoli et al. 2020, also used by ECMWF thermofeel MRT.
        flux = 0.5 * (down + up) + (0.7 / 0.97) * (
            0.5 * (diffuse + reflected) + fp * direct
        )
        # Store at 0.1 W/m2; int16 supports up to 3276 W/m2 and -32768 is missing.
        assert np.nanmax(flux) < 3200
        q = np.rint(np.nan_to_num(flux, nan=-3276.8) * 10).astype(np.int16)
        with target.with_suffix(".tmp").open("wb") as f:
            np.savez_compressed(f, flux=q, iy=rr, ix=cc, start_hour=s0)
        target.with_suffix(".tmp").replace(target)

    jobs = [
        (t, k, locs)
        for t in range(START_H // 96000, (STOP_H - 1) // 96000 + 1)
        for k, locs in blocks.items()
    ]
    print("CERES tiles, tasks:", len(blocks), len(jobs), flush=True)
    with cf.ThreadPoolExecutor(12) as pool:
        for i, _ in enumerate(pool.map(process, jobs), 1):
            if i % 100 == 0:
                print("CERES", i, "/", len(jobs), flush=True)


if __name__ == "__main__":
    main()
