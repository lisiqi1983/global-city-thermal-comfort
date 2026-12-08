"""Exercise filtered PNG exports against published CSV rows, locally or on GitHub Pages."""
import argparse
import base64
import csv
import struct
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

from build_rank_graphics import EDITION, PAGES, ROOT, Quiet


def capture(page):
    return page.evaluate("""() => {
        const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
        const labels = [], fill = ctx.fillText.bind(ctx);
        ctx.fillText = (...args) => { labels.push(String(args[0])); fill(...args); };
        rankingGraphic.paint(canvas);
        return labels;
    }""")

def flag_count(page):
    return page.evaluate("""() => {
        const canvas=document.createElement('canvas'), ctx=canvas.getContext('2d');
        let count=0; ctx.drawImage=()=>count++;
        rankingGraphic.paint(canvas);
        return count;
    }""")


def csv_rows(file):
    with (ROOT / "data" / file).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(browser, base):
    page = browser.new_page(viewport={"width":390, "height":844})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    annual = csv_rows("ranking.csv")
    chongqing = next(r for r in csv_rows("calendar_rankings.csv")
                     if r["city"] == "Chongqing" and r["calendar_month"] == "2")
    for language, folder in (("en",""), ("es","es/"), ("zh-hans","zh-hans/")):
        for name, route in PAGES.items():
            page.goto(base + folder + route + "#ranking-graphic", timeout=90000)
            canvas = page.locator("#ranking-graphic canvas[aria-label]")
            canvas.wait_for(timeout=60000)
            assert {"en":"Comfort band", "es":"Confort", "zh-hans":"舒适区"}[language] in capture(page)
            assert flag_count(page) == 20
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert canvas.evaluate("c => c.width === 1080 && c.height > 2000")
            if name == "annual":
                assert page.locator("#rows tr").first.get_attribute("data-city-id") == annual[0]["city_id"]
                assert ("99,73" if language == "es" else "99.73") in capture(page)
                page.locator("#next").click()
                assert page.locator("#rows tr").first.get_attribute("data-city-id") == annual[20]["city_id"]
                assert "21" in capture(page)
            if name == "monthly":
                page.locator("#month").select_option("2")
                page.locator("#country").select_option("CHN")
                page.locator("#query").fill("Chongqing")
                assert page.locator("#rows tr").count() == 1
                labels = capture(page)
                assert "8" in labels and any(x.endswith(" "+chongqing["rank"]) for x in labels)
                assert any("250" in x and "689" in x for x in labels)
                assert flag_count(page) == 1
                with page.expect_download() as download:
                    page.locator("#ranking-graphic button").click()
                exported = Path(download.value.path()).read_bytes()
                original = canvas.evaluate("c => c.toDataURL('image/png').split(',')[1]")
                assert exported == base64.b64decode(original)
                page.locator("#query").fill("NoSuchExampleCity_")
                assert page.locator("#ranking-graphic").is_hidden()
            if name in ("seasonal","summer"):
                limits = "18–26" if name == "seasonal" else "9–23"
                assert any(limits in s for s in capture(page))
                page.locator("#country").select_option("CHN")
                assert flag_count(page) == 1
                if name=="summer" and language=="zh-hans":
                    assert any("青海" in s for s in capture(page))
                options = page.locator(".advanced-switch")
                if options.is_visible() and options.get_attribute("aria-expanded") == "false":
                    options.click()
                page.locator("#profile").select_option("baseline")
                page.locator("#rows tr").first.wait_for(timeout=60000)
                assert any("9–26" in s for s in capture(page))
                page.locator("#country").select_option("MAC")
                assert page.locator("#rows tr").count() == 1 and flag_count(page) == 0
            if name == "night":
                labels = capture(page)
                assert labels.count("=1") == 2
                assert labels.count("100,00" if language == "es" else "100.00") == 2
                assert ("<100,00" if language == "es" else "<100.00") in labels
                page.locator("#view").select_option("range")
                page.locator("#start").select_option("12")
                page.locator("#end").select_option("2")
                page.locator("#country").select_option("NER")
                assert any("689" in s and "1 " in s for s in capture(page))
            social = page.locator('meta[property="og:image"]').get_attribute("content")
            assert f"/share/{EDITION}/" in social
            for root, shape in [(ROOT/"figures"/"editions"/EDITION, None), (ROOT/"site"/"share"/EDITION,(1200,630))]:
                data = (root / f"{language}-{name}.png").read_bytes()
                size = struct.unpack(">II", data[16:24])
                assert size == shape if shape else size[0] == 1080 and size[1] > 2000
    assert not errors, errors
    print("Checked three languages, five comparisons, pagination, filtered downloads, ties and versioned assets.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--channel")
    cli.add_argument("--url", help="Public Pages URL; otherwise use the current checkout.")
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                with p.chromium.launch(channel=args.channel) as browser:
                    check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/")+"/")
        finally:
            server.shutdown()
