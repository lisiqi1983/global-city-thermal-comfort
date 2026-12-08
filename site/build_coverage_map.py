"""Render the annual explorer's coverage map from the released weighted weather cells."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
LAND = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
        "ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_110m_land.geojson")
W, H, SCALE = 1080, 485, 2


def position(lon, lat):
    # Equal Earth projection (Šavrič, Patterson and Jenny). Crop polar land outside the sample.
    theta = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    a, b, c, d = 1.340264, -.081106, .000893, .003796
    x = 2 * math.sqrt(3) * math.radians(lon) * math.cos(theta) / (
        3 * (a + 3*b*theta**2 + 7*c*theta**6 + 9*d*theta**8))
    y = theta * (a + b*theta**2 + c*theta**6 + d*theta**8)
    return (W/2 + x*193)*SCALE, (H*.56 - y*212)*SCALE


def draw_map():
    with urlopen(LAND, timeout=45) as response:
        features = json.load(response)["features"]
    canvas = Image.new("RGBA", (W*SCALE, H*SCALE))
    draw = ImageDraw.Draw(canvas)
    for feature in features:
        geom = feature["geometry"]
        polygons = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for polygon in polygons:
            for i, ring in enumerate(polygon):
                draw.polygon([position(x,y) for x,y in ring], fill="#416b61" if i == 0 else (0,0,0,0))
    grid = Image.new("RGBA", canvas.size)
    lines = ImageDraw.Draw(grid)
    for lon in range(-150, 180, 30):
        lines.line([position(lon,lat) for lat in range(-60,86,2)], fill=(170,211,191,42), width=SCALE)
    for lat in range(-60, 90, 30):
        lines.line([position(lon,lat) for lon in range(-180,181,2)], fill=(170,211,191,42), width=SCALE)
    canvas = Image.alpha_composite(canvas, grid)
    draw = ImageDraw.Draw(canvas)
    sums = defaultdict(lambda: [0.,0.,0.,0.])
    with (DATA/"grid_weights.csv").open(encoding="utf8") as stream:
        for r in csv.DictReader(stream):
            weight, lon, lat = float(r["weight"]), math.radians(float(r["grid_lon"])), float(r["grid_lat"])
            s = sums[r["city_id"]]
            s[0] += weight*math.sin(lon)
            s[1] += weight*math.cos(lon)
            s[2] += weight*lat
            s[3] += weight
    with (DATA/"ranking.csv").open(encoding="utf8") as stream:
        cities = {r["city_id"] for r in csv.DictReader(stream)}
    if set(sums) != cities:
        raise ValueError("Weather cell locations and ranking roster differ")
    for sin_lon, cos_lon, lat, weight in sums.values():
        x,y = position(math.degrees(math.atan2(sin_lon,cos_lon)),lat/weight)
        radius = 2.6*SCALE
        draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill="#f6d894",outline="#4b5647",width=SCALE)
    canvas.resize((W,H),Image.Resampling.LANCZOS).save(HERE/"coverage-map.png", optimize=True)


if __name__ == "__main__":
    draw_map()
