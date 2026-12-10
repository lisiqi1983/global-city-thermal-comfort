"""Build the monthly comparison in the Spanish three-capital feature."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

from build_pair_explorers import BEGIN, END, FRACTIONS, ROOT, read_window, render_trend


FEATURE = ROOT / "es" / "quito-bogota-lima"
IDS = ("2524", "3883", "1987")
CITIES = ("Quito", "Bogotá", "Lima")
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
SHORT_MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()
BANDS = ("Frío", "Confort", "Calor")
BAR_CLASSES = ("cold", "comfortable", "hot")
FIRST, SECOND = 2, 6


def number(value):
    return format(value, ".1f").replace(".", ",")


def percent(row, field):
    return number(Decimal(row[field]) * 100) + " %"


def change(first, second):
    delta = (Decimal(second["comfort_fraction"]) - Decimal(first["comfort_fraction"])) * 100
    sign = "" if abs(delta) < Decimal("0.05") else "−" if delta < 0 else "+"
    return sign + number(abs(delta))


def select(name, label, selected):
    options = "".join(f'<option value="{i}"{" selected" if i == selected else ""}>{month}</option>'
                      for i, month in enumerate(MONTHS, 1))
    return f'<label>{label}<select name="{name}">{options}</select></label>'


def compare_row(city, first, second):
    return (f'<tr><th scope="row">{city}</th><td>{percent(first, "comfort_fraction")}</td>'
            f'<td>{percent(second, "comfort_fraction")}</td><td>{change(first, second)}</td></tr>')


def breakdown(city, row):
    bars = "".join(f'<span class="px-{cls}" style="width:{100 * Decimal(row[field]):.5f}%"></span>'
                   for cls, field in zip(BAR_CLASSES, FRACTIONS))
    values = "".join(f'<div><dt><i class="px-swatch px-{cls}" aria-hidden="true"></i>{label}</dt>'
                     f'<dd>{percent(row, field)}</dd></div>' for cls, field, label in zip(BAR_CLASSES, FRACTIONS, BANDS))
    return f'<div class="px-card"><strong>{city}</strong><div class="px-strip" aria-hidden="true">{bars}</div><dl>{values}</dl></div>'


def build_table(rows):
    body = []
    for index, cities in enumerate(rows):
        for city, row in zip(CITIES, cities):
            cells = "".join(f'<td data-share="{row[field]}">{percent(row, field)}</td>' for field in FRACTIONS)
            body.append(f'<tr data-month="{index + 1}"><td>{MONTHS[index]}</td><th scope="row">{city}</th>{cells}</tr>')
    return ('<table class="andes-data"><caption>Porcentaje de horas evaluadas, de 07:00 a 22:00, hora local</caption>'
            '<thead><tr><th scope="col">Mes</th><th scope="col">Ciudad</th><th scope="col">Frío</th>'
            '<th scope="col">Confort</th><th scope="col">Calor</th></tr></thead><tbody>' +
            "".join(body) + '</tbody></table>')


def render(rows):
    trend = render_trend(rows, {"axis": "Porcentaje de horas en la zona de confort"}, CITIES, "day", False,
                         month_labels=SHORT_MONTHS, caption="Horas en la zona de confort en Quito, Bogotá y Lima, de enero a diciembre",
                         percent=" %")
    first, second = rows[FIRST - 1], rows[SECOND - 1]
    comparisons = "".join(compare_row(city, a, b) for city, a, b in zip(CITIES, first, second))
    cards = "".join(breakdown(city, row) for city, row in zip(CITIES, second))
    return f'''<div class="pair-explorer andes-explorer" id="comparador">
  <div class="px-legend" aria-label="Ciudades"><span class="px-city-a">Quito</span><span class="px-city-b">Bogotá</span><span class="px-city-c">Lima</span></div>
  {trend}
  <div class="px-controls" hidden>{select("desde", "Mes base", FIRST)}{select("hasta", "Mes comparado", SECOND)}</div>
  <div class="andes-readout" aria-live="polite" aria-atomic="true">
    <table class="andes-changes"><caption>Porcentaje de horas en la zona de confort: <span data-period>de febrero a junio</span></caption>
      <thead><tr><th scope="col">Ciudad</th><th scope="col" data-first>febrero</th><th scope="col" data-second>junio</th><th scope="col">Cambio <small>(puntos porcentuales)</small></th></tr></thead>
      <tbody>{comparisons}</tbody>
    </table>
    <p class="andes-note">El cambio se calcula restando el mes base al mes comparado, antes de redondear.</p>
    <p class="px-selected">Distribución de las horas en <span data-end-name>junio</span></p><div class="px-cards">{cards}</div>
  </div>
  <details class="px-table"><summary>Ver los doce meses en una tabla</summary>{build_table(rows)}</details>
  <a class="px-download" href="meses-y-estres.csv" download>Descargar los datos de frío, confort y calor (CSV)</a>
</div>'''


def verify_original(rows):
    # This resource is already linked by editors. Check that its original percentages still agree.
    with (FEATURE / "datos-mensuales.csv").open(encoding="utf-8-sig", newline="") as source:
        old = list(csv.DictReader(source))
    indexed = {(int(r["calendar_month"]), r["city_id"]): Decimal(r["no_stress_percent"]) for r in old}
    if len(old) != 36 or len(indexed) != 36:
        raise ValueError("Expected 36 distinct records in the original feature CSV")
    for month, cities in enumerate(rows, 1):
        for row in cities:
            previous = indexed[month, row["city_id"]]
            if abs(100 * Decimal(row["comfort_fraction"]) - previous) > Decimal("0.000000006"):
                raise ValueError(f"Published percentages disagree for {row['city']}, month {month}")


def build(fragment_dir=None):
    rows = read_window("day", IDS)
    verify_original(rows)
    with (FEATURE / "meses-y-estres.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0][0].keys(), lineterminator="\n")
        writer.writeheader()
        for cities in rows:
            writer.writerows(cities)
    fragment = render(rows)
    if fragment_dir:
        fragment_dir.mkdir(parents=True, exist_ok=True)
        (fragment_dir / "quito-bogota-lima_embed.html").write_text(fragment + "\n", encoding="utf-8", newline="\n")
        return
    page = FEATURE / "index.html"
    html = page.read_text(encoding="utf-8")
    if html.count(BEGIN) != 1 or html.count(END) != 1:
        raise ValueError(f"Missing unique explorer boundaries in {page}")
    before, inner = html.split(BEGIN)
    _, after = inner.split(END)
    page.write_text(before + BEGIN + "\n" + fragment + "\n" + END + after, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fragments", type=Path, help="write a standalone fragment instead of updating the feature")
    build(parser.parse_args().fragments)
