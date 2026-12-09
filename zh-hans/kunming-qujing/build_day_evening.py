"""Rebuild the day/evening extract, two in-page tables, and printable evening calendar."""
import csv
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
VERSION = "v1.4.7"
SOURCE = f"https://github.com/lisiqi1983/global-city-thermal-comfort/blob/{VERSION}/data/"
CITIES = {"530100": "昆明", "530300": "曲靖"}
DAY = "07:00–22:00"
LATE = "20:00–02:00"
PALETTE = ["#edf0e9", "#ceded0", "#9dc2a9", "#47745e", "#19513e"]
NAMES = "一月 二月 三月 四月 五月 六月 七月 八月 九月 十月 十一月 十二月".split()


def read_share():
    data = {}
    for filename, hours in [("calendar_rankings.csv", DAY), ("night_rankings.csv", LATE)]:
        with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
            for r in csv.DictReader(stream):
                city = r["city_id"]
                if city not in CITIES or (hours == LATE and not r["period"].startswith("month-")):
                    continue
                month = int(r["calendar_month"] if hours == DAY else r["start_month"])
                key = (hours, month, city)
                if key in data:
                    raise ValueError(f"Duplicate {key} in {filename}")
                data[key] = dict(city_id=city, city=CITIES[city], calendar_month=month,
                                 local_time_window=hours, valid_weighted_hours=r["valid_hours"],
                                 comfort_fraction=r["neutral_fraction"], cold_fraction=r["cold_fraction"],
                                 heat_fraction=r["heat_fraction"], data_version=VERSION, source_url=SOURCE+filename)
    expected = {(h, m, c) for h in (DAY, LATE) for m in range(1, 13) for c in CITIES}
    if set(data) != expected:
        raise ValueError("Expected both time windows for 12 months for each city")
    return data


def render(data):
    def share(window, month, city):
        return 100 * float(data[window, month, city]["comfort_fraction"])

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 470" width="820" height="470" role="img" aria-labelledby="title desc">',
           '<title id="title">昆明与曲靖每个月有多少晚间时段落在舒适区</title>',
           '<desc id="desc">北京时间20:00至次日02:00，2006–2025年，颜色越深，占比越高。所有格子均标出百分比。</desc>',
           '<rect width="820" height="470" fill="#faf8f2"/>',
           '<g font-family="system-ui, Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#1e3b2f">',
           '<text x="28" y="48" font-size="30" font-weight="700">昆明和曲靖的十二个月，晚上八点以后</text>',
           '<text x="30" y="83" font-size="18">北京时间 20:00–次日 02:00，舒适区时段占比（%）</text>']
    tables = []
    for i, start in enumerate((1, 7)):
        months = range(start, start+6)
        top = 111 + i*141
        heading = "".join(f'<th scope="col">{m}月</th>' for m in months)
        body = []
        for position, m in enumerate(months):
            svg.append(f'<text x="{153+position*112}" y="{top+16}" text-anchor="middle" font-size="18">{m}月</text>')
        for j, (city, name) in enumerate(CITIES.items()):
            y = top+24+j*42
            svg.append(f'<text x="30" y="{y+26}" font-size="19" font-weight="650">{name}</text>')
            cells = []
            for p, m in enumerate(months):
                value = share(LATE, m, city)
                shade = sum(value >= edge for edge in (25, 50, 75, 95))
                x = 100+p*112
                fg = "#ffffff" if shade >= 3 else "#18342a"
                svg.append(f'<rect x="{x}" y="{y}" width="106" height="37" fill="{PALETTE[shade]}"/>'
                           f'<text x="{x+53}" y="{y+25}" text-anchor="middle" fill="{fg}" font-size="20">{value:.1f}</text>')
                cells.append(f'<td class="heat-{shade}">{value:.1f}</td>')
            body.append(f'<tr><th scope="row">{name}</th>{"".join(cells)}</tr>')
        caption = "一至六月" if start == 1 else "七至十二月"
        tables.append(f'<table><caption>{caption}（%）</caption><thead><tr><th scope="col">城区</th>{heading}</tr></thead>'
                      f'<tbody>{"".join(body)}</tbody></table>')
    svg.extend(['<text x="30" y="402" font-size="16">2006–2025 年有效时段，按人口加权；舒适区为 UTCI 9–26 °C。</text>',
                '<text x="30" y="437" font-size="15">Siqi Li · Global City Thermal Comfort v1.4.7 · CC BY 4.0 · doi.org/10.5281/zenodo.24990309</text>',
                '</g></svg>'])
    (HERE / "evening-calendar.svg").write_text("\n".join(svg)+"\n", encoding="utf-8", newline="\n")
    gap = []
    for month in range(5, 10):
        d = share(DAY, month, "530300") - share(DAY, month, "530100")
        n = share(LATE, month, "530100") - share(LATE, month, "530300")
        gap.append(f'<tr><th scope="row">{NAMES[month-1]}</th><td>{d:.1f}</td><td>{n:.1f}</td></tr>')
    return {"NIGHT CALENDAR": "\n".join(tables), "WINDOW GAPS": "\n".join(gap)}


def build():
    data = read_share()
    with (HERE / "day-evening.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=next(iter(data.values())).keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data[h, m, c] for h in (DAY, LATE) for m in range(1, 13) for c in CITIES)
    html = (HERE/"index.html").read_text(encoding="utf-8")
    for name, fragment in render(data).items():
        begin, end = f"<!-- BEGIN {name} -->", f"<!-- END {name} -->"
        if html.count(begin)!=1 or html.count(end)!=1:
            raise ValueError(f"Missing unique {name} boundaries")
        before, tail = html.split(begin)
        _, after = tail.split(end)
        html = before+begin+"\n"+fragment+"\n"+end+after
    (HERE/"index.html").write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
