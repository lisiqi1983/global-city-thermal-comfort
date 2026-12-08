"""Verify the localized first page before and after JavaScript, including filtered URLs."""
import argparse
import csv
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from build_rank_graphics import Quiet, ROOT
from i18n import LOCALES

def check(browser, base):
    with (ROOT / "data/ranking.csv").open(encoding="utf8") as stream:
        expected = [r["city_id"] for r in sorted(csv.DictReader(stream),key=lambda r:int(r["rank"]))[:20]]
    for code, config in LOCALES.items():
        url = base + config["path"]
        with browser.new_context(java_script_enabled=False, viewport={"width":390,"height":844}) as context:
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded")
            rows = page.locator("#rows tr")
            expect(rows).to_have_count(20)
            assert [r.get_attribute("data-city-id") for r in rows.all()] == expected
            scores = rows.locator('[data-field="score"] .visual-value').all_text_contents()
            values = rows.locator(".value-number").all_text_contents()
            assert rows.first.locator("a.city-link").get_attribute("href") == "#city-" + expected[0]
            assert page.locator("html").get_attribute("lang")==code
        with browser.new_context(viewport={"width":390,"height":844}) as context:
            page = context.new_page()
            requests = []
            page.on("request",lambda req:requests.append(req.url))
            page.goto(url, wait_until="domcontentloaded")
            expect(page.locator("#country")).to_be_enabled()
            rows=page.locator("#rows tr")
            assert [r.get_attribute("data-city-id") for r in rows.all()] == expected
            assert rows.locator('[data-field="score"] .visual-value').all_text_contents() == scores
            assert rows.locator(".value-number").all_text_contents() == values
            assert not any(any(part in req for part in ("/data/ranking.csv","editions.tsv","places.json","/city-data/","/locales/city/","/coverage-map.png")) for req in requests)
            page.goto(url+"?country=CHN&page=2",wait_until="domcontentloaded")
            expect(page.locator("#country")).to_have_value("CHN")
            expect(page.locator("#page-label")).to_contain_text("2")
            assert page.locator("#rows tr").first.get_attribute("data-city-id") not in expected[:3]
    print("Verified localized homepage ranks and fractions before/after hydration, deferred resources and filtered first load.")

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--url")
    args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
                check(browser,(args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/")+"/")
        finally:
            server.shutdown()
