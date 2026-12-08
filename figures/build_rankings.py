"""Render the English million-plus city ranking charts from the published CSV."""

import csv
from collections import Counter, defaultdict
from decimal import Decimal
from functools import lru_cache
from math import ceil
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "figures" / "rankings"
VERSION = "v1.1.1"
REPO = "github.com/lisiqi1983/global-city-thermal-comfort"
PER_PAGE = 40
COL, ROW, TOP, FOOT = 1120, 50, 225, 192
INK, TEAL, MUTED = "#193733", "#00665b", "#485f59"
PAPER, BAND, LINE = "#fffef9", "#f1f5ef", "#c2d1c9"
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"


@lru_cache(maxsize=None)
def font(size, style=""):
    return ImageFont.truetype(str(FONTS / f"DejaVuSans{style}.ttf"), size)


def label(draw, x, y, text, width, size, style="", color=INK, right=False):
    """Fit the whole label to its own column, preserving the released spelling."""
    for point in range(size, 12, -1):
        face = font(point, style)
        if face.getlength(text) <= width - 3:
            break
    else:
        raise ValueError(f"Text does not fit: {text!r}")
    draw.text((x, y), text, font=face, fill=color, anchor="rm" if right else "lm")


def read_rows():
    with (ROOT / "data" / "ranking.csv").open(encoding="utf-8", newline="") as src:
        rows = list(csv.DictReader(src))
    names = Counter((r["iso3"], r["city"]) for r in rows)
    groups = defaultdict(list)
    previous = {}
    for r in rows:
        group = groups[r["iso3"]]
        score = Decimal(r["comfort_score"])
        if not group or score != previous[r["iso3"]]:
            local_rank = len(group) + 1
        else:
            local_rank = group[-1]["local_rank"]
        r["local_rank"] = local_rank
        r["name"] = r["city"]
        if names[r["iso3"], r["city"]] > 1:
            r["name"] += f" ({r['province']})"
        group.append(r)
        previous[r["iso3"]] = score
    return rows, groups


def header(draw, width, title, scope, range_label):
    draw.rectangle((0, 0, width, 149), fill=INK)
    label(draw, 42, 30, "GLOBAL CITY THERMAL COMFORT", 500, 19,
          "-Bold", "#9de5cb")
    label(draw, width - 42, 30, "2006–2025", 200, 19, "-Bold", PAPER, True)
    label(draw, 40, 84, title, width - 80, 47, "-Bold", PAPER)
    label(draw, 42, 127, scope, width - 84, 20, color="#daeae1")
    label(draw, 42, 169, "UTCI-based score  ·  07:00–22:00 local time",
          740, 18, color=MUTED)
    label(draw, width - 42, 169, range_label, 306, 18, "-Bold", TEAL, True)


def table(draw, offset, rows, global_chart):
    def write(x, y, text, width, size, style="", color=INK, right=False):
        label(draw, offset + x, y, text, width, size, style, color, right)

    write(95, 206, "Global" if global_chart else "Local", 63, 18, "-Bold", TEAL, True)
    write(127, 206, "City / urban area", 490, 18, "-Bold", TEAL)
    if global_chart:
        write(635, 206, "Country / area", 238, 18, "-Bold", TEAL)
    else:
        write(810, 206, "Global rank", 141, 18, "-Bold", TEAL, True)
    write(1078, 206, "Score / 100", 200, 18, "-Bold", TEAL, True)
    draw.line((offset+32, TOP-2, offset+1088, TOP-2), fill=TEAL, width=2)
    for j, r in enumerate(rows):
        y = TOP + j * ROW
        if j % 2 == 0:
            draw.rectangle((offset+32, y, offset+1088, y+ROW-1), fill=BAND)
        mid = y + ROW//2
        left_rank = r["rank"] if global_chart else str(r["local_rank"])
        write(95, mid, left_rank, 65, 22, "-Bold", TEAL, True)
        sub = (f"Seat: {r['climate_area']}" if r["iso3"] == "CHN"
               and r["city"] != r["climate_area"] else "")
        write(127, mid-8 if sub else mid, r["name"], 490, 23, "-Bold")
        if sub:
            write(127, mid+12, sub, 490, 16, color=MUTED)
        if global_chart:
            write(635, mid, r["country_or_area"], 236, 19, color=MUTED)
        else:
            write(810, mid, r["rank"], 100, 22, right=True)
        score = Decimal(r["comfort_score"])
        x0, length = offset+889, 98
        draw.rectangle((x0, mid-4, x0+length-1, mid+4), fill="#d7e2da")
        filled = round(length*score/100)
        if filled:
            draw.rectangle((x0, mid-4, x0+filled-1, mid+4), fill="#42937d")
        write(1078, mid, f"{score:.2f}", 84, 24, "-Bold", INK, True)


def footer(draw, y, width, coverage_note):
    draw.line((32, y, width-32, y), fill=TEAL, width=2)
    details = [
        ("UTCI-based score out of 100. Higher is better. Ranks use unrounded scores.", 19, "-Bold", INK),
        (coverage_note, 17, "", MUTED),
        (f"Global City Thermal Comfort contributors  ·  {VERSION}  ·  CC BY 4.0", 18, "-Bold", TEAL),
        (f"{REPO}/releases/tag/{VERSION}", 17, "", TEAL),
        ("C3S/ECMWF via Open-Meteo · NASA POWER/CERES · UN DESA · EC–JRC/GHSL · China's 2020 census", 16, "", MUTED),
        ("Time zones: timezonefinder / © OpenStreetMap contributors (ODbL).", 16, "", MUTED),
    ]
    for dy, (s, size, style, color) in zip((24, 52, 84, 108, 139, 162), details):
        label(draw, 42, y+dy, s, COL-80, size, style, color)


