"""Rebuild the three-city range chart, summary CSV and selected-month table."""
import csv
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
CITIES = (("2524", "Quito", "#18546f"), ("3883", "Bogotá", "#824a70"), ("1987", "Lima", "#98600d"))


def spanish(value):
    return f"{value:.1f}".replace(".", ",")


def shares_by_city():
    result = {city: {} for city, _, _ in CITIES}
    with (ROOT / "data/calendar_rankings.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["city_id"] in result:
                monthly = result[row["city_id"]]
                month = int(row["calendar_month"])
                if month in monthly:
                    raise ValueError(f"Duplicate month for {row['city']}")
                monthly[month] = float(row["neutral_fraction"]) * 100
    with (HERE / "datos-mensuales.csv").open(encoding="utf-8-sig", newline="") as stream:
        legacy = list(csv.DictReader(stream))
    legacy_keys = {(r["city_id"], int(r["calendar_month"])) for r in legacy}
    if len(legacy) != 36 or legacy_keys != {(c, m) for c in result for m in range(1, 13)}:
        raise ValueError("Expected the original 36 city-month observations")
    for row in legacy:
        v = result[row["city_id"]][int(row["calendar_month"])]
        if abs(v - float(row["no_stress_percent"])) > 1e-7:
            raise ValueError("The archived and current monthly tables disagree")
    return result


def build():
    series = shares_by_city()
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 530 214" role="img" aria-labelledby="title desc">',
           '<title id="title">Diferencia entre el mes con más horas de confort y el mes con menos</title>',
           '<desc id="desc">Amplitud en puntos porcentuales para Quito, Bogotá y Lima, entre las 07:00 y las 22:00, 2006–2025.</desc>',
           '<rect width="530" height="214" fill="#faf8f2"/>',
           '<g font-family="system-ui, sans-serif" fill="#243b34">']
    x0, step = 91, 7.65
    for value in range(0, 51, 10):
        x = x0 + value * step
        svg.append(f'<path d="M{x} 25v145" stroke="#d1d5c7"/><text x="{x}" y="195" text-anchor="middle" font-size="15">{value}</text>')
    with (HERE / "amplitudes.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("city", "min_month", "min_percent", "max_month", "max_percent", "range_percentage_points", "data_version"))
        for i,(city_id, name, color) in enumerate(CITIES):
            values = series[city_id]
            low, high = min(values, key=values.get), max(values, key=values.get)
            spread = values[high] - values[low]
            writer.writerow((name, low, f"{values[low]:.8f}", high, f"{values[high]:.8f}", f"{spread:.8f}", "v1.4.7"))
            y = 48 + i * 53
            svg.extend((f'<text x="4" y="{y + 6}" font-size="20">{name}</text>',
                        f'<rect x="{x0}" y="{y-8}" width="{step * spread:.3f}" height="16" fill="{color}"/>',
                        f'<text x="{x0 + step*spread + 7:.3f}" y="{y+6}" font-size="18" font-weight="600">{spanish(spread)}</text>'))
    svg.append('</g></svg>')
    (HERE / "variacion-mensual.svg").write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")
    body = []
    for month in (2, 6, 7, 9):
        shares = [series[key][month] for key, _, _ in CITIES]
        cells = "".join(f"<td>{spanish(v)} %</td>" for v in shares)
        body.append(f'<tr><th scope="row">{MONTHS[month-1].capitalize()}</th>{cells}<td>{spanish(max(shares)-min(shares))}</td></tr>')
    page = HERE / "index.html"
    start, end = "<!-- BEGIN SELECTED MONTHS -->", "<!-- END SELECTED MONTHS -->"
    html = page.read_text(encoding="utf-8")
    if html.count(start) != 1 or html.count(end) != 1:
        raise ValueError("Missing selected-month table boundaries")
    before, after = html.split(start)
    _, tail = after.split(end)
    page.write_text(before + start + "\n" + "\n".join(body) + "\n" + end + tail, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, help="also package the two figures and three CSV tables")
    args = parser.parse_args()
    build()
    if args.packages:
        args.packages.mkdir(parents=True, exist_ok=True)
        with ZipFile(args.packages / "quito-bogota-lima.zip", "w", compression=ZIP_DEFLATED) as out:
            for name in ("quito-bogota-lima.png", "datos-mensuales.csv", "variacion-mensual.svg",
                         "amplitudes.csv", "meses-y-estres.csv"):
                out.write(HERE / name, name)
            out.writestr("LEEME.txt", "Siqi Li · Global City Thermal Comfort (2006–2025).\n"
                         "https://lisiqi1983.github.io/global-city-thermal-comfort/es/quito-bogota-lima/\n"
                         "PNG y datos-mensuales.csv: edición v1.2.0. Nuevas tablas y SVG: datos v1.4.7.\n"
                         "https://doi.org/10.5281/zenodo.24990309\n"
                         "Gráficos originales y estadísticas derivadas: CC BY 4.0, "
                         "https://creativecommons.org/licenses/by/4.0/deed.es\n"
                         "Al reutilizar, cite la fuente, conserve la atribución e indique cualquier cambio.\n"
                         "Fuentes: https://github.com/lisiqi1983/global-city-thermal-comfort/blob/v1.4.7/SOURCES.md\n")
