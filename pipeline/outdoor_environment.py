"""Construct the population-cell environmental inputs for the outdoor rankings.

Provide --project pointing to the source archive used for the original ranking
(see SOURCES.md), including data/source/unpacked, china_revision/results/seats.csv,
and china_revision/sources/{map,smod_wgs84.tif}. The public city's released weather
weights are checked before an environmental sample is accepted.
"""

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import pyogrio
import rasterio
import requests
from outdoor_scores import air_score, altitude_factor
from PIL import Image
from pyproj import Transformer
from rasterio.features import shapes
from rasterio.mask import mask
from rasterio.windows import Window
from scipy import ndimage
from shapely import Point, make_valid, transform
from shapely.geometry import shape

REPO = Path(__file__).resolve().parents[1]
SATPM = "https://satpmdata.s3.us-east-1.amazonaws.com/V6GL03/"
TERRAIN = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/"
KEY = ["city_id", "grid_lat", "grid_lon"]


@contextmanager
def atomic_output(path):
    part = path.with_suffix(path.suffix + f".{uuid4().hex}.part")
    try:
        yield part
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)


def fetch(url, path):
    """Write only complete source files; tolerate intermittent archive connections."""
    if path.is_file():
        return path
    for attempt in range(5):
        try:
            with (
                atomic_output(path) as part,
                requests.get(
                    url,
                    headers={"Accept-Encoding": "identity"},
                    stream=True,
                    timeout=(15, 50),
                ) as response,
            ):
                response.raise_for_status()
                if response.status_code != 200:
                    raise ValueError(f"Unexpected HTTP {response.status_code}: {url}")
                length = response.headers.get("Content-Length")
                with part.open("wb") as stream:
                    for block in response.iter_content(256 * 1024):
                        stream.write(block)
                if part.stat().st_size == 0 or (
                    length is not None and part.stat().st_size != int(length)
                ):
                    raise ValueError(f"Incomplete source file: {url}")
            return path
        except (ValueError, requests.RequestException):
            if attempt == 4:
                raise
            time.sleep(2**attempt)


def pm_downloads(cache, previous):
    cache.mkdir(exist_ok=True, parents=True)
    items = []
    for resolution, start in [("0.01", 2020), ("0.1", 2006)]:
        for year in range(start, 2025):
            fine = resolution == "0.01"
            definition = "CNNPM25" if fine else "CNNPM25c0p10"
            prefix = "CNNPM25" if fine else "CNNPM25.0p10"
            name = f"V6GL03.{prefix}.GL.{year}01-{year}12.nc"
            path = cache / name
            if previous is not None and (previous / name).is_file():
                path = previous / name
            url = f"{SATPM}{definition}/Annual/GL/{name}"
            items.append((resolution, year, url, path))
    with ThreadPoolExecutor(max_workers=6) as pool:
        tasks = {
            pool.submit(fetch, url, path): (resolution, year)
            for resolution, year, url, path in items
        }
        for done in as_completed(tasks):
            done.result()
            print("SatPM ready", *tasks[done], flush=True)
    return items


def town_polygon(row, border, source, to_population):
    """Reconstruct the two published connected GHS-SMOD (classes >=21) footprints."""
    with rasterio.open(source / "smod_wgs84.tif") as smod:
        sm, affine = mask(smod, [border], crop=True, filled=False, indexes=1)
    active = (~np.ma.getmaskarray(sm)) & (sm.data >= 21)
    labels, _ = ndimage.label(active, structure=np.ones((3, 3)))
    rr, cc = np.where(active)
    lon, lat = affine * (cc + 0.5, rr + 0.5)
    nearest = np.argmin(
        np.hypot(
            (lon - row.longitude) * np.cos(np.deg2rad(row.latitude)), lat - row.latitude
        )
    )
    component = labels == labels[rr[nearest], cc[nearest]]
    polygon = next(
        shape(geom)
        for geom, value in shapes(
            component.astype("uint8"), mask=component, connectivity=8, transform=affine
        )
        if value == 1
    )
    return transform(polygon.buffer(0), to_population.transform, interleaved=False)


