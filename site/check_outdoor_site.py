"""Compare the trilingual outdoor interface with its CSVs in Chromium."""
import argparse
import csv
import gzip
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from build_pages import ROOT
from i18n import LOCALES


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_changes(row, base_key, thermal, outdoor, score, air=None):
    """Check signed score changes against CSV stages, including air-quality gains."""
    title = row.evaluate("(_, n) => tr('scorePrecision', {score: decimal(n, 6)})", score)
    expect(row.locator(".out-score")).to_have_attribute("title", title)
    blend = 0.8 * outdoor + 0.2 * air if air is not None else outdoor
    expected = {base_key: thermal, "rain": outdoor - thermal}
    if air is not None:
        expected["pollution"] = blend - outdoor
    expected["height"] = score - blend
    parts = row.locator(".out-changes > div")
    expect(parts).to_have_count(len(expected))
    values = parts.evaluate_all("""els => els.map(el => [
        el.dataset.change, el.querySelector("dd").textContent.replace(",", ".")
    ])""")
    assert [key for key, value in values] == list(expected), values
    for key, value in values:
        assert len(value.partition(".")[2]) == 2, values
        assert abs(float(value) - expected[key]) <= 0.005001, (values, expected)
        if key != base_key and float(value) > 0:
            assert value.startswith("+"), values
    assert abs(sum(float(value) for _, value in values) - score) <= len(values) * 0.005001, values


def check_slices():
    """Compare every value in the browser files with the canonical CSVs."""
    def columns(name):
        path = ROOT / "site/outdoor-data" / (name + ".zbin")
        actual, values = json.loads(gzip.decompress(path.read_bytes()))
        assert actual == name and len(set(values["city_id"])) == len(values["city_id"]) == 689
        return values

    def compare(values, rows):
        assert set(values["city_id"]) == set(rows)
        for key, column in values.items():
            for city, actual in zip(values["city_id"], column, strict=True):
                expected = rows[city][key]
                if key not in ("city_id", "iso3", "country_or_area", "province", "city", "climate_area"):
                    expected = float(expected) if expected else None
                assert actual == expected, (key, city, actual, expected)

    source = ROOT / "data"
    combined = {row["city_id"]: row for row in read_rows(source / "cities.csv")}
    for row in read_rows(source / "li13/v1/comparison.csv"):
        for key in ["li13_score", "original_score"]:
            combined[row["city_id"]][key] = row[key]
    for mode, folder in [("windows", "outdoor"), ("comfort", "outdoor/comfort")]:
        annual = {row["city_id"]: row for row in read_rows(source / folder / "annual.csv")}
        compare(columns(mode + "/annual"), annual)
        for city, row in annual.items():
            combined[city].update({("comfort_" if mode == "comfort" else "") + k: v for k, v in row.items()})
        months = {}
        for row in read_rows(source / folder / "monthly.csv"):
            months.setdefault(int(row["month"]), {})[row["city_id"]] = row
        for month in range(1, 13):
            compare(columns(f"{mode}/{month:02d}"), months[month])
    compare(columns("common"), combined)


