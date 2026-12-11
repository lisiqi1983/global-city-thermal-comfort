"""Verify lazy environmental data, official score parity and selected five-year weather blocks."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pandas as pd
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def displayed_ids(panel):
    return panel.locator("tbody tr").evaluate_all("rows => rows.map(r => Number(r.dataset.cityId))")


def order(table, field):
    return table.dropna(subset=[field]).sort_values([field, "city_id"], ascending=[False, True]).city_id.tolist()[:10]


def check(browser, base):
    annual = pd.read_csv(ROOT / "data/outdoor/annual.csv")
    monthly = pd.read_csv(ROOT / "data/outdoor/monthly.csv")
    for lang in ("", "zh-hans/", "es/"):
        page = browser.new_page(viewport={"width": 390, "height": 844})
        assets = []
        page.on("request", lambda req: assets.append(req.url))
        page.goto(base + lang + "custom/")
        panel = page.locator("#custom-environment")
        expect(panel.locator("summary")).to_be_visible()
        assert not any("outdoor-v1/" in url for url in assets)
        panel.locator("summary").click()
        expect(panel.locator("input").first).to_be_disabled()
        assert not any("outdoor-v1/" in url for url in assets)
        panel.locator(":scope > button").click()
        expect(panel.locator("tbody tr[data-city-id]")).to_have_count(10)
        assert displayed_ids(panel) == order(annual, "travel_activity_shower")
        panel.locator("input").nth(1).check()
        expect(panel.locator("tbody tr").first).to_have_attribute("data-city-id", str(order(annual, "relocation")[0]))
        assert displayed_ids(panel) == order(annual, "relocation")
        panel.locator("input").nth(1).uncheck()
        page.evaluate("() => {state.params.start=7; state.params.end=7; onParamsChanged(true)}")
        official = order(monthly[monthly.month == 7], "travel_activity_shower")
        expect(panel.locator("tbody tr").first).to_have_attribute("data-city-id", str(official[0]))
        assert displayed_ids(panel) == official
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.close()
    page = browser.new_page()
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.goto(base + "custom/?years=2021-2025&start=12&end=2&low=13&high=26&environment=7")
    panel = page.locator("#custom-environment")
    expect(panel.locator("tbody tr[data-city-id]")).to_have_count(10)
    weather = [url.split("/")[-1] for url in requests if "opportunities-" in url]
    assert weather == ["opportunities-2021-2025.zbin"], weather
    panel.locator("summary").click()
    page.wait_for_function("!new URL(location.href).searchParams.has('environment')")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--url")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
                check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/")
        finally:
            server.shutdown()
    print("Verified lazy loading, travel/relocation ranks, July, three languages and a five-year winter selection.")