def population_cells(project):
    raw = project / "data/source/unpacked"
    source = project / "china_revision/sources"
    seats = pd.read_csv(project / "china_revision/results/seats.csv").set_index(
        "city_id"
    )
    roster = pd.read_csv(REPO / "data/cities.csv")
    borders = {}
    for path in sorted((source / "map").glob("*.json")):
        for item in json.loads(path.read_bytes())["features"]:
            code = item["properties"]["adcode"]
            if str(code).isdigit():
                borders[int(code)] = item["geometry"]
    footprints = pyogrio.read_dataframe(
        next(raw.glob("*MTUC*2025A_v1_1.shp")), where="Year=2025"
    ).set_index("ID_UC_G0")
    frames = []
    with rasterio.open(next(raw.glob("*POP*.tif"))) as raster:
        assert raster.crs == footprints.crs
        forward = Transformer.from_crs(4326, raster.crs, always_xy=True)
        inverse = Transformer.from_crs(raster.crs, 4326, always_xy=True)
        for city in roster.itertuples():
            if city.footprint == "wup_urban_centre":
                region = footprints.at[city.city_id, "geometry"]
            else:
                seat = seats.loc[city.city_id]
                border = shape(borders[city.city_id])
                if city.footprint == "seat_town_and_suburbs":
                    region = town_polygon(seat, border, source, forward)
                else:
                    boundary = make_valid(
                        transform(border, forward.transform, interleaved=False)
                    )
                    if city.footprint == "seat_urban_centre":
                        area = footprints.at[int(seat.wup_id), "geometry"]
                    elif city.footprint == "seat_3km_buffer":
                        area = Point(
                            *forward.transform(seat.longitude, seat.latitude)
                        ).buffer(3000)
                    else:
                        raise ValueError(city.footprint)
                    region = (
                        area if boundary.covers(area) else area.intersection(boundary)
                    )
                    if region.is_empty and city.footprint == "seat_3km_buffer":
                        region = area
            values, affine = mask(raster, [region], crop=True, filled=False, indexes=1)
            rows, cols = np.where((~np.ma.getmaskarray(values)) & (values.data > 0))
            x, y = affine * (cols + 0.5, rows + 0.5)
            lon, lat = inverse.transform(x, y)
            pop = values.data[rows, cols].astype(float)
            if city.footprint != "wup_urban_centre":
                np.testing.assert_allclose(
                    pop.sum(), seat.core_population, rtol=1e-6, err_msg=city.city
                )
            frames.append(
                pd.DataFrame(
                    {
                        "city_id": city.city_id,
                        "lat": lat,
                        "lon": lon,
                        "pop": pop,
                        "weight": pop / pop.sum(),
                        "grid_lat": np.floor(lat * 4 + 0.5) / 4,
                        "grid_lon": np.floor(lon * 4 + 0.5) / 4,
                    }
                )
            )
    cells = pd.concat(frames, ignore_index=True)
    weights = (
        pd.read_csv(REPO / "data/grid_weights.csv").set_index(KEY).weight.sort_index()
    )
    computed = cells.groupby(KEY).weight.sum().sort_index()
    pd.testing.assert_index_equal(weights.index, computed.index)
    np.testing.assert_allclose(weights, computed, rtol=1e-6, atol=1e-9)
    return cells


def elevations(cells, cache, previous, workers):
    """Read zoom-10 Terrarium height samples at inhabited 1 km population centroids."""
    size = 256 * 2**10
    x = np.floor((cells.lon + 180) / 360 * size).astype(int)
    y = np.floor(
        (1 - np.arcsinh(np.tan(np.deg2rad(cells.lat))) / np.pi) * size / 2
    ).astype(int)
    locations = pd.DataFrame(
        {"tx": x // 256, "ty": y // 256, "px": x % 256, "py": y % 256}
    )
    result = np.full(len(cells), np.nan)

    def read_tile(item):
        (tx, ty), loc = item
        url = f"{TERRAIN}10/{tx}/{ty}.png"
        name = f"terrarium-10-{tx}-{ty}.png"
        path = cache / name
        if previous is not None and (previous / name).is_file():
            path = previous / name
        fetch(url, path)
        with Image.open(path) as tile:
            if tile.size != (256, 256) or tile.mode != "RGB":
                raise ValueError(f"Invalid terrain tile {path.name}")
            rgb = np.asarray(tile, dtype=float)[loc.py, loc.px]
        result[loc.index] = rgb[:, 0] * 256 + rgb[:, 1] + rgb[:, 2] / 256 - 32768
        return (url, path)

    groups = locations.groupby(["tx", "ty"])
    sources = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(read_tile, item) for item in groups]
        for index, task in enumerate(as_completed(futures), 1):
            sources.append(task.result())
            if index % 200 == 0:
                print(f"Terrain tiles {index}/{groups.ngroups}", flush=True)
    return result, sources


def checked_terrain(cells, raw, cache):
    """For anomalous coastal samples in Japan, locate land using GSI's native DEM.

    Use the median of available land heights 300 m N/S/E/W. Preserve unsampled
    weight when no land height is available or outside the Japanese DEM service.
    """
    cells["raw_elevation_m"] = raw
    valid = np.isfinite(raw) & (raw >= -450) & (raw < 9000)
    cells["elevation_m"] = np.where(valid, raw, np.nan)
    cells["elevation_source"] = np.where(valid, "terrarium", "missing")
    japan = pd.read_csv(REPO / "data/cities.csv").query("iso3 == 'JPN'").city_id
    delta = np.rad2deg(300 / 6371008.8)
    sources = []
    for i, cell in cells.loc[~valid & cells.city_id.isin(japan)].iterrows():
        dx = delta / np.cos(np.deg2rad(cell.lat))
        points = [
            (cell.lon, cell.lat + delta),
            (cell.lon, cell.lat - delta),
            (cell.lon + dx, cell.lat),
            (cell.lon - dx, cell.lat),
        ]
        heights = []
        for lon, lat in points:
            url = (
                "https://cyberjapandata2.gsi.go.jp/general/dem/scripts/getelevation.php"
                f"?lon={lon:.9f}&lat={lat:.9f}&outtype=JSON"
            )
            path = cache / f"gsi-{lon:.9f}-{lat:.9f}.json"
            fetch(url, path)
            sources.append((url, path))
            value = json.loads(path.read_bytes())["elevation"]
            if isinstance(value, (float, int)) and -450 <= value < 9000:
                heights.append(value)
        if len(heights) >= 2:
            cells.at[i, "elevation_m"] = np.median(heights)
            cells.at[i, "elevation_source"] = "gsi_land_neighbours"
    cells["F"] = altitude_factor(cells.elevation_m)
    return sources


