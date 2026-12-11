"""Check the locale catalogs and generated routes. Optional browser coverage uses Playwright."""
import argparse
import csv
import json
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup

import i18n
from build_pages import ANNUAL_FILES, PAGES, PUBLIC, ROOT, route


def check_catalogs():
    # Exercise the negative case too: a translation dropping {n} must fail the build.
    with tempfile.TemporaryDirectory() as directory:
        fixture = Path(directory) / "invalid.tsv"
        with fixture.open("w", encoding="utf-8", newline="") as fp:
            writer = csv.writer(fp, delimiter="\t")
            writer.writerow(["key", *i18n.LOCALES])
            writer.writerow(["example", *["{n} cities" if code == "en" else "cities" for code in i18n.LOCALES]])
        try:
            i18n._table(fixture)
        except ValueError as error:
            assert "placeholder mismatch" in str(error), error
        else:
            raise AssertionError("Missing placeholder accepted")
    for code in i18n.LOCALES:
        assert i18n.fallback_chain(code)[-1] == "en"
        runtime = i18n.runtime_messages(code)
        assert all(key in runtime for key in ("match.other", "counts.other", "cityOpen"))
        details = json.loads((i18n.LOCALE_DIR / "city" / i18n.CITY_CATALOG_EDITION / f"{code}.json").read_text(encoding="utf-8"))
        assert details and details == i18n.city_messages(code)
        assert not any(k.startswith("city.") for k in runtime)


def check_pages():
    pages = 0
    for name in [*PAGES, "li13", "outdoor"]:
        alternates = {code: PUBLIC + entry["path"] + route(name) for code, entry in i18n.LOCALES.items()}
        alternates["x-default"] = alternates["en"]
        for code, config in i18n.LOCALES.items():
            sub = "li-13/index.html" if name == "li13" else ("custom/index.html" if name == "custom" else f"{name}.html")
            file = ROOT / config["path"] / sub
            source = file.read_text(encoding="utf-8")
            assert "{{msg:" not in source, file
            doc = BeautifulSoup(source, "html.parser")
            assert (doc.html["lang"], doc.html["dir"]) == (code, config["dir"]), file
            if name != "method":
                assert doc.html["data-city-catalog"] == f"site/locales/city/{i18n.CITY_CATALOG_EDITION}/{code}.json"
            assert doc.select_one('[rel="canonical"]')["href"] == alternates[code]
            assert {link["hreflang"]:link["href"] for link in doc.select('link[hreflang]')} == alternates
            assert doc.select_one('meta[property="og:locale"]')["content"] == config["og"]
            assert doc.select_one('meta[property="og:title"]')["content"] == doc.title.get_text()
            assert json.loads(doc.select_one("#locale-messages").string) == i18n.runtime_messages(code)
            links = {link["data-language"]:link for link in doc.select("a[data-language]")}
            assert set(links) == set(i18n.LOCALES)
            for target, link in links.items():
                assert link.get_text(strip=True) == i18n.LOCALES[target]["name"]
                assert link["lang"] == link["hreflang"] == target
                assert urljoin(alternates[code], link["href"]) == alternates[target]
            if name == "night":
                heading = i18n.page_label("night.heading", code)
                assert doc.h1.get_text(strip=True) == heading and heading in doc.title.get_text()
                assert doc.select_one('.intro a[href="method.html#night"]')
            if name == "method":
                assert doc.select_one('#night a[href="night.html"]')
                assert doc.select_one('#annual-methods a[href="li-13/"]')
            if name in ANNUAL_FILES:
                with (ROOT / ANNUAL_FILES[name]).open(encoding="utf-8", newline="") as fp:
                    expected = [row["city_id"] for row in list(csv.DictReader(fp))[:20]]
                assert [row["data-city-id"] for row in doc.select("#rows tr")] == expected
                assert doc.select_one(".annual-methods [aria-current]")["data-annual-switch"] == name
                assert doc.select_one(".hero-sublinks .custom-entry") is not None
            if name == "li13":
                assert doc.h1.get_text(strip=True) == i18n.page_label("li.title", code)
                assert doc.select_one('th[data-field="band"]').get_text(strip=True) == i18n.page_label("li.bandHours", code)
                assert doc.select_one('meta[property="og:image"]')["content"].endswith(code.lower()+"-li13.png")
            if name == "custom":
                assert doc.h1.get_text(strip=True) == i18n.page_label("custom.title", code)
                assert doc.select_one('th[data-field="band"]').get_text(strip=True) == i18n.page_label("custom.bandHours", code)
                assert doc.select_one('.sections-nav a[aria-current="page"]').get_text(strip=True) == i18n.page_label("nav.custom", code)
                assert doc.select_one("section.intro") is not None
                assert doc.select_one(".map-panel") is None
                assert doc.select_one(".annual-methods") is None
                assert doc.select_one("#custom-hero-years") is not None
                assert doc.select_one("#custom-controls") is not None
            pages += 1
    print(f"Verified {pages} localized pages, catalogs, canonical URLs and reciprocal language links.")


def check_switches(channel):
    from functools import partial
    from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
    from threading import Thread
    from playwright.sync_api import expect, sync_playwright

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=channel) as browser:
                page = browser.new_page(locale="zh-CN", timezone_id="America/Los_Angeles")
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                base = f"http://127.0.0.1:{server.server_port}/"
                page.goto(base)
                assert page.url == base and page.locator("html").get_attribute("lang") == "en"
                page.goto(base + "monthly.html?month=2&country=CHN&q=Chongqing&layout=data#results")
                city_id = None
                for code in ["en", *(lang for lang in i18n.LOCALES if lang != "en")]:
                    if code != "en":
                        page.locator(".language-menu summary").click()
                        page.locator(f'[data-language="{code}"]').click()
                    row = page.locator("#rows tr")
                    expect(row).to_have_count(1)
                    current_id = row.first.get_attribute("data-city-id")
                    if city_id is None:
                        city_id = current_id
                    assert city_id == current_id
                    expect(page.locator("html")).to_have_attribute("lang", code)
                    expect(page.locator("#month")).to_have_value("2")
                    expect(page.locator("#country")).to_have_value("CHN")
                    expect(page.locator("body")).to_have_attribute("data-layout", "data")
                    target = urlsplit(page.url)
                    assert parse_qs(target.query)["q"] == ["Chongqing"] and target.fragment == "results"
                    assert page.evaluate("shortMonths[1] === new Intl.DateTimeFormat(locale,{month:'short', timeZone:'UTC'}).format(Date.UTC(2000,1,1))")
                assert not errors, errors
        finally:
            server.shutdown()
    print("Verified direct English root and same city, month, search, group, layout and fragment across languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true", help="Also exercise actual language switches")
    parser.add_argument("--channel", help="Optional installed Chromium channel")
    options = parser.parse_args()
    check_catalogs()
    check_pages()
    if options.browser:
        check_switches(options.channel)
