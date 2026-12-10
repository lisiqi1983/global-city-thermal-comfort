"""Rebuild the monthly CSVs and in-page charts for the two city features."""
import argparse
import calendar
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BEGIN = "<!-- BEGIN MONTHLY EXPLORER -->"
END = "<!-- END MONTHLY EXPLORER -->"
VERSION = "v1.4.7"
SOURCE = f"https://github.com/lisiqi1983/global-city-thermal-comfort/blob/{VERSION}/data/"
WINDOWS = {"day": ("07:00–22:00", "calendar_rankings.csv"),
           "late": ("20:00–02:00", "night_rankings.csv")}
FRACTIONS = ("cold_fraction", "comfort_fraction", "heat_fraction")
CN_MONTHS = "一月 二月 三月 四月 五月 六月 七月 八月 九月 十月 十一月 十二月".split()


def read_window(window, ids):
    hours, filename = WINDOWS[window]
    result = {}
    with (ROOT / "data" / filename).open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            city = row["city_id"]
            if city not in ids:
                continue
            if window == "late" and not row["period"].startswith("month-"):
                continue
            month = int(row["start_month"] if window == "late" else row["calendar_month"])
            key = (month, city)
            if key in result:
                raise ValueError(f"Duplicate row in {filename}: {key}")
            data = dict(city_id=city, city=row["city"], calendar_month=month,
                        local_time_window=hours, valid_weighted_hours=row["valid_hours"],
                        cold_fraction=row["cold_fraction"], comfort_fraction=row["neutral_fraction"],
                        heat_fraction=row["heat_fraction"], data_version=VERSION, source_url=SOURCE + filename)
            values = [float(data[field]) for field in FRACTIONS]
            if not all(0 <= x <= 1 for x in values) or abs(sum(values) - 1) > 1e-6:
                raise ValueError(f"Invalid proportions in {filename}: {key}")
            result[key] = data
    return [[result[month, city] for city in ids] for month in range(1, 13)]


def pct(row, field):
    return f"{float(row[field]):.1%}"


def labels(zh):
    return {
        "months": CN_MONTHS if zh else list(calendar.month_name)[1:],
        "bands": ("偏冷", "舒适区", "偏热") if zh else ("Cold", "Comfort", "Hot"),
        "axis": "舒适区时段占比" if zh else "Hours in the comfort band",
        "month": "月份" if zh else "Month",
        "city": "城市" if zh else "City",
        "time": "当地时段" if zh else "Local time",
    }


def render_trend(rows, text, names, window, zh, *, month_labels=None, caption=None, percent="%"):
    hours = WINDOWS[window][0]
    linework = []
    for city in range(len(names)):
        cls = chr(ord("a") + city)
        coords = [f"{10 * i},{100 - 100 * float(pair[city]['comfort_fraction']):.3f}" for i, pair in enumerate(rows)]
        linework.append(f'<polyline class="px-line px-line-{cls}" points="{" ".join(coords)}"/>')
        marks = " ".join(f"M{coord}h.01" for coord in coords)
        linework.append(f'<path class="px-points px-points-{cls}" d="{marks}"/>')
    ticks = "".join(f'<span>{n}{percent}</span>' for n in (100, 75, 50, 25, 0))
    grid = "".join(f'<line class="px-gridline" x1="0" x2="110" y1="{n}" y2="{n}"/>' for n in (0, 25, 50, 75, 100))
    if month_labels is None:
        month_labels = [str(i) + "月" if zh else calendar.month_abbr[i] for i in range(1, 13)]
    months = "".join(f'<span><b>{i}</b><i>{label}</i></span>' for i, label in enumerate(month_labels, 1))
    if caption is None:
        caption = "和".join(names) + "一到十二月舒适区时段占比" if zh else f"Monthly share of hours in the comfort band in {names[0]} and {names[1]}"
    return f'''<figure class="px-trend" data-window="{window}">
  <figcaption>{text["axis"]} <span>· {hours}</span></figcaption>
  <div class="px-frame"><div class="px-y" aria-hidden="true">{ticks}</div><div class="px-plot">
    <svg viewBox="0 0 110 100" preserveAspectRatio="none" role="img" aria-label="{caption}, {hours}">
      {grid}<line class="px-marker" x1="0" x2="0" y1="0" y2="100" hidden/>
      {"".join(linework)}
    </svg><div class="px-x" aria-hidden="true">{months}</div>
  </div></div>
</figure>'''


