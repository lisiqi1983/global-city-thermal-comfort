"""Browser checks for lazy city drilldown and navigation across all ranking families."""
import argparse
import csv
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from build_rank_graphics import ROOT, Quiet


def check(browser, base):
    with (ROOT / "data/calendar_rankings.csv").open(encoding="utf-8", newline="") as fp:
        chongqing = next(row for row in csv.DictReader(fp)
                         if row["city"] == "Chongqing" and row["calendar_month"] == "2")
    errors = []
    for path in ["zh-hans/?country=CHN&q=重庆", "es/monthly.html?month=2&country=CHN&q=Chongqing",
                 "seasonal.html?aim=summer_coolness&profile=baseline&country=CHN",
                 "zh-hans/night.html?view=range&start=12&end=2&country=CHN"]:
        page = browser.new_page(viewport={"width":320,"height":740})
        page.on("pageerror", lambda error: errors.append(str(error)))
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        page.goto(base + path,wait_until="domcontentloaded",timeout=90000)
        row = page.locator("#rows tr:has(.visual-value)").first
        trigger = row.locator("a.city-link")
        expect(trigger).to_be_visible(timeout=90000)
        assert not any(any(piece in url for piece in ("/city-data/", "/city-detail.", "/locales/city/")) for url in requests)
        city_id, city = row.get_attribute("data-city-id"), trigger.inner_text()
        score = row.locator('[data-field="score"] .visual-value').first.inner_text().splitlines()[0]
        rank = row.locator('[data-field="world"] .visual-value').inner_text().lstrip("=")
        source_url = page.url
        # A failed optional city fetch must leave the original table usable and support retry.
        if path.startswith("zh-hans/?"):
            page.route("**/city-data/**", lambda route: route.fulfill(status=503, body=""), times=1)
        trigger.focus()
        page.keyboard.press("Enter")
        dialog = page.get_by_role("dialog")
        expect(dialog.locator("h2")).to_have_text(city, timeout=90000)
        if path.startswith("zh-hans/?"):
            dialog.get_by_role("button", name="重试").click(timeout=90000)
        expect(dialog.locator("tbody tr")).to_have_count(12, timeout=90000)
        expect(dialog.locator(".city-methods > div")).to_have_count(3)
        expect(dialog.locator(".city-methods > div").last.locator("dd")).to_have_count(2)
        assert not any("/outdoor/annual.csv" in url or "/li13/v1/comparison.csv" in url for url in requests)
        expect(dialog.locator(".city-stats dd").nth(0)).to_have_text(score)
        expect(dialog.locator(".city-stats dd").nth(1)).to_contain_text(rank+" / 689")
        assert sum("/city-data/" in url for url in requests) == (2 if path.startswith("zh-hans/?") else 1)
        assert any(url.endswith("/"+city_id+".json") for url in requests)
        assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth+1"), path
        assert page.url.endswith("#city-"+city_id)
        if "monthly" in path:
            expect(dialog.locator("tbody tr").nth(1).locator("td").first).to_contain_text(
                f"{float(chongqing['comfort_score']):.2f}".replace(".",","))
        if "night.html" in path:
            expect(dialog.locator(".city-context h3")).to_contain_text("次年")
        if "seasonal" in path:
            expect(dialog.locator(".city-context h3")).to_contain_text(page.locator("#profile option:checked").inner_text())
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        assert page.url == source_url
        expect(trigger).to_be_focused()
        page.go_forward()
        expect(dialog.locator("tbody tr")).to_have_count(12, timeout=90000)
        if "monthly" in path:
            dialog.locator("tbody tr").nth(2).get_by_role("link").click()
            expect(page.locator("#profile")).to_be_visible(timeout=90000)
            expect(page.locator("#calendar button")).to_have_count(12,timeout=90000)
            expect(page.locator("#month")).to_have_value("3")
        else:
            page.reload(wait_until="domcontentloaded",timeout=90000)
            expect(dialog.locator("tbody tr")).to_have_count(12, timeout=90000)
            dialog.locator("button.city-close").click()
            expect(dialog).to_have_count(0)
        page.close()
    # The document header is inert while a modal is open; its own language selector
    # must take the reader straight back to the same city and filters in another language.
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base+"monthly.html?month=2&country=CHN&q=Chongqing#city-"+chongqing["city_id"],
              wait_until="domcontentloaded",timeout=90000)
    dialog = page.get_by_role("dialog")
    for code in ("es", "zh-Hans", "en"):
        dialog.get_by_role("combobox").select_option(code,timeout=90000)
        expect(page.locator("html")).to_have_attribute("lang",code,timeout=90000)
        expect(dialog.locator("tbody tr")).to_have_count(12,timeout=90000)
        expect(dialog.get_by_role("combobox")).to_have_value(code)
        assert page.url.endswith("#city-"+chongqing["city_id"])
        expect(page.locator("#month")).to_have_value("2")
        expect(page.locator("#country")).to_have_value("CHN")
        expect(page.locator("#query")).to_have_value("Chongqing")
    page.close()
    assert not errors, errors
    print("Verified on-demand city profiles, current scores, month links, keyboard focus, back/forward and direct URLs.")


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
