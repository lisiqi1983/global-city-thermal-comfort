"""Small shortcuts for the most common Custom page selections."""
import csv
import gzip
import json
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pipeline.build_utci_hist import load_binary, score_from_hist


def annual_13():
    """Use published Li scores verbatim. The gentler custom curve still uses bins."""
    standard = score_from_hist(load_binary(), 13, 26, slope="standard").set_index("city_id").sort_index()
    fractions = ["cold_fraction", "neutral_fraction", "heat_fraction"]
    fields = ["comfort_score", "cold_penalty", "heat_penalty", *fractions]
    with (ROOT / "data/li13/v1/ranking.csv").open(encoding="utf-8", newline="") as stream:
        # Parse the decimal strings as float64 without pandas' default CSV rounding.
        published = {int(row["city_id"]): [float(row[key]) for key in fields] for row in csv.DictReader(stream)}
    if set(standard.index) != published.keys():
        raise ValueError("Custom and published 13°C city sets differ")
    return {"standard": standard[["cold_loss", "heat_loss", *fractions]].T.to_dict("list"),
            "steep": published}


def build_full_period():
    """Combine four complete five-year counts without averaging percentages."""
    folder = ROOT / "site/custom-data/outdoor-v1"
    total = None
    for start in (2006, 2011, 2016, 2021):
        raw = gzip.decompress((folder / f"opportunities-{start}-{start+4}.zbin").read_bytes())
        magic, version, year, cells, fields = struct.unpack_from("<4sHHII", raw)
        if (magic, version, year, fields) != (b"OUT1", 1, start, 4):
            raise ValueError("Unexpected opportunity archive")
        block = np.frombuffer(raw, dtype="<u2", offset=16).reshape(cells, 12, 4)
        if total is None:
            total = np.zeros(block.shape, dtype=np.uint32)
        if total.shape != block.shape:
            raise ValueError("Inconsistent opportunity grid")
        total += block
    if total.max() > 65535 or not (total[:, :, 0].sum(axis=1) == 7305).all():
        raise ValueError("Out of range full-period counts")
    header = struct.pack("<4sHHII", b"OUT1", 1, 2006, len(total), 4)
    raw = header + total.astype("<u2").tobytes()
    target = folder / "opportunities-2006-2025.zbin"
    if not target.exists() or gzip.decompress(target.read_bytes()) != raw:
        target.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))


OUTDOOR = ROOT / "site/custom-data/outdoor-v1"
HEADER = struct.Struct("<4sHHII")


def _write_year(name, magic, low, high, rows):
    """Keep identical content even if the local gzip implementation changes."""
    path = OUTDOOR / "annual" / (name + ".zbin")
    raw = HEADER.pack(magic, low, high, rows.shape[1], rows.shape[0]) + rows.tobytes()
    if path.exists() and gzip.decompress(path.read_bytes()) == raw:
        return
    with path.open("wb") as destination:
        with gzip.GzipFile(filename="", fileobj=destination, mode="wb", compresslevel=6, mtime=0) as stream:
            stream.write(raw)


def _windows(name, low, high, cells):
    raw = gzip.decompress((OUTDOOR / "windows" / (name + ".zbin")).read_bytes())
    if HEADER.unpack_from(raw) != (b"WIN1", low, high, cells, 48):
        raise ValueError(f"Unexpected window header in {name}")
    return np.frombuffer(raw, dtype="u1", offset=HEADER.size)


def build_outing_year():
    """Sum all 48 five-year calendar-month bins, keeping each grid and duration."""
    metadata = json.loads((OUTDOOR / "cells.json").read_text(encoding="utf-8"))
    columns = ["city_id", "weight", "w_f", "w_f2_lo", "w_air", "w_air_f2_lo", "missing_pm", "missing_f"]
    if metadata["version"] != 1 or metadata["columns"] != columns:
        raise ValueError("Unexpected outdoor weights")
    weights = np.asarray(metadata["cells"], dtype="<f8")
    cells = len(weights)
    if weights.shape != (cells, len(columns)) or not np.isfinite(weights).all():
        raise ValueError("Invalid outdoor weights")
    calendar = _windows("calendar", 0, 0, cells).reshape(cells + 1, 48)
    days = int(calendar[0].sum())
    if days != 7305 or np.any(calendar[1:] > calendar[0]):
        raise ValueError("Invalid whole-period day counts")
    complete = calendar[1:].sum(axis=1)
    raw = gzip.decompress((OUTDOOR / "opportunities-2006-2025.zbin").read_bytes())
    if HEADER.unpack_from(raw) != (b"OUT1", 1, 2006, cells, 4):
        raise ValueError("Unexpected reference archive")
    reference = np.frombuffer(raw, dtype="<u2", offset=HEADER.size).reshape(cells, 12, 4).sum(axis=1)
    if np.any(reference[:, 0] != days) or not np.array_equal(reference[:, 1], complete):
        raise ValueError("Reference and custom outing denominators disagree")

    (OUTDOOR / "annual").mkdir(exist_ok=True)
    _write_year("grid", b"GRD1", 1, days, np.vstack((weights.T, complete)).astype("<f8"))
    for low in range(6, 23):
        for high in range(max(18, low + 3), 31):
            data = _windows(f"{low}-{high}", low, high, cells)
            tile = data.reshape(1 if low == 22 else 2, 1 if high == 30 else 2, 2, 3, cells, 48).copy()
            # Undo uint8 differences before summing over months. Partial counts
            # fit in one byte, but the 20-year totals require unsigned 16 bits.
            for axis in range(4):
                view = np.moveaxis(tile, axis, 0)
                for k in range(1, len(view)):
                    view[k] += view[k-1]
            totals = tile.sum(axis=-1, dtype="<u2")
            if (np.any(totals[..., 0, 0, :] > complete) or
                    np.any(totals[:, :, 1] > totals[:, :, 0]) or
                    np.any(totals[:, :, :, 1:] > totals[:, :, :, :-1])):
                raise ValueError(f"Invalid annual outing counts in {low}-{high}")
            if (low, high) == (13, 26) and not np.array_equal(totals[0, 0].sum(axis=1).T, reference[:, 2:]):
                raise ValueError("Annual reference and custom outing counts disagree")
            for i, j in np.ndindex(totals.shape[:2]):
                lo2, hi2 = 2*low + i, 2*high + j
                if hi2 - lo2 >= 6:
                    _write_year(f"{lo2}-{hi2}", b"ANN1", lo2, hi2, totals[i, j].reshape(6, cells))