def check(browser, base, source, intercept):
    if not intercept:
        check_slices()
    annual = read_rows(source / "annual.csv")
    months = read_rows(source / "monthly.csv")
    city_id = "530300"
    default = next(row for row in annual if row["city_id"] == city_id)
    july = next(row for row in months if row["city_id"] == city_id and row["month"] == "7")
    errors = []
    with browser.new_context() as context:
        if intercept:
            context.add_init_script("window.DecompressionStream = undefined")
            context.route("**/data/outdoor/*.csv", lambda route: route.fulfill(
                path=source / urlsplit(route.request.url).path.rsplit("/", 1)[-1], content_type="text/csv;charset=utf-8"))
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        for lang, config in LOCALES.items():
            page.set_viewport_size({"width": 390, "height": 844})
            home = base + config["path"]
            page.goto(home + "?q=Qujing&country=CHN&layout=data")
            switch = page.locator('[data-annual-switch="outdoor"]')
            expect(switch).to_be_visible()
            switch.click()
            expected = {"q":["Qujing"], "country":["CHN"], "layout":["data"]}
            assert parse_qs(urlsplit(page.url).query) == expected, page.url
            expect(page.locator(".sections-nav a")).to_have_count(6)
            expect(page.locator('[data-annual-switch="outdoor"]')).to_have_attribute("aria-current","page")
            expect(page.locator("#rows tr[data-city-id]")).to_have_count(1)
            row = page.locator('#rows tr[data-city-id="'+city_id+'"]')
            expect(row.locator("td").first).to_have_text(default["rank_travel"])
            expect(row.locator("td[data-field][data-label]")).to_have_count(6)
            expect(page.locator("#summary")).to_have_attribute("aria-busy","false")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
            page.locator("#month").select_option("7")
            for time in ("activity","daylight"):
                page.locator("#time").select_option(time)
                for rain in ("dry", "shower", "light"):
                    page.locator("#rain").select_option(rain)
                    key = "travel_"+time+"_"+rain
                    expected_score = page.evaluate("n=>decimal(n,2)", float(july[key]))
                    expect(row.locator(".out-score")).to_have_text(expected_score)
                    rank = 1 + sum(float(item[key]) > float(july[key]) for item in months if item["month"]=="7" and item[key])
                    expect(row.locator("td").first).to_have_text(str(rank))
                    check_changes(row, "windowBase", float(july["outdoor_thermal_" + time]),
                                  float(july["outdoor_" + time + "_" + rain]), float(july[key]))
            row.locator("button").click()
            expect(page.locator(".out-three>div")).to_have_count(3)
            assert page.url.endswith("#city-"+city_id)
            other = next(code for code in LOCALES if code != lang)
            page.locator(".language-menu summary").click()
            page.locator(f'[data-language="{other}"]').click()
            expect(page.locator("html")).to_have_attribute("lang",other)
            expect(page.locator(".out-three")).to_be_visible()
            expect(page.locator("#time")).to_have_value("daylight")
            expect(page.locator("#rain")).to_have_value("light")
            expect(page.locator("#month")).to_have_value("7")
            relocation = page.locator('a[data-annual-switch="relocation"]')
            assert parse_qs(urlsplit(relocation.get_attribute("href")).query) == {**expected, "profile": ["relocation"]}
            relocation.click()
            expect(relocation).to_have_attribute("aria-current", "page")
            expect(page.locator("#month")).to_be_hidden()
            expect(row.locator("td").first).to_have_text(default["rank_relocation"])
            expect(row.locator(".out-score")).to_have_text(page.evaluate("n=>decimal(n,2)", float(default["relocation"])))
            check_changes(row, "windowBase", float(default["outdoor_thermal_activity"]),
                          float(default["outdoor_activity_shower"]), float(default["relocation"]),
                          float(default["air_score"]))
            switch.click()
            expect(switch).to_have_attribute("aria-current", "page")
            expect(page.locator("#month")).to_have_value("7")
            expect(page.locator("#time")).to_have_value("daylight")
            expect(page.locator("#rain")).to_have_value("light")
            expect(row.locator(".out-score")).to_have_text(page.evaluate("n=>decimal(n,2)", float(july["travel_daylight_light"])))
            relocation.click()
            expect(row.locator("td").first).to_have_text(default["rank_relocation"])
            assert page.locator("#results a[download]").count() == 2
            row.locator("button").click()
            page.locator(".out-three a").first.click()
            expect(page.locator("dialog[open] .city-methods > div")).to_have_count(3)
            expect(page.locator("dialog[open] .city-methods > div").last.locator("dl div")).to_have_count(2)
            expect(page.locator("#country")).to_have_value("CHN")
            expect(page.locator("#search")).to_have_value("Qujing")
            page.locator("dialog[open] [data-compare-outdoor]").click()
            expect(page.locator(".out-three")).to_be_visible()
            expect(page.locator("#query")).to_have_value("Qujing")
            assert not {"month","profile","environment"} & set(parse_qs(urlsplit(page.url).query))
        # Keep the selected city for cross-ranking links, including multi-term queries.
        page.goto(base + "outdoor.html?profile=relocation")
        guide = page.locator(".intro .guide-link")
        first = page.locator("#rows tr[data-city-id]").first
        expect(first).to_be_in_viewport()
        for action in ("next", "prev"):
            page.locator("#" + action).click()
            expect(first).to_be_in_viewport()
        page.locator("#query").fill("Yunnan Kunming")
        kunming = next(item for item in annual if item["city_id"] == "530100")
        expect(page.locator("#rows tr[data-city-id]")).to_have_count(1)
        expect(first).to_have_attribute("data-city-id", kunming["city_id"])
        assert parse_qs(urlsplit(guide.get_attribute("href")).query) == {"city": [kunming["city_id"]]}
        check_changes(first, "windowBase", float(kunming["outdoor_thermal_activity"]),
                      float(kunming["outdoor_activity_shower"]), float(kunming["relocation"]),
                      float(kunming["air_score"]))
        page.locator("#query").fill("Yunnan")
        expect(page.locator("#rows tr[data-city-id]").nth(1)).to_be_visible()
        assert parse_qs(urlsplit(guide.get_attribute("href")).query) == {"choose": ["1"]}
        first.locator("button").click()
        assert parse_qs(urlsplit(guide.get_attribute("href")).query) == {"city": [first.get_attribute("data-city-id")]}
        # A missing score has no numeric rank; a searchable urban area remains visible.
        missing = next((r for r in annual if not r["relocation"]),None)
        if missing:
            page.goto(base+"outdoor.html?profile=relocation#city-"+missing["city_id"])
            expect(page.locator('#rows tr[data-city-id="'+missing["city_id"]+'"] td').first).to_have_text("—")
        missing_month = next((r for r in months if not r["rank_travel"]), None)
        if missing_month:
            page.goto(base+"outdoor.html?month="+missing_month["month"]+"#city-"+missing_month["city_id"])
            row = page.locator('#rows tr[data-city-id="'+missing_month["city_id"]+'"]')
            expect(row.locator("td").first).to_have_text("—")
            expect(row.locator(".out-score")).to_have_text("—")
            assert row.locator(".out-score").get_attribute("title") is None
            expect(page.locator("#out-details-"+missing_month["city_id"])).to_be_visible()
        assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--url", help="Optional deployed site root")
    parser.add_argument("--csv-dir", type=Path, help="Serve a local reference CSV pair during development")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as runtime, runtime.chromium.launch(channel=args.channel) as browser:
                url = (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/")+"/"
                check(browser, url, args.csv_dir or ROOT/"data/outdoor", bool(args.csv_dir))
        finally:
            server.shutdown()
    print("Verified all three languages, six travel scenarios, CSV scores and ranks, city details and filter-preserving switches.")
