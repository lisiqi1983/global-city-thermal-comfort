"""Build and verify the compact monthly 1 °C UTCI histogram binary for browser scoring."""

import argparse
import gzip
import math
import struct
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

PIPELINE = Path(__file__).resolve().parent
REPO = PIPELINE.parent

OUT_PATH = REPO / "site/custom-data/v1.5.1/utci-monthly-1c.zbin"
DATA_DIR = OUT_PATH.parent
YEAR_BLOCKS = [
    ("2006-2010", 2006, 2010, DATA_DIR / "utci-2006-2010.zbin"),
    ("2011-2015", 2011, 2015, DATA_DIR / "utci-2011-2015.zbin"),
    ("2016-2020", 2016, 2020, DATA_DIR / "utci-2016-2020.zbin"),
    ("2021-2025", 2021, 2025, DATA_DIR / "utci-2021-2025.zbin"),
]
MAGIC = b"UTCH"
VERSION = 1
RAW_MIN_C = -100
RAW_MAX_C = 90
RAW_N_BINS = RAW_MAX_C - RAW_MIN_C


def cold_penalty_scalar(utci, lower, slope="standard"):
    """Compute hourly cold penalty with fixed extreme anchors (-40 °C or -27 °C = 3)."""
    d = lower - utci
    if d <= 0:
        return 0.0
    if slope == "steep":
        span = lower + 27.0
        if span <= 0:
            raise ValueError(f"Lower limit {lower} must exceed -27 °C")
        s1 = span * 13.0 / 40.0
        s2 = s1
        s3 = span * 14.0 / 40.0
        if d <= s1:
            return d / s1
        if d <= s1 + s2:
            return 1.0 + (d - s1) / s2
        if d <= span:
            return 2.0 + (d - s1 - s2) / s3
        return 3.0 + (-27.0 - utci) / 13.0
    span = lower + 40.0
    if span <= 0:
        raise ValueError(f"Lower limit {lower} must exceed -40 °C")
    s1 = span * 22.0 / 49.0
    s2 = span * 14.0 / 49.0
    s3 = span * 13.0 / 49.0
    if d <= s1:
        return d / s1
    if d <= s1 + s2:
        return 1.0 + (d - s1) / s2
    if d <= span:
        return 2.0 + (d - s1 - s2) / s3
    return 3.0 + (-40.0 - utci) / 13.0


def heat_penalty_scalar(utci, upper):
    """Compute hourly heat penalty with fixed extreme anchor (+46 °C = 3)."""
    d = utci - upper
    if d <= 0:
        return 0.0
    span = 46.0 - upper
    if span <= 0:
        raise ValueError(f"Upper limit {upper} must stay below 46 °C")
    s1 = span * 0.3
    s2 = span * 0.3
    s3 = span * 0.4
    if d <= s1:
        return d / s1
    if d <= s1 + s2:
        return 1.0 + (d - s1) / s2
    if d <= span:
        return 2.0 + (d - s1 - s2) / s3
    return 3.0 + (utci - 46.0) / 8.0