def raster_samples(path, cells, year, resolution):
    """Read successive strips to avoid unpacking a global fine-resolution raster into RAM."""
    result = np.full(len(cells), np.nan)
    with rasterio.open(path) as src:
        tags = src.tags()
        if (
            tags["NC_GLOBAL#TIMECOVERAGE"] != str(year)
            or tags["PM25#units"] != "ug/m3"
            or src.count != 1
            or src.scales[0] != 1
            or src.offsets[0] != 0
        ):
            raise ValueError(f"Unexpected SatPM raster metadata: {path}")
        np.testing.assert_allclose(
            src.res, (float(resolution), float(resolution)), rtol=1e-4
        )
        rows, cols = rasterio.transform.rowcol(src.transform, cells.lon, cells.lat)
        inside = (rows >= 0) & (cols >= 0) & (rows < src.height) & (cols < src.width)
        indices = np.flatnonzero(inside)
        strip = 96
        order = indices[np.argsort(rows[indices] // strip)]
        groups = np.split(order, np.flatnonzero(np.diff(rows[order] // strip)) + 1)
        for idx in groups:
            if not len(idx):
                continue
            r0, r1 = rows[idx].min(), rows[idx].max() + 1
            col0, col1 = cols[idx].min(), cols[idx].max() + 1
            values = src.read(
                1, window=Window(col0, r0, col1 - col0, r1 - r0), masked=True
            )
            result[idx] = np.ma.filled(values[rows[idx] - r0, cols[idx] - col0], np.nan)
    if np.any(result[np.isfinite(result)] < 0):
        raise ValueError(f"Negative PM concentration in {path.name}.")
    return result


def air_components(cells, items):
    values = {
        (res, year): raster_samples(path, cells, year, res)
        for res, year, _, path in items
    }

    def average(res, start):
        # An incomplete source time series is unknown, including cells outside the SatPM domain.
        return np.mean([values[res, year] for year in range(start, 2025)], axis=0)

    coarse = average("0.1", 2020)
    fine = average("0.01", 2020)
    cells["pm25_fine"] = fine
    cells["pm25_coarse"] = coarse
    cells["pm25_long"] = average("0.1", 2006)
    cells["pm25"] = np.where(np.isfinite(fine), fine, coarse)
    cells["pm_source"] = np.select(
        [np.isfinite(fine), np.isfinite(coarse)], ["fine", "coarse"], default="missing"
    )
    cells["air_score"] = air_score(cells.pm25)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        type=Path,
        required=True,
        help="Directory with the original population and footprint source archives",
    )
    parser.add_argument(
        "--work",
        type=Path,
        required=True,
        help="Write environment.parquet, the source manifest and the source cache here",
    )
    parser.add_argument(
        "--previous-cache",
        type=Path,
        help="Optional folder containing original unmodified SatPM or Terrarium files",
    )
    parser.add_argument("--download-workers", type=int, default=12)
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    cache = args.work / "sources"
    cache.mkdir(exist_ok=True)
    cells = population_cells(args.project)
    print(
        f"Validated {len(cells):,} population cells in {cells.city_id.nunique()} cities",
        flush=True,
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        pm_task = pool.submit(pm_downloads, cache, args.previous_cache)
        terrain, sources = elevations(
            cells, cache, args.previous_cache, args.download_workers
        )
        items = pm_task.result()
    sources.extend(checked_terrain(cells, terrain, cache))
    air_components(cells, items)
    sources.extend((url, path) for _, _, url, path in items)
    manifest = []
    for url, path in sorted(sources):
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        manifest.append(
            {
                "url": url,
                "file": path.name,
                "bytes": path.stat().st_size,
                "sha256": digest,
            }
        )
    with atomic_output(args.work / "environment-sources.csv") as pending:
        pd.DataFrame(manifest).to_csv(pending, index=False)
    with atomic_output(args.work / "environment.parquet") as pending:
        cells.to_parquet(pending, index=False)
    print(cells.pm_source.value_counts().to_string(), flush=True)


if __name__ == "__main__":
    main()
