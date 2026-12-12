"""Small shortcuts for the most common Custom page selections."""
import csv
import gzip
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
