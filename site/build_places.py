"""Build the shared search and display names (Babel/CLDR and pycountry)."""
import csv
import json
import re
import unicodedata
from pathlib import Path

import pycountry
from babel import Locale

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LANGUAGES = [Locale.parse(name) for name in ("en", "es", "zh_Hans")]


def read(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def folded(value):
    return "".join(c for c in unicodedata.normalize("NFD", value.casefold()) if not unicodedata.combining(c))


def main():
    countries, cities = {}, {}
    roster = read(ROOT / "data" / "cities.csv")
    names = {row["city_id"]: row for row in read(ROOT / "figures/localization/city-names.tsv", "\t")}
    editorial = {row["city_id"]: row for row in read(HERE / "locales/city-labels.tsv", "\t")}
    for row in roster:
        iso, key, name = row["iso3"], row["city_id"], row["city"]
        alpha2 = pycountry.countries.get(alpha_3=iso).alpha_2
        if iso not in countries:
            countries[iso] = [row["country_or_area"], *(lang.territories[alpha2] for lang in LANGUAGES[1:])]
        local = names.get(key, {})
        alternate = local.get("local_name", "")
        seat = re.sub(r"^驻地城区[：:]\s*", "", local.get("seat_note", ""))
        translated = [name, name, name]
        zone = row["timezone"]
        if folded(zone.split("/")[-1].replace("_", " ")) == folded(name):
            for index in (1, 2):
                translated[index] = LANGUAGES[index].time_zones.get(zone, {}).get("city", name)
        if alternate and iso == "CHN":
            translated[2] = alternate
        if key in editorial:
            translated[1:] = [editorial[key]["es"] or translated[1], editorial[key]["zh-Hans"] or translated[2]]
        cities[key] = dict(names=translated, local=alternate, seat=seat)
    provinces = {r["province"]: [r["province"], r["es"], r["zh-Hans"]]
                 for r in read(HERE / "locales/provinces.tsv", "\t")}
    (HERE / "locales/places.json").write_text(json.dumps(dict(countries=countries, cities=cities, provinces=provinces),
        ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
