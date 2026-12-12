"""Check the two annual routes, city comparisons and localized downloads, locally or live."""
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright
from build_pages import ROOT, ANNUAL_FILES, route
from i18n import LOCALES, page_label


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, base):
    ids = {}
    for method, path in ANNUAL_FILES.items():
        with (ROOT / path).open(encoding="utf-8", newline="") as fp:
            ids[method] = [r["city_id"] for r in list(csv.DictReader(fp))[:20]]
    static = browser.new_context(java_script_enabled=False)
    before = static.new_page()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    for lang, config in LOCALES.items():
        home = urljoin(base, config["path"])
        method_url = urljoin(home, "method.html#annual-methods")
        for method in ANNUAL_FILES:
            url = urljoin(home, route(method))
            before.goto(url)
            assert before.locator("#rows tr").evaluate_all("nodes => nodes.map(n => n.dataset.cityId)") == ids[method]
            switch = before.locator(".annual-methods [aria-current]")
            expect(switch).to_have_attribute("data-annual-switch", method)
            assert before.locator(".compare-methods").evaluate("a => a.href") == method_url
            if method == "li13":
                expect(before.locator("h1")).to_have_text(page_label("li.title", lang))
                resources = before.locator("#rankings a[download], .li13-downloads a[download]")
                for link in resources.all():
                    resource = urlsplit(link.evaluate("a => a.href")).path
                    assert resource.endswith(("data/li13/v1/ranking.csv", "data/li13/v1/comparison.csv", lang.lower()+"-li13.png")), resource
                    response = page.request.get(link.evaluate("a => a.href"))
                    assert response.ok, resource
                    if resource.endswith(".csv"):
                        assert len(list(csv.DictReader(response.text().splitlines()))) == 689
                    else:
                        assert response.body().startswith(b"\x89PNG")
                image = page.request.get(before.locator('meta[property="og:image"]').get_attribute("content").replace(
                    "https://lisiqi1983.github.io/global-city-thermal-comfort/", base))
                assert image.ok and image.body()[16:24] == bytes.fromhex("000004b000000276")
        page.goto(method_url)
        expect(page.locator("#annual-methods")).to_be_visible()
        expect(page.locator("#annual-methods")).to_contain_text("86,36" if lang == "es" else "86.36")
        for width in (320, 390, 1280):
            page.set_viewport_size({"width":width, "height":800})
            for url in (method_url, home, urljoin(home, "li-13/")):
                page.goto(url)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (url, width)
                if url != method_url:
                    expect(page.locator(".annual-purposes a")).to_have_count(3)
                    tabs = page.locator(".annual-methods a, .annual-purposes a")
                    assert tabs.evaluate_all("links => links.every(a => a.scrollWidth <= a.clientWidth+1)"), (url, width)
        page.goto(urljoin(home, "li-13/?country=CHN&q=Qujing"))
        page.locator('[data-annual-switch="relocation"]').click()
        expect(page.locator('[data-annual-switch="relocation"]')).to_have_attribute("aria-current", "page")
        expect(page.locator('#rows tr[data-city-id="530300"]')).to_have_count(1)
        expect(page.locator("#month")).to_be_hidden()
        page.locator('[data-annual-switch="index"]').click()
        expect(page.locator("#search")).to_have_value("Qujing")
        assert "profile=" not in page.url
        page.goto(home + "?country=CHN&q=Qujing&layout=data#city-530300")
        pair = page.locator("dialog[open] .annual-pair")
        expect(pair.locator("dl")).to_have_count(3)
        for stats, values in zip(pair.locator("dl").all(), [("95.91","17 / 689","2 / 250"),("91.17","36 / 689","9 / 250")]):
            score, world, local = values
            assert stats.locator("dd").all_text_contents() == [score.replace(".",",") if lang=="es" else score,world,local]
        pair.locator("a[data-compare-thermal]").click()
        expect(page.locator("body")).to_have_attribute("data-annual-method","li13")
        expect(pair.locator("dl")).to_have_count(3)
        assert page.url.startswith(urljoin(home, "li-13/")) and page.url.endswith("#city-530300")
        expect(page.locator("#country")).to_have_value("CHN")
        expect(page.locator("#search")).to_have_value("Qujing")
        expect(page.locator("body")).to_have_attribute("data-layout","data")
        assert page.locator(".city-calendar a").first.evaluate("a => a.href").startswith(urljoin(home,"monthly.html"))
        other = next(k for k in LOCALES if k != lang)
        page.locator(".city-languages select").select_option(other)
        expect(page.locator("html")).to_have_attribute("lang",other)
        expect(pair.locator("dl")).to_have_count(3)
        expect(page.locator("body")).to_have_attribute("data-annual-method","li13")
        page.goto(home + "#city-530300")
        expect(pair.locator("a[data-compare-thermal]")).to_be_visible()
        pair.locator("a[data-compare-thermal]").click()
        expect(pair.locator("dl")).to_have_count(3)
        assert "page=2" in page.url and page.url.endswith("#city-530300"), page.url
        print(lang, "annual routes, downloads, 320/390/1280px, city and language switches", flush=True)
    static.close()
    page.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Published site root")
    parser.add_argument("--channel", help="Installed Chromium channel")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
            check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/")
        server.shutdown()
