"""Build the Yunnan feature's ranking figure and CSV from the published annual ranking.

Use --png to export the same HTML figure as a 1200 × 630 share image. The export
requires Playwright, Chromium and a Simplified Chinese font (e.g. Noto Sans CJK SC).
"""
import argparse
import csv
import json
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from html import escape
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAGE = HERE / "index.html"
SHORT_NAMES = {
    "凉山彝族自治州": "凉山州", "大理白族自治州": "大理州", "楚雄彝族自治州": "楚雄州",
    "文山壮族苗族自治州": "文山州", "红河哈尼族彝族自治州": "红河州",
}


def top_ten():
    with (ROOT / "data/ranking.csv").open(encoding="utf-8-sig", newline="") as stream:
        records = [item for item in csv.DictReader(stream) if item["iso3"] == "CHN"]
    places = json.loads((ROOT / "site/locales/places.json").read_text(encoding="utf-8"))

    def score(item):
        return Decimal(item["comfort_score"])

    ordered = sorted(records, key=score, reverse=True)
    result = []
    for _, group in groupby(ordered, key=score):
        rank = len(result) + 1
        if rank > 10:
            break
        for row in group:
            city_id = row["city_id"]
            city = places["cities"][city_id]
            result.append({
                "mainland_rank": rank, "global_rank": int(row["rank"]), "city_id": city_id,
                "city_zh": city["names"]["zh-Hans"],
                "province_zh": places["provinces"][row["province"]]["zh-Hans"],
                "scored_area": row["climate_area"],
                "scored_area_zh": city.get("seats", {}).get("zh-Hans", city["names"]["zh-Hans"]),
                "comfort_score": row["comfort_score"],
            })
    return len(records), result


def figure(count, rows):
    scores = [Decimal(row["comfort_score"]) for row in rows]
    low = int(min(scores).to_integral_value(rounding=ROUND_FLOOR))
    high = max(low+1, int(max(scores).to_integral_value(rounding=ROUND_CEILING)))
    ticks = "".join(f"<span>{n}</span>" for n in range(low, high+1))
    entries = []
    for row, score in zip(rows, scores):
        name = row["city_zh"]
        label = escape(SHORT_NAMES.get(name, name.removesuffix("市")))
        seat = row["scored_area_zh"]
        short_seat = {"昆明市呈贡区": "呈贡", "曲靖市麒麟区": "麒麟", "大理市下关城区": "下关"}.get(seat, seat)
        seat_label = f'<small class="yn-seat">{escape(short_seat)}</small>' if seat != name else ""
        province = escape(row["province_zh"])
        region = ' class="yn-local"' if province == "云南" else ""
        fraction = (score - low) * 100 / (high - low)
        entries.append(f'<tr{region}><td>{row["mainland_rank"]}</td>'
                       f'<th scope="row" title="{escape(name)} · {escape(seat)}">{label}{seat_label}</th><td><span class="yn-province">{province}</span></td>'
                       f'<td aria-hidden="true" class="yn-mark-cell"><span class="yn-track"><i style="left:{fraction:.4f}%"></i></span></td>'
                       f'<td class="yn-score">{score:.2f}</td><td>{row["global_rank"]}</td></tr>')
    return f'''<figure class="yn-ranking" id="mainland-top-ten" aria-labelledby="top-ten-title">
  <figcaption><strong id="top-ten-title">中国内地全年户外体感舒适度前十名</strong>
    <span>2006–2025 年 · 当地 07:00–22:00 · 满分 100 分</span></figcaption>
  <table aria-labelledby="top-ten-title"><thead><tr><th scope="col">内地<br>名次</th><th scope="col">市州<br>参评城区</th><th scope="col">省份</th>
    <th scope="col" aria-hidden="true" class="yn-mark-cell"><span class="yn-ticks">{ticks}</span></th>
    <th scope="col">全年<br>得分</th><th scope="col">全球<br>名次</th></tr></thead>
    <tbody>{"".join(entries)}</tbody></table>
  <p class="yn-chart-note">横轴只显示 {low}–{high} 分，满分为 100 分。按未取整的全年综合分排序，内地共 {count} 个地区参评。</p>
  <p class="yn-chart-credit">Siqi Li · Global City Thermal Comfort · v1.4.7 · CC BY 4.0 · doi.org/10.5281/zenodo.24990309</p>
</figure>'''


def export_png(executable):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as engine, engine.chromium.launch(executable_path=executable) as browser:
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.goto(PAGE.as_uri())
        page.evaluate("""() => {
            const chart = document.querySelector('#mainland-top-ten');
            document.body.replaceChildren(chart);
            document.documentElement.classList.add('yn-export');
        }""")
        page.evaluate("document.fonts.ready")
        if not page.evaluate("document.querySelector('.yn-chart-credit').getBoundingClientRect().bottom <= 630"):
            raise ValueError("The credit line does not fit the share image")
        page.screenshot(path=HERE / "mainland-top-ten.png")


def build():
    count, rows = top_ten()
    with (HERE / "mainland-top-ten.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    start, end = "<!-- BEGIN MAINLAND TOP TEN -->", "<!-- END MAINLAND TOP TEN -->"
    source = PAGE.read_text(encoding="utf-8")
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Expected one mainland top-ten figure in the Yunnan story")
    before, tail = source.split(start)
    _, after = tail.split(end)
    PAGE.write_text(before + start + "\n" + figure(count, rows) + "\n" + end + after, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--png", action="store_true", help="also export the share image from the generated HTML")
    parser.add_argument("--chromium", help="optional path to an installed Chromium executable")
    args = parser.parse_args()
    build()
    if args.png:
        export_png(args.chromium)