def _accumulate_year(job):
    if str(PIPELINE) not in sys.path:
        sys.path.insert(0, str(PIPELINE))
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    import weather_io
    from model import local_window, thermal_interval
    from rebuild_monthly import GRID, HOUR, VARS

    year, inland, local_root_str = job
    local_root = Path(local_root_str) if local_root_str else None
    source = (local_root / "china_revision" if inland else local_root) if local_root else None
    weather_io.ROOT = source if source else (REPO / "cache")

    cities = pd.read_csv(REPO / "data/cities.csv")
    is_inland = cities.eligibility_basis.eq("administrative_urban_residents")
    cities = cities[is_inland == inland].reset_index(drop=True)
    weights = pd.read_csv(REPO / "data/grid_weights.csv", float_precision="round_trip")
    weights = weights[weights.city_id.isin(cities.city_id)]
    points = weights[GRID].drop_duplicates().sort_values(GRID).to_numpy()

    if source is not None:
        archive_points = (
            pd.read_csv(source / "results/grid_weights.csv")[GRID]
            .drop_duplicates()
            .sort_values(GRID)
            .to_numpy()
        )
    else:
        archive_points = (
            pd.read_csv(REPO / "data/grid_weights.csv")[GRID]
            .drop_duplicates()
            .sort_values(GRID)
            .to_numpy()
        )
    archive_index = {tuple(pt): idx for idx, pt in enumerate(archive_points)}
    indices = [archive_index[tuple(pt)] for pt in points]

    start = pd.Timestamp(year, 1, 1) - (24 * HOUR if year == 2006 else 0 * HOUR)
    stop = pd.Timestamp(year + 1, 1, 1) + (12 * HOUR if year == 2025 else 0 * HOUR)

    met = [weather_io.read_met(var, start, stop + HOUR, archive_points)[indices] for var in VARS[:4]]
    radiant = weather_io.radiant_temperature(points, start, stop)
    times = pd.date_range(start, stop, inclusive="left", freq="h")
    windows = {zone: local_window(times, zone) for zone in cities.timezone.unique()}

    city_index = {row.city_id: (idx, row.timezone) for idx, row in enumerate(cities.itertuples())}
    cells = defaultdict(list)
    for row in weights.itertuples():
        idx, zone = city_index[row.city_id]
        cells[(row.grid_lat, row.grid_lon)].append((idx, zone, float(row.weight)))

    hours_acc = np.zeros((len(cities), 4, 12, RAW_N_BINS), dtype=np.float64)
    utci_acc = np.zeros((len(cities), 4, 12, RAW_N_BINS), dtype=np.float64)

    for i, point in enumerate(points):
        _, _, utci, valid = thermal_interval(*(field[i] for field in met), radiant[i])
        for idx, zone, weight in cells[tuple(point)]:
            take, hours, months = windows[zone]
            ok = valid[take]
            if not ok.any():
                continue
            u = utci[take][ok]
            w_h = weight * hours[ok]
            m_ok = months[ok]
            blk = m_ok // 60
            cal_m = m_ok % 12
            b = np.floor(u).astype(np.int32) - RAW_MIN_C
            if b.min() < 0 or b.max() >= RAW_N_BINS:
                raise ValueError(f"UTCI out of raw bin bounds: {u.min()} .. {u.max()}")
            flat = (blk * 12 + cal_m) * RAW_N_BINS + b
            hours_acc[idx] += np.bincount(flat, weights=w_h, minlength=48 * RAW_N_BINS).reshape(4, 12, RAW_N_BINS)
            utci_acc[idx] += np.bincount(flat, weights=w_h * u, minlength=48 * RAW_N_BINS).reshape(4, 12, RAW_N_BINS)

    return cities.city_id.to_numpy(), hours_acc, utci_acc


def _trim_bins(hours_arr, utci_arr):
    nonzero_bins = np.where(hours_arr.sum(axis=(0, 1)) > 0)[0]
    first_idx = int(nonzero_bins[0])
    last_idx = int(nonzero_bins[-1])
    min_bin_c = RAW_MIN_C + first_idx
    n_bins = last_idx - first_idx + 1
    if n_bins > 255:
        raise ValueError(f"Active bin span {n_bins} exceeds 255")
    return min_bin_c, hours_arr[:, :, first_idx : last_idx + 1], utci_arr[:, :, first_idx : last_idx + 1]


def build_histograms(*, local_root=None, workers=6):
    cities = pd.read_csv(REPO / "data/cities.csv")
    ids = pd.Index(cities.city_id)
    hours_blocks = np.zeros((len(ids), 4, 12, RAW_N_BINS), dtype=np.float64)
    utci_blocks = np.zeros((len(ids), 4, 12, RAW_N_BINS), dtype=np.float64)
    local_root_str = str(local_root) if local_root is not None else ""
    jobs = [(year, inland, local_root_str) for year in range(2006, 2026) for inland in (False, True)]

    with ProcessPoolExecutor(max_workers=workers) as pool:
        for idx_job, (city_ids, h_acc, u_acc) in enumerate(pool.map(_accumulate_year, jobs), 1):
            pos = ids.get_indexer(city_ids)
            assert (pos >= 0).all()
            hours_blocks[pos] += h_acc
            utci_blocks[pos] += u_acc
            year, inland, _ = jobs[idx_job - 1]
            print(f"[{idx_job}/{len(jobs)}] UTC {year} ({'mainland' if inland else 'overseas'})", flush=True)

    hours_total = hours_blocks.sum(axis=1)
    utci_total = utci_blocks.sum(axis=1)
    assert np.allclose(hours_total, hours_blocks.sum(axis=1), atol=1e-10)
    assert np.allclose(utci_total, utci_blocks.sum(axis=1), atol=1e-10)
    full_min_c, full_h, full_u = _trim_bins(hours_total, utci_total)
    blocks = []
    for bi in range(4):
        blocks.append(_trim_bins(hours_blocks[:, bi], utci_blocks[:, bi]))

    return (
        cities.city_id.to_numpy(dtype=np.uint32),
        (full_min_c, full_h, full_u),
        blocks,
    )