def render(path, rows, total, country="", page=None, total_pages=None):
    global_chart = not country
    # Read full posters down each column, proceeding from left to right.
    columns = min(4, ceil(len(rows)/80)) if page is None else 1
    n = ceil(len(rows)/columns)
    width = columns * COL
    y_end = TOP + ROW*n
    canvas = Image.new("RGB", (width, y_end+FOOT), PAPER)
    draw = ImageDraw.Draw(canvas)
    if global_chart:
        title = "Outdoor thermal comfort in million-plus cities"
        scope = f"Global ranking  ·  {total} qualifying urban areas  ·  128 countries and areas"
        coverage_note = "Urban population exceeds 1 million. Mainland China qualifies by jurisdiction and is scored at its government seat."
    else:
        title = "Mainland China" if rows[0]["iso3"] == "CHN" else country
        unit = "qualifying entry" if total == 1 else "qualifying entries"
        scope = f"Outdoor thermal comfort in million-plus cities  ·  {total} {unit}"
        if rows[0]["iso3"] == "CHN":
            coverage_note = "2020 census: over 1 million urban residents in the jurisdiction. Climate is scored at the government seat."
        else:
            coverage_note = "Each urban centre had more than 1 million residents in the UN's 2025 population estimates."
    key = "rank" if global_chart else "local_rank"
    note = (f"Ranks {rows[0][key]}–{rows[-1][key]}  ·  {page}/{total_pages}"
            if page else "Complete ranking")
    header(draw, width, title, scope, note)
    for i in range(columns):
        table(draw, i*COL, rows[i*n:(i+1)*n], global_chart)
        if i:
            draw.line((i*COL, 194, i*COL, y_end-1), fill=LINE, width=2)
    footer(draw, y_end+4, width, coverage_note)
    info = PngImagePlugin.PngInfo()
    info.add_itxt("Title", f"{title} — {scope} — {note}")
    info.add_itxt("Source", f"https://{REPO}/releases/tag/{VERSION}")
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path, pnginfo=info, compress_level=7)
    canvas.close()


def charts(folder, rows, country=""):
    render(folder/"complete.png", rows, len(rows), country)
    pages = []
    if len(rows) > PER_PAGE:
        count = ceil(len(rows)/PER_PAGE)
        for i in range(count):
            chunk = rows[i*PER_PAGE:(i+1)*PER_PAGE]
            path = folder/f"page-{i+1:02d}.png"
            render(path, chunk, len(rows), country, i+1, count)
            key = "local_rank" if country else "rank"
            pages.append(f"[{chunk[0][key]}–{chunk[-1][key]}]({path.relative_to(GALLERY).as_posix()})")
    return pages


def main():
    rows, groups = read_rows()
    with (ROOT / "figures/localization/editions.tsv").open(encoding="utf-8", newline="") as src:
        editions = {r["iso3"]: r["language"] for r in csv.DictReader(src, delimiter="\t")}
    world_pages = charts(GALLERY/"global", rows)
    index = [
        "# Outdoor thermal comfort in million-plus cities", "",
        f"All {len(rows)} qualifying urban areas across {len(groups)} countries and areas. "
        "Rankings use unrounded 0–100 scores over valid outdoor exposure from 07:00 to 22:00 local time, 2006–2025.", "",
        "[Download the full global poster](global/complete.png) · [Download all charts (ZIP)]"
        f"(https://{REPO}/releases/download/{VERSION}/million-plus-city-charts.zip) · "
        "[Source CSV](../../data/ranking.csv) · [Methods](../../METHODS.md) · [Source credits](../../SOURCES.md)", "",
        "## Global rank pages", "", " · ".join(world_pages), "",
        "Read complete multi-column charts down each column, from left to right. "
        "The score bars share a fixed 0–100 scale. Equal displayed scores may differ before rounding.", "",
        "## Rankings by country or area", "",
        "Local rank compares only entries in the same country or area in the study. "
        "Global rank compares all entries. Each link opens a shareable English PNG.", "",
        "For 439 entries the 2025 UN urban centre exceeds one million residents. "
        "For 250 mainland Chinese entries the entire jurisdiction exceeds one million urban residents in the 2020 census. "
        "Their climate is scored at the government seat. Hong Kong, Macao and Taiwan use the UN urban-centre criterion. "
        "The table follows the country and area groups in the source CSV.", "",
        "| Country or area | Entries | English image | Local-language image | Local rank pages (English) |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for iso, group in sorted(groups.items(), key=lambda item: item[1][0]["country_or_area"]):
        country = group[0]["country_or_area"]
        folder = GALLERY/"countries"/iso.lower()
        pages = charts(folder, group, country)
        index.append(f"| {country} | {len(group)} | [PNG](countries/{iso.lower()}/complete.png) | "
                     f"[{editions[iso]}](../local/{iso.lower()}/{editions[iso]}.png) | "
                     + (" · ".join(pages) if pages else "—") + " |")
    index.extend(["", f"Graphics: Global City Thermal Comfort contributors, {VERSION} (2026), "
                  "[CC BY 4.0](../../LICENSE-DATA.md). Original score dataset: "
                  f"[v1.1.0](https://{REPO}/tree/v1.1.0).",
                  "To regenerate the gallery, install Pillow and Matplotlib and run "
                  "`python figures/build_rankings.py` from the repository root.", ""])
    (GALLERY/"README.md").write_text("\n".join(index), encoding="utf-8")


if __name__ == "__main__":
    main()