def render_detail(rows, names, text):
    cards = []
    for name, row in zip(names, rows):
        numbers = [pct(row, field) for field in FRACTIONS]
        bars = "".join(f'<span class="px-{cls}" style="width:{values}"></span>'
                       for cls, values in zip(("cold", "comfortable", "hot"), numbers))
        data = "".join(f'<div><dt><i class="px-swatch px-{cls}" aria-hidden="true"></i>{name}</dt><dd>{value}</dd></div>'
                       for name, cls, value in zip(text["bands"], ("cold", "comfortable", "hot"), numbers))
        cards.append(f'<div class="px-card"><strong>{name}</strong><div class="px-strip" aria-hidden="true">{bars}</div><dl>{data}</dl></div>')
    return "".join(cards)


def render_table(rows, text, names, window):
    hours = WINDOWS[window][0]
    body = []
    for i, pair in enumerate(rows):
        for name, row in zip(names, pair):
            numbers = "".join(f"<td>{pct(row, field)}</td>" for field in FRACTIONS)
            body.append(f'<tr data-month="{i + 1}"><td>{text["months"][i]}</td><th scope="row">{name}</th>{numbers}</tr>')
    header = "".join(f'<th scope="col">{col}</th>' for col in (text["month"], text["city"], *text["bands"]))
    return f'<table data-window="{window}"><caption>{text["time"]} {hours}</caption><thead><tr>{header}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def render(all_rows, default, month, names, zh):
    text = labels(zh)
    options = "".join(f'<option value="{i}"{" selected" if i == month else ""}>{label}</option>'
                      for i, label in enumerate(text["months"], 1))
    window_control = ""
    if len(all_rows) > 1:
        choices = "".join(f'<option value="{w}"{" selected" if w == default else ""}>{WINDOWS[w][0]}</option>' for w in all_rows)
        window_control = f'<label>{text["time"]}<select data-px-window>{choices}</select></label>'
    figures = "\n".join(render_trend(rows, text, names, w, zh) for w, rows in all_rows.items())
    details = render_detail(all_rows[default][month - 1], names, text)
    tables = "\n".join(render_table(rows, text, names, w) for w, rows in all_rows.items())
    head = f'{text["months"][month - 1]} · {WINDOWS[default][0]}'
    return f'''<div class="pair-explorer" id="monthly-comparison" data-default-window="{default}">
  <div class="px-controls" hidden>{window_control}<label>{text["month"]}<select data-px-month>{options}</select></label></div>
  <div class="px-legend" aria-label="{'城市图例' if zh else 'City lines'}"><span class="px-city-a">{names[0]}</span><span class="px-city-b">{names[1]}</span></div>
  {figures}
  <div class="px-readout" aria-live="polite" aria-atomic="true"><p class="px-selected">{head}</p><div class="px-cards">{details}</div></div>
  <details class="px-table"><summary>{'查看全年逐月数据' if zh else 'View all monthly figures'}</summary>{tables}</details>
  <a class="px-download" href="monthly.csv" download>{'下载逐月数据（CSV）' if zh else 'Download monthly figures (CSV)'}</a>
</div>'''


def build(slug, ids, names, default, month, zh, output):
    folder = ROOT / slug
    all_rows = {w: read_window(w, ids) for w in (("day",) if zh else ("day", "late"))}
    with (folder / "monthly.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=all_rows["day"][0][0].keys(), lineterminator="\n")
        writer.writeheader()
        for rows in all_rows.values():
            for pair in rows:
                writer.writerows(pair)
    fragment = render(all_rows, default, month, names, zh)
    if output:
        output.mkdir(parents=True, exist_ok=True)
        (output / (folder.name + "_embed.html")).write_text(fragment + "\n", encoding="utf-8", newline="\n")
    else:
        page = folder / "index.html"
        html = page.read_text(encoding="utf-8")
        if html.count(BEGIN) != 1 or html.count(END) != 1:
            raise ValueError(f"Missing unique explorer boundaries in {page}")
        before, inside = html.split(BEGIN)
        _, after = inside.split(END)
        page.write_text(before + BEGIN + "\n" + fragment + "\n" + END + after, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fragments", type=Path, help="write standalone HTML fragments here instead of updating the articles")
    output = parser.parse_args().fragments
    build("cape-town-durban", ("413", "5227"), ("Cape Town", "Durban"), "late", 12, False, output)
    build("zh-hans/kunming-qujing", ("530100", "530300"), ("昆明", "曲靖"), "day", 1, True, output)
