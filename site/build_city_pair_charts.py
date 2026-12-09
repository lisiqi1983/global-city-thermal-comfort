"""Rebuild the two city stories' data and 1200 × 630 PNGs (matplotlib and a CJK font)."""
import argparse
import csv
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.patches import Rectangle


ROOT = Path(__file__).resolve().parents[1]
VERSION = "v1.4.7"
DOI = "10.5281/zenodo.24990309"
SOURCE = "https://github.com/lisiqi1983/global-city-thermal-comfort/blob/" + VERSION + "/data/"
DAY = "calendar_rankings.csv"
NIGHT = "night_rankings.csv"
GREEN, RUST, INK, MUTED, PAPER, TRACK = (
    "#096451", "#A34827", "#153C32", "#475C52", "#FBFAF4", "#E1E7DD",
)


def select_rows(filename, month, cities):
    with (ROOT / "data" / filename).open(encoding="utf-8", newline="") as stream:
        source = csv.DictReader(stream)
        rows = {}
        for row in source:
            if row["city_id"] not in cities:
                continue
            matches = (row["calendar_month"] == str(month) if filename == DAY
                       else row["period"] == f"month-{month:02}")
            if matches:
                rows[row["city_id"]] = row
    values = []
    for city_id in cities:
        row = rows[city_id]
        values.append({
            "city_id": city_id, "city": row["city"], "calendar_month": month,
            "local_time_window": "07:00–22:00" if filename == DAY else "20:00–02:00",
            "valid_weighted_hours": row["valid_hours"],
            "comfort_fraction": row["neutral_fraction"], "cold_fraction": row["cold_fraction"],
            "heat_fraction": row["heat_fraction"], "data_version": VERSION,
            "source_url": SOURCE + filename,
        })
    return values


def chinese_font():
    for family in ("Noto Sans CJK SC", "Microsoft YaHei", "Source Han Sans CN", "PingFang SC", "Noto Sans SC"):
        try:
            font_manager.findfont(family, fallback_to_default=False)
            return family
        except ValueError:
            continue
    raise RuntimeError("Install Noto Sans CJK SC or another supported Simplified Chinese font.")


def draw(path, chinese, rows, labels, groups):
    family = chinese_font() if chinese else "DejaVu Sans"
    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=PAPER)
    # All four bars use the same zero baseline and the same 100 percent width.
    def text(x, y, content, size, *, color=INK, bold=False, right=False, serif=False):
        fig.text(x / 1200, 1 - y / 630, content, fontsize=size,
                 va="center", ha="right" if right else "left", color=color,
                 weight="bold" if bold else "normal",
                 fontfamily="DejaVu Serif" if serif and not chinese else family)

    def box(x, y, width, height, color):
        fig.add_artist(Rectangle((x / 1200, 1 - (y + height) / 630),
                                 width / 1200, height / 630, transform=fig.transFigure,
                                 facecolor=color, edgecolor="none"))

    text(46, 40, "中国 · 云南" if chinese else "SOUTH AFRICA   /   DECEMBER",
         14, color=GREEN, bold=True)
    text(1148, 40, "2006–2025", 14, color=MUTED, right=True)
    text(44, 117, "昆明和曲靖，十月与一月" if chinese else "Cape Town and Durban", 42, serif=True)
    text(47, 183, "当地 07:00–22:00，各月评估时段落在舒适区的比例"
         if chinese else "Share of December hours in the outdoor comfort band", 21)
    for column, group in enumerate(groups):
        left = 48 + column * 570
        text(left, 253, group, 23, bold=True)
        for index, (name, color) in enumerate(zip(labels, (GREEN, RUST))):
            share = float(rows[2 * column + index]["comfort_fraction"])
            y = 317 + 96 * index
            text(left, y, name, 18, color=color, bold=True)
            text(left + 500, y, f"{share:.1%}", 21, bold=True, right=True)
            box(left, y + 24, 500, 14, TRACK)
            box(left, y + 24, 500 * share, 14, color)
    box(48, 498, 1104, 1, "#ACBDB2")
    text(48, 533, "舒适区：体感温度指数（UTCI）9–26 °C，按人口加权。"
         if chinese else "Local time in both cities. Comfort band: UTCI 9–26 °C, weighted by population.", 14)
    text(48, 580, "Global City Thermal Comfort  ·  v1.4.7  ·  CC BY 4.0", 12, color=MUTED)
    text(1148, 580, "doi.org/" + DOI, 12, right=True, color=MUTED)
    fig.savefig(path, dpi=100, facecolor=PAPER)
    plt.close(fig)


def save(directory, rows, labels, groups, chinese=False):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "data.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    draw(directory / "chart.png", chinese, rows, labels, groups)


def package(directory, package_directory, chinese):
    package_directory.mkdir(parents=True, exist_ok=True)
    supplement = (("evening-calendar.svg", "day-evening.csv", "mainland-top-ten.png", "mainland-top-ten.csv") if chinese else
                  ("december-comfort-bands.svg", "seasonal-comparison.csv"))
    page = "https://lisiqi1983.github.io/global-city-thermal-comfort/" + directory.relative_to(ROOT).as_posix() + "/"
    credit = (
        f"{'云南八席与昆明、曲靖的逐月比较' if chinese else 'Cape Town and Durban'}\n{page}\n\n"
        f"Siqi Li, Global City Thermal Comfort, data {VERSION} (2006–2025).\n"
        f"https://doi.org/{DOI}\n"
        "Original chart and derived statistics: CC BY 4.0.\n"
        "https://creativecommons.org/licenses/by/4.0/\n"
        "Credit the source and note changes. Third-party inputs retain their source terms.\n"
        f"https://github.com/lisiqi1983/global-city-thermal-comfort/blob/{VERSION}/SOURCES.md\n\n"
        "data.csv contains the four headline observations. monthly.csv covers all twelve calendar months.\n"
        "The two-city charts show percentages. Share units are identified in the individual CSV headers.\n"
        f"Supplementary figure: {supplement[0]}. Additional table: {supplement[1]}.\n"
    )
    if chinese:
        credit += "mainland-top-ten.png and mainland-top-ten.csv show annual scores out of 100 and mainland/global ranks.\n"
    with ZipFile(package_directory / f"{directory.name}.zip", "w", compression=ZIP_DEFLATED) as out:
        for name in ("chart.png", "data.csv", "monthly.csv", *supplement):
            out.write(directory / name, name)
        out.writestr("README.txt", credit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, help="also write the two redistributable ZIP bundles here")
    parser.add_argument("--packages-only", action="store_true", help="package the published files without redrawing the figures")
    args = parser.parse_args()
    if args.packages_only and args.packages is None:
        parser.error("--packages-only requires --packages")
    cape, yunnan_page = ROOT / "cape-town-durban", ROOT / "zh-hans/kunming-qujing"
    south_africa = ("413", "5227")
    yunnan = ("530100", "530300")
    if not args.packages_only:
        save(cape,
             select_rows(DAY, 12, south_africa) + select_rows(NIGHT, 12, south_africa),
             ("Cape Town", "Durban"), ("07:00–22:00", "20:00–02:00"))
        save(yunnan_page,
             select_rows(DAY, 10, yunnan) + select_rows(DAY, 1, yunnan),
             ("昆明", "曲靖"), ("十月", "一月"), chinese=True)
    if args.packages:
        package(cape, args.packages, chinese=False)
        package(yunnan_page, args.packages, chinese=True)