def pack_binary(city_ids, min_bin_c, hours_arr, utci_arr):
    n_cities, n_months, n_bins = hours_arr.shape
    header = struct.pack("<4sHHhHHH", MAGIC, VERSION, n_cities, min_bin_c, n_bins, n_months, 0)
    city_table = city_ids.astype("<u4").tobytes()

    dir_parts = []
    weights_parts = []
    offsets_parts = []
    for c in range(n_cities):
        for m in range(n_months):
            row_h = hours_arr[c, m]
            row_u = utci_arr[c, m]
            valid = float(row_h.sum())
            nz = np.where(row_h > 0)[0]
            if len(nz) == 0:
                dir_parts.append(struct.pack("<ffBBH", 0.0, 0.0, 0, 0, 0))
                continue
            s_bin = int(nz[0])
            e_bin = int(nz[-1])
            cnt = e_bin - s_bin + 1
            sub_h = row_h[s_bin : e_bin + 1]
            sub_u = row_u[s_bin : e_bin + 1]
            max_h = float(sub_h.max())
            scale = max_h / 65535.0
            dir_parts.append(struct.pack("<ffBBH", valid, scale, s_bin, cnt, 0))
            q_w = np.rint(sub_h / scale).clip(0, 65535).astype("<u2")
            weights_parts.append(q_w.tobytes())
            offsets = np.full(cnt, 128, dtype=np.uint8)
            pos = sub_h > 0
            bin_edges = np.arange(s_bin, e_bin + 1, dtype=np.float64)[pos] + min_bin_c
            means = sub_u[pos] / sub_h[pos]
            offsets[pos] = np.rint(np.clip(means - bin_edges, 0.0, 1.0) * 255.0).astype(np.uint8)
            offsets_parts.append(offsets.tobytes())

    raw = b"".join([header, city_table, *dir_parts, *weights_parts, *offsets_parts])
    return raw, gzip.compress(raw, compresslevel=9, mtime=0)


def load_binary(path=OUT_PATH):
    raw = gzip.decompress(Path(path).read_bytes())
    magic, version, n_cities, min_bin_c, n_bins, n_months, flags = struct.unpack_from("<4sHHhHHH", raw, 0)
    assert magic == MAGIC and version == VERSION and n_months == 12 and flags == 0
    offset = 16
    city_ids = np.frombuffer(raw, dtype="<u4", count=n_cities, offset=offset).astype(np.int64)
    offset += n_cities * 4
    dir_rec = struct.Struct("<ffBBH")
    directory = []
    total_bins = 0
    for c in range(n_cities):
        row = []
        for m in range(n_months):
            valid, scale, s_bin, cnt, _ = dir_rec.unpack_from(raw, offset)
            offset += dir_rec.size
            row.append((valid, scale, s_bin, cnt, total_bins))
            total_bins += cnt
        directory.append(row)
    weights_u16 = np.frombuffer(raw, dtype="<u2", count=total_bins, offset=offset).astype(np.float64)
    offset += total_bins * 2
    offsets_u8 = np.frombuffer(raw, dtype=np.uint8, count=total_bins, offset=offset).astype(np.float64)
    assert offset + total_bins == len(raw)
    return {
        "city_ids": city_ids,
        "min_bin_c": min_bin_c,
        "n_bins": n_bins,
        "n_months": n_months,
        "directory": directory,
        "weights_u16": weights_u16,
        "offsets_u8": offsets_u8,
    }


