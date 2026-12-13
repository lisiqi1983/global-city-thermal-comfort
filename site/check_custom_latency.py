"""Check Custom under delayed responses, stale requests, and a recoverable failure."""
import argparse
import csv
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from check_outdoor_custom import (BOXES, OUTDOOR, ROWS, THERMAL, Quiet, ROOT,
                                  check_mode, check_order, export_outdoor, wait_results as ready)
from i18n import LOCALES


ALL = "2006-2025"
RECENT = "2021-2025"
ANNUAL_GRID = "annual/grid.zbin"
ANNUAL_REFERENCE = "annual/26-52.zbin"


def check_annual_requests(paths, *bands):
    """Reject duplicate band requests and any fallback to full monthly data."""
    actual = [p for p in paths if p.endswith((".zbin", "/cells.json", "/annual13.json"))]
    assert sorted("/".join(p.split("/")[-2:]) for p in actual) == sorted([ANNUAL_GRID, *bands]), actual


def export(page, years):
    with page.expect_download() as event:
        page.locator("#custom-csv").click()
    with event.value.path().open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 689 and {row["years"] for row in rows} == {years}
    assert [row["city_id"] for row in rows[:20]] == page.locator("#rows tr").evaluate_all(
        "rows => rows.map(row => row.dataset.cityId)"
    )
    if years == ALL:
        with (ROOT / "data/ranking.csv").open(encoding="utf-8", newline="") as stream:
            source = {r["city_id"]: r for r in csv.DictReader(stream)}
        for row in rows:
            original = source[row["city_id"]]
            assert original["rank"] == row["rank"]
            assert abs(float(original["comfort_score"]) - float(row["comfort_score"])) <= 0.000051
    return rows


def pause(page, filename):
    """Hold one real request until the test releases it. No timing assumptions."""
    pending = []
    used = False

    # Keep interception active while another, concurrent request is also held.
    def intercept(route):
        nonlocal used
        if used:
            route.continue_()
        else:
            used = True
            pending.append(route)

    page.route("**/" + filename + "*", intercept)
    return pending


def select_years(page, years):
    picker = page.locator("#custom-years")
    if not picker.is_visible():
        page.locator(".custom-mobile-toggle").click()
    picker.select_option(years)


