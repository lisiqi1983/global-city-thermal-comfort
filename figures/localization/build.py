"""Render the local-language editions with Chromium, CLDR territory names and native shaping."""

import argparse
import csv
import math
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pycountry
from babel import Locale
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "figures" / "local"
VERSION = "v1.1.2"
RELEASE = "https://github.com/lisiqi1983/global-city-thermal-comfort"
TERRITORY_NAMES = {
    "CHN": "中国内地", "HKG": "中國香港", "MAC": "中國澳門", "TWN": "臺灣",
    "PRK": "조선민주주의인민공화국", "KOR": "대한민국", "HTI": "Ayiti",
}


def read(path, delimiter=","):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src, delimiter=delimiter))


def keyed(filename, column):
    entries = read(HERE / filename, "\t")
    lookup = {r[column]: r for r in entries}
    if len(lookup) != len(entries):
        raise ValueError(f"Duplicate key in {filename}")
    return lookup


def prepare():
    groups = defaultdict(list)
    for row in read(ROOT / "data" / "ranking.csv"):
        groups[row["iso3"]].append(row)
    editions = keyed("editions.tsv", "iso3")
    labels = keyed("labels.tsv", "key")
    names = keyed("city-names.tsv", "city_id")
    assert set(editions) == set(groups)
    assert set(labels) == {x["language"] for x in editions.values()}
    used = set()
    for code, group in sorted(groups.items(), key=lambda item: item[1][0]["country_or_area"]):
        language = editions[code]["language"]
        iso2 = pycountry.countries.get(alpha_3=code).alpha_2
        locale = Locale.parse(language.replace("-", "_")+"_"+iso2)
        country = TERRITORY_NAMES.get(code) or locale.territories[iso2]
        language_name = {"AFG":"Dari (Persian)", "CHN":"Chinese (Simplified)",
                         "HKG":"Chinese (Traditional)", "MAC":"Chinese (Traditional)",
                         "TWN":"Chinese (Traditional)", "SGP":"Chinese (Simplified)"}.get(
                             code, locale.get_language_name("en"))
        rows = []
        previous = None
        for pos, src in enumerate(sorted(group, key=lambda r:int(r["rank"])), 1):
            ident = src["city_id"]
            score = Decimal(src["comfort_score"])
            if score != previous:
                local_rank = pos
            previous = score
            translation = names.get(ident)
            name, sub, seat = src["city"], "", False
            if translation:
                assert translation["release_name"] == src["city"]
                used.add(ident)
                name = translation["local_name"]
                seat_note = translation["seat_note"]
                seat = bool(seat_note)
                sub = seat_note or (src["city"] if name != src["city"] else "")
            rows.append(dict(id=ident, name=name, sub=sub, seat=seat, score=float(score),
                             local=local_rank, world=int(src["rank"])))
        spec = dict(locale=language+"-"+iso2, rtl=locale.character_order=="right-to-left",
                    labels=labels[language], country=country, china=code=="CHN",
                    total=len(rows), version=VERSION, rows=rows)
        yield code, group[0]["country_or_area"], language, language_name, spec
    assert used == set(names)


def render(page, spec, rows, path, part=0, count=0):
    columns = min(4, math.ceil(len(rows)/80)) if not part else 1
    page.set_viewport_size({"width": 1180*columns, "height": 320})
    page.evaluate("data => render(data)", dict(spec, rows=rows, columns=columns, page=part, pages=count))
    page.evaluate("document.fonts.ready")
    visible = page.locator(".row").evaluate_all(
        """rs => rs.map(r=>[r.dataset.id,r.querySelector('.name').innerText,
                           r.querySelector('.rank').innerText,r.querySelector('.world').innerText,
                           r.querySelector('.value').innerText])""")
    canonical = page.evaluate("""({locale,rows})=>{
      const int=new Intl.NumberFormat(locale);
      const num=new Intl.NumberFormat(locale,{minimumFractionDigits:2,maximumFractionDigits:2});
      return rows.map(r=>[r.id,r.name,int.format(r.local),int.format(r.world),num.format(r.score)]);
    }""", {"locale":spec["locale"],"rows":rows})
    assert visible == canonical and page.evaluate("document.documentElement.scrollWidth === innerWidth")
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path), full_page=True, animations="disabled")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="Optional path to a local Chromium or Chrome executable.")
    args = parser.parse_args()
    index = [
        "# Local-language city rankings", "",
        "One publication language for each of the 128 countries and areas in the study. "
        "Each image shows local rank, global rank and the score out of 100. Higher scores indicate greater comfort.", "",
        "[Download all local editions (ZIP)]("+RELEASE+"/releases/download/"+VERSION+"/local-language-city-charts.zip) · "
        "[English global and country charts](../rankings/README.md) · [Scores](../../data/ranking.csv) · [Method](../../METHODS.md)", "",
        "The language selection is editorial. Multilingual places can have other publication languages. "
        "English remains available for every entry. Local spellings refer to the same city IDs as the source CSV. "
        "The smaller name, where shown, is the release spelling or the mainland Chinese government seat.", "",
        "| Country or area | Language | Entries | Complete chart | Local rank pages |",
        "| --- | --- | ---: | --- | --- |",
    ]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=args.chromium)
        page = browser.new_page(device_scale_factor=1)
        page.set_content((HERE/"chart.html").read_text(encoding="utf-8"))
        for code, country, language, name, spec in prepare():
            rows = spec["rows"]
            folder = OUT / code.lower()
            full = folder/(language+".png")
            render(page, spec, rows, full)
            links = []
            if len(rows)>40:
                count = math.ceil(len(rows)/40)
                for i in range(count):
                    sub = rows[40*i:40*(i+1)]
                    path = folder/f"{language}-{i+1:02}.png"
                    render(page, spec, sub, path, i+1, count)
                    links.append(f"[{sub[0]['local']}–{sub[-1]['local']}]({path.relative_to(OUT).as_posix()})")
            index.append(f"| {country} | {name} | {len(rows)} | [PNG]({full.relative_to(OUT).as_posix()}) | "
                         + (" · ".join(links) or "—") + " |")
        browser.close()
    index.extend(["", "Territory display names and number conventions are based on "
                  "[Unicode CLDR](https://cldr.unicode.org/), with editorial display choices where specified. "
                  "Simplified and Traditional Chinese are separate editions. See the [source register](../../SOURCES.md) "
                  "and [licence](../../LICENSE-DATA.md) when reusing these charts.",
                  "", "To rebuild the PNGs, install Babel, pycountry and Playwright, install Chromium and fonts "
                  "supporting the relevant writing systems, then run `python figures/localization/build.py`.", ""])
    (OUT/"README.md").write_text("\n".join(index), encoding="utf-8")


if __name__ == "__main__":
    main()
