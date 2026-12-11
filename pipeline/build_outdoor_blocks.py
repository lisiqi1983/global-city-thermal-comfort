"""Pack exact five-year outdoor-window counts for the optional Custom comparison."""
import argparse
import gzip
import json
import struct
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
KEY = ["city_id", "grid_lat", "grid_lon"]
ENV = ["weight", "w_f", "w_f2_lo", "w_air", "w_air_f2_lo", "missing_pm", "missing_f"]


def build(history, environment, output):
    output.mkdir(parents=True, exist_ok=True)
    env = pd.read_parquet(environment).sort_values(KEY).set_index(KEY)
    assert env.index.is_unique and np.isfinite(env[ENV]).all().all()
    meta = {"version": 1, "columns": ["city_id", *ENV],
            "cells": env.reset_index()[["city_id", *ENV]].to_numpy().tolist()}
    (output / "cells.json").write_text(json.dumps(meta, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    columns = ["days", "complete", "thermal", "shower"]
    df = pd.read_parquet(history)
    df["month"] = pd.to_datetime(df.month)
    df["calendar_month"] = df.month.dt.month
    for scenario in ("thermal", "shower"):
        df[scenario] = df[[f"{scenario}{n}" for n in (2, 3, 4)]].sum(axis=1)
    expected = pd.MultiIndex.from_tuples([(*key, m) for key in env.index for m in range(1, 13)],
                                          names=KEY + ["calendar_month"])
    assert not df.duplicated(KEY + ["month"]).any()
    for start in range(2006, 2026, 5):
        block = df[df.month.dt.year.between(start, start+4)]
        groups = block.groupby(KEY + ["calendar_month"])
        assert (groups.size() == 5).all()
        sums = groups[columns].sum().reindex(expected)
        assert sums.notna().all().all() and (sums >= 0).all().all() and (sums <= 465).all().all()
        counts = sums.to_numpy(dtype="<u2")
        header = struct.pack("<4sHHII", b"OUT1", 1, start, len(env), len(columns))
        path = output / f"opportunities-{start}-{start+4}.zbin"
        with path.open("wb") as target, gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) as archive:
            archive.write(header)
            archive.write(counts.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="240-month weather_by_year_month.parquet from outdoor_windows.py")
    parser.add_argument("--environment", type=Path, default=ROOT / "data/outdoor/environment_weights.parquet")
    parser.add_argument("--output", type=Path, default=ROOT / "site/custom-data/outdoor-v1")
    args = parser.parse_args()
    build(args.history, args.environment, args.output)