def pending_years(page):
    expect(page.locator(ROWS)).to_have_count(0)
    expect(page.locator(THERMAL)).to_be_enabled()
    expect(page.locator(OUTDOOR)).to_be_enabled()
    expect(page.locator("#custom-status")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#custom-status")).to_be_visible()
    expect(page.locator("#custom-csv")).to_be_disabled()


def check_thermal(page, home):
    requested = []
    page.on("request", lambda req: requested.append(urlsplit(req.url).path))
    page.goto(home + "custom/")
    ready(page)
    baseline = export(page, ALL)
    assert not any(p.endswith((".zbin", "/annual13.json")) or "/outdoor-v1/" in p for p in requested), requested

    for years, failure in [("2006-2010", False), ("2011-2015", True)]:
        pending = pause(page, f"utci-{years}.zbin")
        select_years(page, years)
        pending_years(page)
        select_years(page, ALL)
        ready(page)
        assert len(pending) == 1, f"No pending data request for {years}"
        route, = pending
        # A response from an obsolete selection must never replace or disable the baseline.
        if not route.request.failure:
            if failure:
                route.abort()
            else:
                route.continue_()
                response = route.request.response()
                if response is not None:
                    response.finished()
        ready(page)
        expect(page.locator("#custom-years")).to_have_value(ALL)
        expect(page.locator("#custom-retry")).not_to_be_visible()
        assert export(page, ALL) == baseline

    pending = pause(page, f"utci-{RECENT}.zbin")
    select_years(page, RECENT)
    pending_years(page)
    pending.pop().abort()
    retry = page.locator("#custom-retry")
    expect(retry).to_be_visible()
    expect(page.locator("#custom-csv")).to_be_disabled()
    retry.click()
    ready(page)
    expect(retry).not_to_be_visible()
    export(page, RECENT)
    select_years(page, ALL)
    ready(page)
    assert export(page, ALL) == baseline

    # A shared link with non-default years must not expose the initial baseline CSV.
    pending = pause(page, "utci-2016-2020.zbin")
    page.goto(home + "custom/?years=2016-2020&low=13", wait_until="domcontentloaded")
    pending_years(page)
    pending.pop().continue_()
    ready(page)
    export(page, "2016-2020")


def check_annual_13(page, base):
    """Load both curves together, only when a 13–26°C thermal ranking needs them."""
    requested = []
    page.on("request", lambda req: requested.append(urlsplit(req.url).path))
    pending = pause(page, "annual13.json")
    page.goto(base + "custom/")
    ready(page)
    assert not any(p.endswith("/annual13.json") for p in requested)
    page.locator('[data-preset="li13"]').click()
    pending_years(page)
    pending.pop().abort()
    retry = page.locator("#custom-retry")
    expect(retry).to_be_visible()
    expect(page.locator("#custom-csv")).to_be_disabled()
    retry.click()
    ready(page)
    expect(retry).not_to_be_visible()
    if not page.locator("#custom-slope").is_visible():
        page.locator(".custom-mobile-toggle").click()
        page.locator(".custom-advanced summary").click()
    page.locator("#custom-slope").select_option("standard")
    ready(page)
    page.locator("#custom-slope").select_option("steep")
    ready(page)
    assert sum(p.endswith("/annual13.json") for p in requested) == 2, requested
    assert not any(p.endswith(".zbin") or "/outdoor-v1/" in p for p in requested), requested


def check_export_scope(page, base):
    page.goto(base + "custom/?low=13&slope=steep&cw=1.5&hw=0.75")
    ready(page)
    filtered = page.locator("#custom-filtered-csv")
    expect(filtered).to_be_hidden()
    complete = page.locator("#custom-csv")
    expect(complete).to_contain_text("689")
    page.locator("#country").select_option("CHN")
    page.locator("#next").click()
    expect(filtered).to_contain_text("250")
    with page.expect_download() as event:
        filtered.click()
    name = event.value.suggested_filename
    assert "13-26C-steep-cw1.5-hw0.75" in name and name.endswith("-filtered-CHN-250.csv"), name
    with event.value.path().open(encoding="utf-8", newline="") as stream:
        matches = list(csv.DictReader(stream))
    with page.expect_download() as event:
        complete.click()
    assert event.value.suggested_filename.endswith("-all-689.csv")
    with event.value.path().open(encoding="utf-8", newline="") as stream:
        all_rows = list(csv.DictReader(stream))
    assert len(all_rows) == 689
    assert matches == [row for row in all_rows if row["iso3"] == "CHN"]
    page.locator("#search").fill("Kunming")
    expect(filtered).to_contain_text("(1)")
    page.locator("#search").fill("xyz-impossible")
    expect(filtered).to_be_disabled()
    expect(complete).to_be_enabled()


def check_switch(page, home):
    """Changing mode with an in-flight request must not revive the obsolete table."""
    page.goto(home + "custom/")
    ready(page)
    check_mode(page, None)
    baseline = export(page, ALL)
    pending = pause(page, ANNUAL_REFERENCE)
    page.locator(OUTDOOR).click()
    pending_years(page)
    expect(page.locator("#custom-environment")).to_be_visible()
    expect(page.locator(BOXES)).to_have_count(3)
    expect(page.locator(BOXES).first).to_be_enabled()
    page.locator(THERMAL).click()
    ready(page)
    check_mode(page, None)
    assert export(page, ALL) == baseline
    route = pending.pop()
    if not route.request.failure:
        route.abort()
    ready(page)
    expect(page.locator("#custom-retry")).not_to_be_visible()
    assert export(page, ALL) == baseline

    # Reverse the race and let the obsolete thermal request succeed.
    pending = pause(page, f"utci-{RECENT}.zbin")
    select_years(page, RECENT)
    pending_years(page)
    page.locator(OUTDOOR).click()
    ready(page)
    check_mode(page, 5)
    outdoor = export_outdoor(page, 5, RECENT)
    route = pending.pop()
    if not route.request.failure:
        route.continue_()
        response = route.request.response()
        if response is not None:
            response.finished()
    check_order(page, outdoor[:20])
    assert export_outdoor(page, 5, RECENT) == outdoor


def check_panel(page, home):
    requested = []
    page.on("request", lambda req: requested.append(urlsplit(req.url).path))
    page.goto(home + "custom/")
    ready(page)
    check_mode(page, None)
    assert not any(p.endswith("outdoor-custom.js") or "/outdoor-v1/" in p for p in requested)
    page.locator(OUTDOOR).click()
    ready(page)
    check_mode(page, 5)
    boxes = page.locator(BOXES)
    check_annual_requests(requested, ANNUAL_REFERENCE)
    assert boxes.evaluate_all("""items => items.every(box => {
      const bounds = box.getBoundingClientRect();
      return bounds.width >= 16 && bounds.width <= 26 && bounds.height >= 16 && bounds.height <= 26 &&
        box.closest("label").getBoundingClientRect().height >= 32;
    })""")
    pending = pause(page, f"opportunities-{RECENT}.zbin")
    select_years(page, RECENT)
    pending_years(page)
    expect(boxes.nth(1)).to_be_enabled()
    boxes.nth(1).check()
    pending_years(page)
    pending.pop().continue_()
    ready(page)
    check_mode(page, 7)
    check_order(page, export_outdoor(page, 7, RECENT)[:20])
    assert not any("/utci-" in path and path.endswith(".zbin") for path in requested)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url


def check_shared_link(page, home):
    requests = []
    page.on("request", lambda req: requests.append(urlsplit(req.url).path))
    name = ANNUAL_REFERENCE
    pending = pause(page, name)
    page.emulate_media(reduced_motion="no-preference")
    page.goto(home + "custom/?environment=7&low=13&slope=steep", wait_until="domcontentloaded")
    pending_years(page)
    status = page.locator("#custom-status")
    animation = 'el => getComputedStyle(el, "::before").animationName'
    assert status.evaluate(animation) == "weather-passing"
    page.emulate_media(reduced_motion="reduce")
    assert status.evaluate(animation) == "none"
    check_annual_requests(requests, name)
    pending.pop().abort()
    retry = page.locator("#custom-retry")
    expect(retry).to_be_visible()
    expect(status).to_have_attribute("aria-busy", "false")
    expect(page.locator("#custom-csv")).to_be_disabled()
    expect(page.locator(ROWS)).to_have_count(0)
    retry.click()
    ready(page)
    check_mode(page, 7)
    expect(retry).not_to_be_visible()
    check_order(page, export_outdoor(page, 7)[:20])
    page.locator("#search").fill("上海")
    expect(page.locator(ROWS)).to_have_count(1)
    expect(page.locator(ROWS)).to_have_attribute("data-city-id", "310000")


def check_personal_link(page, home):
    requests = []
    page.on("request", lambda req: requests.append(urlsplit(req.url).path))
    page.goto(home + "custom/?environment=7&low=22&high=30")
    ready(page)
    personal = "annual/44-60.zbin"
    obsolete = "annual/42-60.zbin"
    check_annual_requests(requests, personal)
    pending = pause(page, obsolete)
    page.locator("#custom-low").fill("21")
    pending_years(page)
    page.locator("#custom-low").fill("22")
    ready(page)
    route = pending.pop()
    if not route.request.failure:
        route.continue_()
        response = route.request.response()
        if response is not None:
            response.finished()
    page.locator("#custom-duration").select_option("4")
    ready(page)
    # All durations and both weather rules are in the same annual file.
    for field in ("rain", "air", "altitude"):
        page.locator("#custom-" + field).uncheck()
        ready(page)
    check_mode(page, 0)
    page.locator('[data-outdoor-profile="7"]').click()
    ready(page)
    check_annual_requests(requests, personal, obsolete)
    export_outdoor(page, 7, band=(22, 30), duration=4)
    page.locator("#custom-reference").click()
    ready(page)
    check_annual_requests(requests, personal, obsolete, ANNUAL_REFERENCE)
    page.locator(THERMAL).click()
    ready(page)
    page.locator("#custom-hw").evaluate("""el => {
        el.value = '1.5'
        el.dispatchEvent(new Event('input'))
    }""")
    ready(page)
    page.locator(OUTDOOR).click()
    ready(page)
    expect(page.locator("#custom-low")).to_have_value("13")
    expect(page.locator("#custom-high")).to_have_value("26")


def check_annual_equivalence(page):
    """February through January selects all 12 months on the monthly path."""
    page.evaluate("""async () => {
        for (const [low, high] of [[6,18],[13,26],[12.5,27.5],[22,30],[21.5,24.5],[6,30]]) {
            const p = {...state.params, low, high, start:1, end:12};
            for (const duration of [0,2,3,4]) {
                for (let mask=0; mask<8; mask++) {
                    const annual = await loadOutdoorRows(state.baseCities, p, mask, duration);
                    const monthly = await loadOutdoorRows(state.baseCities, {...p,start:2,end:1}, mask, duration);
                    if (annual.length !== 689 || monthly.length !== annual.length ||
                        annual.some((row,i) => row.city_id !== monthly[i].city_id || row.score !== monthly[i].score ||
                          JSON.stringify(row.environment) !== JSON.stringify(monthly[i].environment))) {
                        throw Error("Different scores for " + [low, high, duration, mask]);
                    }
                }
            }
        }
    }""")


def check(browser, base):
    errors = []
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    check_thermal(page, base)
    check_annual_13(page, base)
    check_export_scope(page, base)
    check_switch(page, base)
    check_shared_link(page, base + "zh-hans/")
    check_personal_link(page, base)
    check_annual_equivalence(page)
    page.close()
    for lang, config in LOCALES.items():
        width = 390 if lang == "zh-Hans" else 320
        page = browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
        page.on("pageerror", lambda error: errors.append(str(error)))
        check_panel(page, base + config["path"])
        page.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Installed browser channel, e.g. chrome")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
                check(browser, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
    print("Verified cold start, CSV consistency, delayed responses, retries and single-table mode switches.")