def score_from_hists(hists, lower_c, upper_c, *, slope="standard", cold_weight=1.0, heat_weight=1.0, start_month=1, end_month=12):
    """Evaluate 689 cities by pooling one or more decoded monthly histogram binaries."""
    city_ids = hists[0]["city_ids"]
    for h in hists[1:]:
        assert np.array_equal(h["city_ids"], city_ids), "Block city roster mismatch"

    span = (end_month - start_month + 12) % 12
    sel_months = [m for m in range(12) if ((m + 1) - start_month + 12) % 12 <= span]

    records = []
    for c, cid in enumerate(city_ids):
        bin_w = {}
        bin_u_sum = {}
        for h in hists:
            min_bin_c = h["min_bin_c"]
            directory = h["directory"]
            weights_u16 = h["weights_u16"]
            offsets_u8 = h["offsets_u8"]
            for m in sel_months:
                _, scale, s_bin, cnt, ptr = directory[c][m]
                if cnt == 0 or scale == 0.0:
                    continue
                for k in range(cnt):
                    w = weights_u16[ptr + k] * scale
                    if w <= 0.0:
                        continue
                    temp_bin = min_bin_c + s_bin + k
                    u = temp_bin + offsets_u8[ptr + k] / 255.0
                    bin_w[temp_bin] = bin_w.get(temp_bin, 0.0) + w
                    bin_u_sum[temp_bin] = bin_u_sum.get(temp_bin, 0.0) + w * u

        # Use the browser's ascending bin order, including for total weight.
        w_sum = 0.0
        cold_h = 0.0
        comfort_h = 0.0
        hot_h = 0.0
        cold_pen = 0.0
        heat_pen = 0.0

        for temp_bin in sorted(bin_w):
            w = bin_w[temp_bin]
            w_sum += w
            a = float(temp_bin)
            b_hi = a + 1.0
            u = bin_u_sum[temp_bin] / w
            if a >= lower_c and b_hi <= upper_c:
                comfort_h += w
            elif b_hi <= lower_c:
                cold_h += w
                cold_pen += w * cold_penalty_scalar(u, lower_c, slope)
            elif a >= upper_c:
                hot_h += w
                heat_pen += w * heat_penalty_scalar(u, upper_c)
            else:
                if lower_c > a:
                    fc = min(b_hi, lower_c) - a
                    mid_c = 0.5 * (a + min(b_hi, lower_c))
                    cold_h += w * fc
                    cold_pen += w * fc * cold_penalty_scalar(mid_c, lower_c, slope)
                c0 = max(a, lower_c)
                c1 = min(b_hi, upper_c)
                if c1 > c0:
                    comfort_h += w * (c1 - c0)
                if upper_c < b_hi:
                    fh = b_hi - max(a, upper_c)
                    mid_h = 0.5 * (max(a, upper_c) + b_hi)
                    hot_h += w * fh
                    heat_pen += w * fh * heat_penalty_scalar(mid_h, upper_c)

        if w_sum <= 0.0:
            records.append({
                "city_id": int(cid),
                "comfort_score": 0.0,
                "cold_loss": 0.0,
                "heat_loss": 0.0,
                "cold_fraction": 0.0,
                "neutral_fraction": 0.0,
                "heat_fraction": 0.0,
            })
            continue
        cold_loss = 100.0 * cold_weight * cold_pen / (3.0 * w_sum)
        heat_loss = 100.0 * heat_weight * heat_pen / (3.0 * w_sum)
        score = max(0.0, 100.0 - cold_loss - heat_loss)
        records.append({
            "city_id": int(cid),
            "comfort_score": score,
            "cold_loss": cold_loss,
            "heat_loss": heat_loss,
            "cold_fraction": cold_h / w_sum,
            "neutral_fraction": comfort_h / w_sum,
            "heat_fraction": hot_h / w_sum,
        })

    df = pd.DataFrame(records).sort_values(["comfort_score", "city_id"], ascending=[False, True]).reset_index(drop=True)
    df["rank"] = df.comfort_score.rank(ascending=False, method="min").astype(int)
    return df


def score_from_hist(hist, lower_c, upper_c, *, slope="standard", cold_weight=1.0, heat_weight=1.0, start_month=1, end_month=12):
    """Evaluate 689 cities from a single decoded histogram binary."""
    return score_from_hists(
        [hist], lower_c, upper_c,
        slope=slope, cold_weight=cold_weight, heat_weight=heat_weight,
        start_month=start_month, end_month=end_month,
    )


