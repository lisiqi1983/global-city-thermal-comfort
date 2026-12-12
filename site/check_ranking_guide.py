"""Check the six annual ranking comparisons against the source CSVs in Chromium."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright

from build_pages import ROOT
from check_outdoor_site import Quiet, read_rows
from i18n import LOCALES


KUNMING = "530100"
SHANGHAI = "310000"
SOURCES = {
    "original": ("ranking.csv", "rank", "comfort_score"),
    "li13": ("li13/v1/ranking.csv", "rank", "comfort_score"),
    "travel": ("outdoor/annual.csv", "rank_travel", "travel_activity_shower"),
    "comfort-travel": ("outdoor/comfort/annual.csv", "rank_travel", "travel"),
    "relocation": ("outdoor/annual.csv", "rank_relocation", "relocation"),
    "comfort-relocation": ("outdoor/comfort/annual.csv", "rank_relocation", "relocation"),
}


def references():
    city_ids = {r["city_id"] for r in read_rows(ROOT / "data/cities.csv")}
    assert len(city_ids) == 689
    data = {}
    for key, (source, rank, score) in SOURCES.items():
        rows = read_rows(ROOT / "data" / source)
        assert len(rows) == len(city_ids) and {r["city_id"] for r in rows} == city_ids, key
        data[key] = {r["city_id"]: (r[rank], float(r[score])) for r in rows}
    return city_ids, data


def format_score(page, score):
    return page.evaluate("""value => new Intl.NumberFormat(document.documentElement.lang,
        {minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false}).format(value)""", score)


def check_city(page, home, city, data):
    guide = page.locator("#ranking-guide")
    expect(guide).to_be_visible()
    expect(guide.locator("#guide-city")).to_have_value(city)
    expect(guide.locator("[data-guide-key]")).to_have_count(len(SOURCES))
    links = {}
    for key, records in data.items():
        row = guide.locator(f'[data-guide-key="{key}"]')
        rank, score = records[city]
        assert int(rank) == 1 + sum(value > score for _, value in records.values())
        expect(row.locator(".guide-rank")).to_have_text(rank)
        expect(row.locator(".guide-score")).to_have_text(format_score(page, score))
        link = row.locator("a.guide-open")
        expect(link).to_be_visible()
        links[key] = link.evaluate("a => a.href")
        target = urlsplit(links[key])
        route = {"original": "./", "li13": "li-13/"}.get(key, "outdoor.html")
        assert target._replace(query="", fragment="").geturl() == urljoin(home, route), links[key]
        assert target.fragment == f"city-{city}", links[key]
        if route == "outdoor.html":
            query = parse_qs(target.query)
            assert query.get("profile", ["travel"]) == [key], links[key]
            assert query.get("month", ["0"]) == ["0"], links[key]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    assert guide.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url
    return links


def check_pair(page, home, data):
    guide = page.locator("#ranking-guide")
    expect(guide.locator("#guide-city")).to_have_value(SHANGHAI)
    expect(guide.locator("#guide-city2")).to_have_value(KUNMING)
    expect(guide.locator(".guide-comparison")).to_have_count(12)
    assert parse_qs(urlsplit(page.url).query) == {"city": [SHANGHAI], "city2": [KUNMING]}, page.url
    assert urlsplit(page.url).fragment == "ranking-guide", page.url
    for key, records in data.items():
        row = guide.locator(f'[data-guide-key="{key}"]')
        for city in (SHANGHAI, KUNMING):
            rank, score = records[city]
            link = row.locator(f'a.guide-comparison[data-city="{city}"]')
            expect(link).to_be_visible()
            expect(link.locator("strong")).to_have_text(rank)
            expect(link.locator("span[data-label]")).to_have_text(format_score(page, score))
            path = {"original": "./", "li13": "li-13/"}.get(key, "outdoor.html?profile=" + key)
            assert link.evaluate("a => a.href") == urljoin(home, path) + "#city-" + city
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    assert guide.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url


def check_destinations(page, lang, links):
    """Resolve all six links and check where the selected city actually opens."""
    for key, url in links.items():
        page.goto(url)
        expect(page.locator("html")).to_have_attribute("lang", lang)
        if key in ("original", "li13"):
            expect(page.locator("body")).to_have_attribute("data-annual-method", key)
            expect(page.locator("dialog[open] .annual-pair")).to_be_visible()
        else:
            mode = "comfort" if key.startswith("comfort-") else "windows"
            expect(page.locator(f'#out-mode [data-mode="{mode}"]')).to_have_attribute("aria-pressed", "true")
            expect(page.locator('.annual-purposes a[aria-current="page"]')).to_have_attribute(
                "data-annual-switch", "relocation" if key.endswith("relocation") else "outdoor")
            expect(page.locator(f"#out-details-{KUNMING}")).to_be_visible()
        assert urlsplit(page.url).fragment == f"city-{KUNMING}", page.url
        back = page.locator("dialog[open] .guide-link, .out-detail-content .guide-link")
        expect(back).to_be_visible()
        target = urlsplit(back.evaluate("a => a.href"))
        assert target.path == urlsplit(url).path.split("li-13/")[0].removesuffix("outdoor.html") + "method.html"
        assert target.fragment == "ranking-guide" and parse_qs(target.query)["city"] == [KUNMING]


def check(browser, base):
    city_ids, data = references()
    errors = []
    with browser.new_context() as context:
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        languages = list(LOCALES)
        for lang, other in zip(languages, languages[1:] + languages[:1]):
            home = base + LOCALES[lang]["path"]
            page.set_viewport_size({"width": 1280, "height": 900})
            page.goto(home + f"method.html?city={KUNMING}#ranking-guide")
            expect(page.locator("html")).to_have_attribute("lang", lang)
            links = check_city(page, home, KUNMING, data)
            picker = page.locator("#guide-city")
            options = picker.evaluate("el => [...el.options].filter(o => o.value).map(o => o.value)")
            assert len(options) == len(city_ids) and set(options) == city_ids, lang
            packed = page.locator("#guide-data").evaluate("el => JSON.parse(el.textContent).cities")
            assert set(packed) == city_ids
            for cid, (name, aliases, values) in packed.items():
                assert name and aliases
                for key, (rank, score) in zip(SOURCES, values, strict=True):
                    source_rank, source_score = data[key][cid]
                    assert rank == int(source_rank) and abs(score-source_score) < 1e-8, (key, cid)
            page.locator("#guide-query").fill("Qujing")
            check_city(page, home, "530300", data)
            page.locator("#guide-query").fill("no-match-99999")
            expect(page.locator("#guide-empty")).to_be_visible()
            expect(page.locator("#guide-table")).to_be_hidden()
            page.locator("#guide-query").fill("")
            for width, city in [(390, "2295"), (320, SHANGHAI)]:
                page.set_viewport_size({"width": width, "height": 820})
                picker.select_option(city)
                check_city(page, home, city, data)
            page.goto(home + "method.html?choose=1#ranking-guide")
            expect(picker).to_have_value("")
            expect(page.locator("#guide-table")).to_be_hidden()
            page.locator("#guide-query").fill("Shanghai 310000")
            check_city(page, home, SHANGHAI, data)
            page.locator("#guide-add").click()
            expect(page.locator("#guide-city2")).to_have_value("")
            page.locator("#guide-query2").fill(SHANGHAI)
            expect(page.locator("#guide-empty2")).to_be_visible()
            check_city(page, home, SHANGHAI, data)
            page.locator("#guide-query2").fill("云南 昆明")
            check_pair(page, home, data)
            page.locator("#guide-copy").click()
            page.reload()
            for width in [390, 768, 1280, 320]:
                page.set_viewport_size({"width": width, "height": 820})
                check_pair(page, home, data)
            page.locator(".language-menu summary").click()
            page.locator(f'[data-language="{other}"]').click()
            expect(page.locator("html")).to_have_attribute("lang", other)
            check_pair(page, base + LOCALES[other]["path"], data)
            page.locator("#guide-remove").click()
            assert "city2" not in parse_qs(urlsplit(page.url).query)
            check_city(page, base + LOCALES[other]["path"], SHANGHAI, data)
            assert parse_qs(urlsplit(page.url).query).get("city") == [SHANGHAI], page.url
            assert urlsplit(page.url).fragment == "ranking-guide", page.url
            check_destinations(page, lang, links)
            print(lang, "verified 689 cities, single and paired comparisons at 320/390/768/1280px")
        assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Optional installed Chromium channel")
    parser.add_argument("--url", help="Optional deployed site root")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as runtime, runtime.chromium.launch(channel=args.channel) as browser:
                check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/")
        finally:
            server.shutdown()
