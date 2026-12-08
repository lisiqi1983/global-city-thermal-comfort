"""Render the homepage's first ranking page directly from the published annual CSV."""
import csv
from collections import Counter
from html import escape

from babel import Locale
from babel.numbers import format_decimal
from bs4 import BeautifulSoup

from i18n import fallback_chain


def render(doc, root, lang, places, messages):
    with (root / "data/ranking.csv").open(encoding="utf-8", newline="") as source:
        rows = sorted(csv.DictReader(source), key=lambda r: int(r["rank"]))
    ties = Counter(row["rank"] for row in rows)
    locale = lang.replace("-", "_")
    def number(value, digits):
        return format_decimal(value, format="0." + "0" * digits, locale=locale, group_separator=False)

    def percentage(value):
        fraction = float(value)
        if 0 < fraction * 100 < .05:
            return "&lt;" + number(.1, 1) + "%"
        if 99.95 < fraction * 100 < 100:
            return "&gt;" + number(99.9, 1) + "%"
        return number(fraction * 100, 1) + "%"

    def label(names, fallback):
        return escape(next((names[code] for code in fallback_chain(lang) if names.get(code)), fallback))

    city_rows = []
    keys = [element.get_text() for element in doc.select(".exposure-key > span")]
    for row in rows[:20]:
        city_id = row["city_id"]
        city = label(places["cities"][city_id]["names"], row["city"])
        area = label(places["countries"][row["iso3"]], row["country_or_area"])
        meta = [area]
        if row["province"] and row["province"] != row["city"]:
            meta.append(label(places["provinces"].get(row["province"], {}), row["province"]))
        if row["climate_area"] and row["climate_area"] != row["city"]:
            meta.append(label(places["cities"][city_id].get("seats", {}), row["climate_area"]))
        fractions = [row[key] for key in ("cold_fraction", "neutral_fraction", "heat_fraction")]
        segments = []
        values = []
        for style, name, fraction in zip(("cold", "band", "hot"), keys, fractions):
            segments.append(f'<span class="{style}" style="flex-grow:{float(fraction)}"></span>')
            values.append(f'<span class="{style}"><span class="value-name">{escape(name)} </span>'
                          f'<span class="value-number">{percentage(fraction)}</span></span>')
        rank = ("=" if ties[row["rank"]] > 1 else "") + row["rank"]
        city_rows.append(f'<tr data-city-id="{city_id}"><td data-field="world"><span class="visual-value">{rank}</span></td>'
                         f'<td data-field="city"><a class="city-link" href="#city-{city_id}">{city}</a>'
                         f'<span class="place-meta">{" · ".join(meta)}</span></td>'
                         f'<td data-field="score"><span class="visual-value">{number(float(row["comfort_score"]), 2)}</span></td>'
                         f'<td data-field="exposure"><span class="exposure-bar" aria-hidden="true">{"".join(segments)}</span>'
                         f'<span class="exposure-values">{"".join(values)}</span></td></tr>')
    doc.select_one("#rows").append(BeautifulSoup("".join(city_rows), "html.parser"))
    plural = Locale.parse(locale).plural_form(len(rows))
    matching = messages.get("match." + plural, messages["match.other"])
    doc.select_one("#summary").string = matching.replace("{n}", str(len(rows))) + " · " + messages["worldwide"]
    doc.body["data-layout"] = "visual"
    for control in doc.select("#search,#country,#chart-country,.view-switch button"):
        control["disabled"] = ""
        control["data-hydrate"] = ""