def verify(path=OUT_PATH):
    hist = load_binary(path)
    cities = pd.read_csv(REPO / "data/cities.csv", keep_default_na=False)
    assert np.array_equal(hist["city_ids"], cities.city_id.to_numpy(dtype=np.int64)), "City roster mismatch"

    # 1. Baseline 9-26 C vs data/ranking.csv
    base_ref = pd.read_csv(REPO / "data/ranking.csv", keep_default_na=False)
    base_est = score_from_hist(hist, 9.0, 26.0, slope="standard")
    merged = base_ref.merge(base_est, on="city_id", suffixes=("_ref", "_est"))
    max_score_diff = (merged.comfort_score_ref - merged.comfort_score_est).abs().max()
    max_frac_diff = max(
        (merged[f"{k}_ref"] - merged[f"{k}_est"]).abs().max()
        for k in ("cold_fraction", "neutral_fraction", "heat_fraction")
    )
    print(f"Baseline 9-26C: max |score diff| = {max_score_diff:.6f}, max |frac diff| = {max_frac_diff:.6f}")
    assert max_score_diff < 0.005, max_score_diff
    assert max_frac_diff < 0.0005, max_frac_diff
    assert list(base_ref.city_id[:50]) == list(base_est.city_id[:50]), "Top 50 mismatch vs baseline"

    # 2. Dr. Li's 13 C vs data/li13/v1/ranking.csv
    li_ref = pd.read_csv(REPO / "data/li13/v1/ranking.csv", keep_default_na=False)
    li_est = score_from_hist(hist, 13.0, 26.0, slope="steep")
    merged_li = li_ref.merge(li_est, on="city_id", suffixes=("_ref", "_est"))
    li_score_diff = (merged_li.comfort_score_ref - merged_li.comfort_score_est).abs().max()
    li_frac_diff = max(
        (merged_li[f"{k}_ref"] - merged_li[f"{k}_est"]).abs().max()
        for k in ("cold_fraction", "neutral_fraction", "heat_fraction")
    )
    print(f"Li-13 13-26C:   max |score diff| = {li_score_diff:.6f}, max |frac diff| = {li_frac_diff:.6f}")
    assert li_score_diff < 0.005, li_score_diff
    assert li_frac_diff < 0.0005, li_frac_diff
    assert list(li_ref.city_id[:50]) == list(li_est.city_id[:50]), "Top 50 mismatch vs li13"

    # 3. All 12 individual calendar months vs data/calendar_rankings.csv
    cal_ref = pd.read_csv(REPO / "data/calendar_rankings.csv", keep_default_na=False)
    cal_worst = 0.0
    for m in range(1, 13):
        m_est = score_from_hist(hist, 9.0, 26.0, slope="standard", start_month=m, end_month=m)
        m_ref = cal_ref[cal_ref.calendar_month == m]
        mm = m_ref.merge(m_est, on="city_id", suffixes=("_ref", "_est"))
        diff = float((mm.comfort_score_ref - mm.comfort_score_est).abs().max())
        cal_worst = max(cal_worst, diff)
    print(f"Calendar months 1..12: max |score diff| = {cal_worst:.6f}")
    assert cal_worst < 0.01, cal_worst

    # 4. Fixed extreme anchor & monotonicity checks
    for u in (20.0, 26.0, 30.0):
        assert math.isclose(heat_penalty_scalar(46.0, u), 3.0, rel_tol=0, abs_tol=1e-12)
        assert math.isclose(heat_penalty_scalar(54.0, u), 4.0, rel_tol=0, abs_tol=1e-12)
    for l in (6.0, 9.0, 13.0, 20.0):
        assert math.isclose(cold_penalty_scalar(-40.0, l, "standard"), 3.0, rel_tol=0, abs_tol=1e-12)
        assert math.isclose(cold_penalty_scalar(-27.0, l, "steep"), 3.0, rel_tol=0, abs_tol=1e-12)

    # 5. Fractional F bounds (55-85 F) and wrap-around months (12..2)
    f55_85 = score_from_hist(hist, (55.0 - 32.0) * 5.0 / 9.0, (85.0 - 32.0) * 5.0 / 9.0)
    win = score_from_hist(hist, 15.0, 28.0, slope="steep", cold_weight=1.5, start_month=12, end_month=2)
    for label, df in [("55-85F", f55_85), ("15-28C Dec-Feb", win)]:
        assert np.isfinite(df.comfort_score).all()
        assert (df.comfort_score >= 0).all() and (df.comfort_score <= 100).all()
        fsum = df.cold_fraction + df.neutral_fraction + df.heat_fraction
        assert np.allclose(fsum, 1.0, atol=1e-6), f"{label} fractions sum off"

    # 6. Verify 4 five-year blocks & multi-block merge vs data/monthly.parquet
    monthly = pd.read_parquet(REPO / "data/monthly.parquet")
    block_hists = {}
    for label, y0, y1, bpath in YEAR_BLOCKS:
        bh = load_binary(bpath)
        block_hists[label] = bh
        sub = monthly[(monthly.month >= f"{y0}-01-01") & (monthly.month <= f"{y1}-12-01")]
        sums = sub.groupby("city_id", as_index=False)[["valid_hours", "cold_sum", "heat_sum", "cool_hours", "comfortable_hours", "warm_hours"]].sum()
        ref = pd.DataFrame({
            "city_id": sums.city_id.astype(int),
            "comfort_score": (100.0 * (1.0 - (sums.cold_sum + sums.heat_sum) / (3.0 * sums.valid_hours))).clip(lower=0.0),
            "cold_fraction": sums.cool_hours / sums.valid_hours,
            "neutral_fraction": sums.comfortable_hours / sums.valid_hours,
            "heat_fraction": sums.warm_hours / sums.valid_hours,
        }).sort_values(["comfort_score", "city_id"], ascending=[False, True]).reset_index(drop=True)
        est = score_from_hist(bh, 9.0, 26.0, slope="standard")
        mb = ref.merge(est, on="city_id", suffixes=("_ref", "_est"))
        sdiff = float((mb.comfort_score_ref - mb.comfort_score_est).abs().max())
        fdiff = max(float((mb[f"{k}_ref"] - mb[f"{k}_est"]).abs().max()) for k in ("cold_fraction", "neutral_fraction", "heat_fraction"))
        print(f"Block {label}: max |score diff| = {sdiff:.6f}, max |frac diff| = {fdiff:.6f}, size={bpath.stat().st_size:,} B")
        assert sdiff < 0.005 and fdiff < 0.0005, (label, sdiff, fdiff)
        assert list(ref.city_id[:25]) == list(est.city_id[:25]), f"Top 25 mismatch in {label}"
        assert set(ref.city_id[:50]) == set(est.city_id[:50]), f"Top 50 set mismatch in {label}"

    # 7. Verify 2-block merge (2016-2025) vs monthly.parquet
    sub10 = monthly[monthly.month >= "2016-01-01"]
    sums10 = sub10.groupby("city_id", as_index=False)[["valid_hours", "cold_sum", "heat_sum"]].sum()
    ref10 = pd.DataFrame({
        "city_id": sums10.city_id.astype(int),
        "comfort_score": (100.0 * (1.0 - (sums10.cold_sum + sums10.heat_sum) / (3.0 * sums10.valid_hours))).clip(lower=0.0),
    }).sort_values(["comfort_score", "city_id"], ascending=[False, True]).reset_index(drop=True)
    est10 = score_from_hists([block_hists["2016-2020"], block_hists["2021-2025"]], 9.0, 26.0, slope="standard")
    mb10 = ref10.merge(est10, on="city_id", suffixes=("_ref", "_est"))
    sdiff10 = float((mb10.comfort_score_ref - mb10.comfort_score_est).abs().max())
    print(f"Merged 2016-2025: max |score diff| = {sdiff10:.6f}")
    assert sdiff10 < 0.005, sdiff10
    assert list(ref10.city_id[:25]) == list(est10.city_id[:25]), "Top 25 mismatch in merged 2016-2025"
    assert set(ref10.city_id[:50]) == set(est10.city_id[:50]), "Top 50 set mismatch in merged 2016-2025"

    print(f"Verified utci-monthly-1c.zbin ({Path(path).stat().st_size:,} bytes) + 4 five-year blocks: all checks passed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--from-local", action="store_true", help="Build from parent workspace hourly archives.")
    group.add_argument("--from-cache", action="store_true", help="Build from repo cache/ archives.")
    cli.add_argument("--local-root", type=Path, default=REPO.parents[1], help="Parent workspace holding data/hourly and china_revision.")
    cli.add_argument("--workers", type=int, default=6)
    cli.add_argument("--out", type=Path, default=OUT_PATH)
    cli.add_argument("--check", action="store_true", help="Verify the binary against published CSV rankings.")
    args = cli.parse_args()

    if args.from_local or args.from_cache:
        city_ids, (min_bin_c, h_arr, u_arr), blocks = build_histograms(
            local_root=args.local_root if args.from_local else None,
            workers=args.workers,
        )
        raw, gz = pack_binary(city_ids, min_bin_c, h_arr, u_arr)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(gz)
        print(f"Wrote {args.out}: raw={len(raw):,} bytes, gzip={len(gz):,} bytes, min_bin_c={min_bin_c}, n_bins={h_arr.shape[2]}")
        for (label, _, _, bpath), (b_min, b_h, b_u) in zip(YEAR_BLOCKS, blocks):
            b_raw, b_gz = pack_binary(city_ids, b_min, b_h, b_u)
            bpath.write_bytes(b_gz)
            print(f"Wrote {bpath}: raw={len(b_raw):,} bytes, gzip={len(b_gz):,} bytes, min_bin_c={b_min}, n_bins={b_h.shape[2]}")

    if args.check or not (args.from_local or args.from_cache):
        verify(args.out)
