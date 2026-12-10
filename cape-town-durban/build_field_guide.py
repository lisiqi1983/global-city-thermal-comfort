"""Rebuild the December chart and the four-season table from the published monthly CSV."""
import csv
from math import fsum
from pathlib import Path


HERE = Path(__file__).resolve().parent
CITIES = ("Cape Town", "Durban")
WINDOWS = ("07:00–22:00", "20:00–02:00")
SEASONS = (
    ("Summer", "Dec–Feb", (12, 1, 2)),
    ("Autumn", "Mar–May", (3, 4, 5)),
    ("Winter", "Jun–Aug", (6, 7, 8)),
    ("Spring", "Sep–Nov", (9, 10, 11)),
)
BANDS = (("cool", "cold_fraction"), ("comfort", "comfort_fraction"), ("warm", "heat_fraction"))


def export_december_svg(data):
    colours = ("#315a9b", "#13725b", "#a8431d")
    elements = []
    for i, (window, city) in enumerate((w, c) for w in WINDOWS for c in CITIES):
        row = data[12, window, city]
        y = 133 + i * 57
        elements.append(f'<text x="27" y="{y}" font-weight="700">{city}</text>')
        elements.append(f'<text x="27" y="{y+20}" font-size="14">{window}</text>')
        x = 200
        for j, (_, field) in enumerate(BANDS):
            fraction = float(row[field])
            width = 438 * fraction
            elements.append(f'<rect x="{x:.2f}" y="{y-10}" width="{width:.2f}" height="18" fill="{colours[j]}"/>')
            elements.append(f'<text x="{745+95*j}" y="{y+6}" text-anchor="end">{fraction:.1%}</text>')
            x += width
    chart = f'''<svg xmlns="http://www.w3.org/2000/svg" xml:lang="en" viewBox="0 0 970 422" width="970" height="422" role="img" aria-labelledby="title desc">
<title id="title">December outdoors in Cape Town and Durban</title>
<desc id="desc">Cool, comfortable and hot shares of citywide weighted hours in two overlapping local time windows in December, 2006–2025.</desc>
<rect x="0" y="0" width="970" height="422" fill="#faf8f2"/>
<g fill="#183b34" font-family="sans-serif" font-size="17">
<text x="27" y="43" font-size="29" font-weight="700">December outdoors in Cape Town and Durban</text>
<text x="27" y="72">Share of valid outdoor hours, 2006–2025 · Both windows in local time</text>
<text x="745" y="106" text-anchor="end" fill="#315a9b">Cool</text><text x="840" y="106" text-anchor="end" fill="#13725b">Comfort</text><text x="935" y="106" text-anchor="end" fill="#a8431d">Hot</text>
{''.join(elements)}
<path d="M27 224H938 M27 337H938" stroke="#a8b3a9"/>
<text x="27" y="366" font-size="15">Comfort band: UTCI 9–26 °C. Values rounded to one decimal place.</text>
<text x="27" y="398" font-size="14">Siqi Li · Global City Thermal Comfort · Dataset v1.4.7 · doi.org/10.5281/zenodo.24990309 · CC BY 4.0</text>
</g></svg>'''
    (HERE / "december-comfort-bands.svg").write_text(chart + "\n", encoding="utf-8", newline="\n")


def december_chart(data):
    rows = []
    for window in WINDOWS:
        for city in CITIES:
            row = data[12, window, city]
            segments, values = [], []
            for cls, field in BANDS:
                percent = 100 * float(row[field])
                segments.append(f'<i class="za-{cls}" style="width:{percent:.4f}%"></i>')
                values.append(f'<td>{percent:.1f}%</td>')
            rows.append(f'<tr><th scope="row">{city}<small>{window}</small></th><td class="za-bar-cell"><span class="za-bar" aria-hidden="true">{"".join(segments)}</span></td>{"".join(values)}</tr>')
    return f'''<figure class="za-composition">
  <figcaption><strong>Where December hours fall</strong><span>Share of valid hours in each city and time window, 2006–2025.</span></figcaption>
  <table><thead><tr><th scope="col">City and local time</th><th class="za-bar-cell" scope="col">Share of hours</th><th scope="col"><i class="za-swatch za-cool" aria-hidden="true"></i>Cool</th><th scope="col"><i class="za-swatch za-comfort" aria-hidden="true"></i>Comfort</th><th scope="col"><i class="za-swatch za-warm" aria-hidden="true"></i>Hot</th></tr></thead>
  <tbody>{"".join(rows)}</tbody></table>
  <p class="za-note">Cool: UTCI below 9 °C. Hot: above 26 °C. Percentages are rounded independently. <a href="december-comfort-bands.svg" download>Save this chart (SVG)</a> · <a href="data.csv" download>December figures (CSV)</a></p>
</figure>'''


def season_table(data):
    csv_rows, html_rows = [], []
    for season, label, months in SEASONS:
        cells = []
        for window in WINDOWS:
            for city in CITIES:
                records = [data[m, window, city] for m in months]
                total = fsum(float(r["valid_weighted_hours"]) for r in records)
                comfort = fsum(float(r["valid_weighted_hours"]) * float(r["comfort_fraction"]) for r in records)
                fraction = comfort / total
                csv_rows.append(dict(season=season, months=label, city=city, local_time_window=window,
                                     valid_weighted_hours=total, comfort_fraction=fraction))
                cells.append(f'<td>{fraction:.1%}</td>')
        html_rows.append(f'<tr><th scope="row">{season}<small>{label}</small></th>{"".join(cells)}</tr>')
    with (HERE / "seasonal-comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=csv_rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(csv_rows)
    return f'''<table class="za-seasons">
  <caption>Hours in the comfort band, by Southern Hemisphere season</caption>
  <colgroup span="1"></colgroup><colgroup span="2"></colgroup><colgroup span="2"></colgroup>
  <thead><tr><th scope="col" rowspan="2">Season</th><th scope="colgroup" colspan="2">07:00–22:00</th><th scope="colgroup" colspan="2">20:00–02:00</th></tr>
  <tr><th scope="col">Cape Town</th><th scope="col">Durban</th><th scope="col">Cape Town</th><th scope="col">Durban</th></tr></thead>
  <tbody>{"".join(html_rows)}</tbody></table>
  <p class="za-note">Each season pools its three calendar months across 2006–2025. Months with more valid hours carry proportionally more weight. <a href="seasonal-comparison.csv" download>Seasonal figures (CSV)</a></p>'''


def embed(page, name, block):
    start, end = f"<!-- BEGIN {name} -->", f"<!-- END {name} -->"
    if page.count(start) != 1 or page.count(end) != 1:
        raise ValueError(f"Expected one {name} block in index.html")
    before, rest = page.split(start)
    _, after = rest.split(end)
    return before + start + "\n" + block + "\n" + end + after


def main():
    with (HERE / "monthly.csv").open(encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream))
    data = {(int(r["calendar_month"]), r["local_time_window"], r["city"]): r for r in records}
    if len(records) != 48 or len(data) != 48:
        raise ValueError("Expected 12 months × 2 time windows × 2 cities")
    path = HERE / "index.html"
    export_december_svg(data)
    page = embed(path.read_text(encoding="utf-8"), "DECEMBER CHART", december_chart(data))
    path.write_text(embed(page, "SEASONS TABLE", season_table(data)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
