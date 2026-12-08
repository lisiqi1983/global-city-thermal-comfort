"""Build the shared search and display names (Babel/CLDR and pycountry)."""
import csv
import json
import re
import unicodedata
from pathlib import Path

import pycountry
from babel import Locale
from i18n import DEFAULT_LOCALE, LOCALES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LANGUAGES = {code: Locale.parse(code, sep="-") for code in LOCALES}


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
            countries[iso] = {code: row["country_or_area"] if code == DEFAULT_LOCALE else
                              lang.territories.get(alpha2, row["country_or_area"]) for code, lang in LANGUAGES.items()}
        local = names.get(key, {})
        alternate = local.get("local_name", "")
        seat = re.sub(r"^驻地城区[：:]\s*", "", local.get("seat_note", ""))
        translated = {DEFAULT_LOCALE: name}
        zone = row["timezone"]
        same_zone_city = folded(zone.split("/")[-1].replace("_", " ")) == folded(name)
        for code, lang in LANGUAGES.items():
            if code == DEFAULT_LOCALE:
                continue
            label = editorial.get(key, {}).get(code)
            if not label and code == "zh-Hans" and iso == "CHN":
                label = alternate
            if not label and same_zone_city:
                label = lang.time_zones.get(zone, {}).get("city")
            if label and label != name:
                translated[code] = label
        cities[key] = dict(names=translated)
        if alternate:
            cities[key]["local"] = alternate
        if seat:
            cities[key]["seats"] = {"zh-Hans": seat}
    provinces = {r["province"]: {code: r["province"] if code == DEFAULT_LOCALE else r.get(code, "")
                                  for code in LOCALES}
                 for r in read(HERE / "locales/provinces.tsv", "\t")}
    (HERE / "locales/places.json").write_text(json.dumps(dict(countries=countries, cities=cities, provinces=provinces),
        ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
