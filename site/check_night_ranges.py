"""Compare all browser travel-month results with the Python exporter. Requires Playwright."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread

import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from night_rankings import ranking, read_inputs


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def check(browser, url):
    page = browser.new_page()
    page.goto(url + "/night.html")
    page.locator("#rows tr").first.wait_for()
    page.evaluate("""async () => {
      window.exposure = await load("data/night_inputs.csv", ",");
      window.annual = (await load("data/night_rankings.csv", ",")).filter(row => row.period === "annual");
    }""")
    sums, cities = read_inputs()
    integer_fields = ["city_id", "rank", "country_rank", "country_count"]
    metric_fields = ["comfort_score", "cold_loss", "heat_loss", "valid_hours", "target_hours",
                     "neutral_fraction", "cold_fraction", "heat_fraction", "coverage", "mean_air_c"]
    for first in range(1, 13):
        for last in range(1, 13):
            values = page.evaluate("""([first,last,fields]) =>
              tripRanking(exposure,annual,first,last).map(row => fields.map(k => Number(row[k])))""",
                                   [first, last, integer_fields + metric_fields])
            actual = np.array(values)
            expected = ranking(sums, cities, "range", first, last)
            label = f"Travel months {first} through {last}"
            np.testing.assert_array_equal(actual[:, :4], expected[integer_fields], err_msg=label)
            np.testing.assert_allclose(actual[:, 4:], expected[metric_fields], rtol=1e-12, atol=1e-10, err_msg=label)
    print(f"Verified 144 month ranges for {len(cities)} cities.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--channel", help="Optional installed Chromium channel, e.g. msedge.")
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                with p.chromium.launch(channel=args.channel) as browser:
                    check(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
