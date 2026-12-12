"""Verify comfort scores, travel outlooks and relocation details in Chromium."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from build_pages import ROOT
from check_outdoor_site import Quiet, check_changes, read_rows
from i18n import LOCALES, page_label


SOURCE = ROOT / "data/outdoor/comfort"
AIR = {row["city_id"]: row["air_score"] for row in read_rows(SOURCE.parent / "annual.csv")}
SHENZHEN = "440300"
FILTERS = {"country": ["CHN"], "q": ["Shenzhen"], "layout": ["data"]}


def check_row(page, period, city_id, key):
    """Recompute the global competition rank before filtering or rounding."""
    ref = period[city_id]
    row = page.locator(f'#rows tr[data-city-id="{city_id}"]')
    moving = key == "relocation"
    value = ref["hot_nights" if moving else "trip_2plus"]
    formatter = "n => decimal(n, 1)" if moving else "n => percent(n)"
    insight = page.evaluate(formatter, float(value)) if value else "—"
    expect(row.locator(".out-insight")).to_have_text(insight)
    if not ref[key]:
        expect(row.locator("td").first).to_have_text("—")
        expect(row.locator(".out-score")).to_have_text("—")
        expect(row.locator(".out-changes")).to_have_count(0)
        return row
    score = float(ref[key])
    rank = 1 + sum(float(r[key]) > score for r in period.values() if r[key])
    expect(row.locator("td").first).to_have_text(str(rank))
    expect(row.locator(".out-score")).to_have_text(page.evaluate("n => decimal(n, 2)", score))
    check_changes(row, "thermalBase", float(ref["thermal"]), float(ref[key + "_outdoor"]),
                  score, float(AIR[city_id]) if moving else None)
    return row


def check_filters(page, profile, **options):
    expected = {**FILTERS, "profile": ["comfort-" + profile]}
    expected.update({key: [value] for key, value in options.items()})
    assert parse_qs(urlsplit(page.url).query) == expected, page.url
    purpose = "outdoor" if profile == "travel" else "relocation"
    expect(page.locator('.annual-purposes a[aria-current="page"]')).to_have_attribute("data-annual-switch", purpose)
    expect(page.locator("#country")).to_have_value("CHN")
    expect(page.locator("#query")).to_have_value("Shenzhen")
    expect(page.locator("#rows tr[data-city-id]")).to_have_count(1)
    expect(page.locator("#rain")).to_be_hidden()
    expect(page.locator("#time")).to_be_hidden()
    for period in ("annual", "monthly"):
        expect(page.locator(f'#results a[download][href$="/data/outdoor/comfort/{period}.csv"]')).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url


def check_locale(page, home, lang, other, annual, may):
    page.goto(home + "outdoor.html?country=CHN&q=Shenzhen&layout=data")
    expect(page.locator("html")).to_have_attribute("lang", lang)
    expect(page.locator(".sections-nav a")).to_have_count(6)
    expect(page.locator("#rows tr[data-city-id]")).to_have_count(1)
    windows = page.locator('#out-mode button[data-mode="windows"]')
    comfort = page.locator('#out-mode button[data-mode="comfort"]')
    expect(windows).to_have_attribute("aria-pressed", "true")
    expect(comfort).to_have_text(page_label("out.comfort", lang))
    comfort.click()
    expect(comfort).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#out-comfort-info")).to_be_visible()
    expect(page.locator("#out-window-info")).to_be_hidden()
    expect(page.locator("#timing")).to_have_value("free")
    check_row(page, annual, SHENZHEN, "travel")
    check_filters(page, "travel")
    page.locator("#month").select_option("5")
    check_row(page, may, SHENZHEN, "travel")
    page.locator("#timing").select_option("flex")
    row = check_row(page, may, SHENZHEN, "travel_flex")
    check_filters(page, "travel", month="5", time="flex")
    row.locator("button").click()
    expect(page.locator(".out-trip")).to_be_visible()
    page.locator(".language-menu summary").click()
    page.locator(f'[data-language="{other}"]').click()
    expect(page.locator("html")).to_have_attribute("lang", other)
    expect(page.locator(".out-trip")).to_be_visible()
    expect(page.locator("#month")).to_have_value("5")
    expect(page.locator("#timing")).to_have_value("flex")
    assert urlsplit(page.url).fragment == "city-" + SHENZHEN, page.url
    check_filters(page, "travel", month="5", time="flex")
    check_row(page, may, SHENZHEN, "travel_flex")
    relocation = page.locator('a[data-annual-switch="relocation"]')
    travel = page.locator('a[data-annual-switch="outdoor"]')
    assert parse_qs(urlsplit(relocation.get_attribute("href")).query) == {**FILTERS, "profile": ["comfort-relocation"]}
    relocation.click()
    expect(page.locator("#month")).to_be_hidden()
    expect(page.locator("#timing")).to_be_hidden()
    row = check_row(page, annual, SHENZHEN, "relocation")
    check_filters(page, "relocation")
    travel.click()
    check_row(page, may, SHENZHEN, "travel_flex")
    check_filters(page, "travel", month="5", time="flex")
    relocation.click()
    check_row(page, annual, SHENZHEN, "relocation")
    row.locator("button").click()
    expect(page.locator(".out-resident")).to_be_visible()
    page.reload()
    expect(page.locator(".out-resident")).to_be_visible()
    check_row(page, annual, SHENZHEN, "relocation")
    page.set_viewport_size({"width": 320, "height": 740})
    check_filters(page, "relocation")
    assert page.locator('tr[data-city-id] td').evaluate_all(
        "cells => cells.every(cell => cell.scrollWidth <= cell.clientWidth + 1)")
    page.set_viewport_size({"width": 390, "height": 844})
    travel.click()
    windows.click()
    expect(windows).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#time")).to_be_visible()
    expect(page.locator("#rain")).to_be_visible()
    expect(page.locator("#timing")).to_be_hidden()
    expect(page.locator("#out-window-info")).to_be_visible()
    expect(page.locator("#out-comfort-info")).to_be_hidden()
    expect(page.locator("#rows .out-score")).to_have_count(1)
    expect(page.locator('#results a[download][href*="/comfort/"]')).to_have_count(0)
    assert "comfort-" not in page.url and "time=flex" not in page.url, page.url


def check_edges(page, home, months):
    # Two valid zeros must share a rank. Independent coverage gates exclude
    # both indicators in Ahwaz but only the trip estimate in Astana.
    for month, city_id in [("1", "150700"), ("1", "7486"), ("7", "4627"), ("3", "1705")]:
        ref = months[month][city_id]
        if month == "1":
            assert float(ref["travel"]) == 0, ref
        else:
            assert not ref["trip_2plus"] and bool(ref["travel"]) == (month == "3"), ref
        page.goto(home + f"outdoor.html?profile=comfort-travel&month={month}#city-{city_id}")
        expect(page.locator(f"#out-details-{city_id}")).to_be_visible()
        check_row(page, months[month], city_id, "travel")


def check_loading(browser, base, months):
    """A monthly deep link uses just two requests. Delayed replies cannot replace newer results."""
    url = base + "outdoor.html?profile=comfort-travel&month=5&q=Shenzhen"
    with browser.new_context() as context:
        page = context.new_page()
        requests = []
        page.on("request", lambda req: requests.append(urlsplit(req.url).path))
        page.goto(url)
        check_row(page, months["5"], SHENZHEN, "travel")
        summary = page.locator("#summary")
        expect(summary).to_have_attribute("aria-busy", "false")
        assets = [name.split("/outdoor-data/")[1] for name in requests if "/outdoor-data/" in name]
        assert sorted(assets) == ["comfort/05.zbin", "common.zbin"], assets
        assert not any(name.endswith(".csv") for name in requests), requests

        # Hold a request open, switch back to May, then release the stale response.
        pending = []
        page.route("**/comfort/06.zbin*", lambda route: pending.append(route))
        with page.expect_request("**/comfort/06.zbin*"):
            page.select_option("#month", "6")
        expect(summary).to_have_attribute("aria-busy", "true")
        page.select_option("#month", "5")
        expect(summary).to_have_attribute("aria-busy", "false")
        with page.expect_event("requestfinished", predicate=lambda req: "comfort/06.zbin" in req.url):
            pending[0].continue_()
        page.select_option("#timing", "flex")
        check_row(page, months["5"], SHENZHEN, "travel_flex")
        assert sum(name.endswith("comfort/05.zbin") for name in requests) == 1

        # Both primary and fallback unavailable. Retry should fetch again.
        page.route("**/comfort/07.zbin*", lambda route: route.abort())
        page.route("**/comfort/monthly.csv", lambda route: route.abort())
        page.select_option("#month", "7")
        expect(summary.locator("button")).to_be_visible()
        expect(summary).to_have_attribute("aria-busy", "false")
        page.unroute("**/comfort/07.zbin*")
        summary.locator("button").click()
        check_row(page, months["7"], SHENZHEN, "travel_flex")
        page.unroute("**/comfort/monthly.csv")
        page.route("**/comfort/08.zbin*", lambda route: route.fulfill(body="invalid"))
        with page.expect_request("**/comfort/monthly.csv"):
            page.select_option("#month", "8")
        check_row(page, months["8"], SHENZHEN, "travel_flex")

    with browser.new_context() as context:
        context.add_init_script("window.DecompressionStream = undefined")
        page = context.new_page()
        page.goto(url + "#city-" + SHENZHEN)
        check_row(page, months["5"], SHENZHEN, "travel")
        expect(page.locator(".out-three > div")).to_have_count(3)


def check(browser, base):
    annual = {row["city_id"]: row for row in read_rows(SOURCE / "annual.csv")}
    months = {}
    for row in read_rows(SOURCE / "monthly.csv"):
        months.setdefault(row["month"], {})[row["city_id"]] = row
    if urlsplit(base).hostname == "127.0.0.1":
        check_loading(browser, base, months)
    errors = []
    with browser.new_context(viewport={"width": 390, "height": 844}) as context:
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        languages = list(LOCALES)
        for lang, other in zip(languages, languages[1:] + languages[:1]):
            home = base + LOCALES[lang]["path"]
            check_locale(page, home, lang, other, annual, months["5"])
            check_edges(page, home, months)
        assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Optional installed Chromium channel, e.g. msedge")
    parser.add_argument("--url", help="Optional deployed site root")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as runtime, runtime.chromium.launch(channel=args.channel) as browser:
                url = (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/"
                check(browser, url)
        finally:
            server.shutdown()
    print("Verified comfort modes, language switches, scores, ranks, details and missing data.")
