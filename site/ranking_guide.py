"""Publish one annual comparison per city from the three existing score tables."""
import csv
from collections import Counter
from functools import lru_cache
from pathlib import Path

from babel.numbers import format_decimal

from i18n import place_label

DATA = Path(__file__).resolve().parents[1] / "data"
EXAMPLE = "530100"
PAIR = "li13/v1/comparison.csv"
OPPORTUNITY = "outdoor/annual.csv"
COMFORT = "outdoor/comfort/annual.csv"
# Each row links to the precise worldwide, year-round settings it describes.
VIEWS = [
    ("original", "./", PAIR, "original_rank", "original_score", "thermal"),
    ("li13", "li-13/", PAIR, "li13_rank", "li13_score", "thermal"),
    ("travel", "outdoor.html?profile=travel", OPPORTUNITY, "rank_travel", "travel_activity_shower", "trip"),
    ("comfort-travel", "outdoor.html?profile=comfort-travel", COMFORT, "rank_travel", "travel", "trip"),
    ("relocation", "outdoor.html?profile=relocation", OPPORTUNITY, "rank_relocation", "relocation", "move"),
    ("comfort-relocation", "outdoor.html?profile=comfort-relocation", COMFORT, "rank_relocation", "relocation", "move"),
]


@lru_cache(maxsize=None)
def source(filename):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {row["city_id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"Repeated city in {filename}")
    return by_id


def city_comparisons():
    """Only the fields needed by the lazy city dialog, sourced from the public tables."""
    thermal, outdoor = source(PAIR), source(OPPORTUNITY)
    if thermal.keys() != outdoor.keys():
        raise ValueError("City comparison tables disagree")
    heat_fields = ("original_score", "original_rank", "original_country_rank",
                   "li13_score", "li13_rank", "li13_country_rank")
    outdoor_fields = ("travel_activity_shower", "rank_travel", "relocation", "rank_relocation")
    totals = {field: sum(bool(row[field]) for row in outdoor.values())
              for field in ("rank_travel", "rank_relocation")}
    rows = {cid: {**{k: row[k] for k in heat_fields}, **{k: outdoor[cid][k] for k in outdoor_fields}}
            for cid, row in thermal.items()}
    return {"rows": rows, "totals": totals}


def render_guide(doc, lang, places, translate):
    cities = source("cities.csv")
    for _, _, path, *_ in VIEWS:
        if source(path).keys() != cities.keys():
            raise ValueError(f"Different city set in {path}")

    labels = {}
    for cid, row in cities.items():
        entry = places["cities"][cid]
        city = place_label(entry["names"], lang, row["city"])
        region = place_label(places["countries"][row["iso3"]], lang, row["country_or_area"])
        if row["climate_area"] != row["city"]:
            area = place_label(entry.get("seats", {}), lang, row["climate_area"])
            if area.startswith(city) or area.endswith(", " + city):
                city = area
            else:
                city += " · " + area
        values = []
        for _, _, path, rank, score, _ in VIEWS:
            result = source(path)[cid]
            values.append([int(result[rank]), float(result[score])])
        # Keep guide search aligned with ranking search, without importing the city catalog.
        terms = [row["city"], row["iso3"], row["climate_area"], row["province"], row["country_or_area"],
                 *places["countries"][row["iso3"]].values(),
                 *places["provinces"].get(row["province"], {}).values(), *entry["names"].values(),
                 entry.get("local"), *entry.get("seats", {}).values()]
        labels[cid] = [city + " · " + region, " ".join(dict.fromkeys(filter(None, terms))), values]

    # Romanized names such as Suzhou can identify two cities in the same country.
    occurrences = Counter(label for label, _, _ in labels.values())
    for cid, item in labels.items():
        if occurrences[item[0]] > 1:
            province = cities[cid]["province"]
            qualifier = place_label(places["provinces"].get(province, {}), lang, province) or cid
            city, _, region = item[0].rpartition(" · ")
            item[0] = f"{city}, {qualifier} · {region}"

    def tag(name, text, **kwargs):
        item = doc.new_tag(name, **kwargs)
        item.string = text
        return item

    table = doc.select_one("#guide-results")
    for i, (key, url, _, _, _, factor) in enumerate(VIEWS):
        tr = doc.new_tag("tr", attrs={"data-guide-key": key})
        title = doc.new_tag("th", scope="row")
        suffix = key.replace("-", "_")
        title.append(tag("a", translate("guide.name." + suffix), href=url + "#city-" + EXAMPLE,
                         attrs={"class": "guide-open"}))
        tr.append(title)
        tr.append(tag("td", translate("guide.rule." + suffix), attrs={"class": "guide-rule"}))
        tr.append(tag("td", translate("guide." + factor), attrs={"class": "guide-factor"}))
        rank, score = labels[EXAMPLE][2][i]
        for field, text in [("score", format_decimal(score, format="0.00", locale=lang.replace("-", "_"))),
                            ("rank", str(rank))]:
            tr.append(tag("td", text, attrs={"class": "guide-" + field,
                                             "data-label": translate("guide." + field)}))
        table.append(tr)
    doc.select_one("#guide-current").string = labels[EXAMPLE][0]
    return {"initial": EXAMPLE, "cities": labels}
