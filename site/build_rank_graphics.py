"""Render the edition posters and social cards through the same Pages renderer as an export."""
import argparse
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from build_pages import graphic_edition
from i18n import LOCALES

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "annual": "index.html",
    "li13": "li-13/",
    "monthly": "monthly.html?month=6",
    "seasonal": "seasonal.html?period=local_quarter&aim=winter_warmth&profile=preference-2",
    "summer": "seasonal.html?period=local_quarter&aim=summer_coolness&profile=preference-2",
    "night": "night.html?view=annual",
}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def build(browser, base, only=None):
    page = browser.new_page()
    for language, settings in LOCALES.items():
        lang, prefix = language.lower(), settings["path"]
        for kind, route in PAGES.items():
            if only and kind != only:
                continue
            edition = graphic_edition(kind)
            target = ROOT / "figures" / "editions" / edition
            shares = ROOT / "site" / "share" / edition
            for folder in (target, shares):
                folder.mkdir(exist_ok=True, parents=True)
            page.goto(base + prefix + route + "#ranking-graphic")
            page.locator("#ranking-graphic canvas[data-flags-ready]").wait_for()
            page.evaluate("document.fonts.ready")
            for folder, compact in ((target, False), (shares, True)):
                data = page.evaluate("""([compact, count]) => {
                  const canvas = document.createElement('canvas');
                  rankingGraphic.paint(canvas, compact, count ?? undefined);
                  return canvas.toDataURL('image/png').split(',')[1];
                }""", [compact, 10 if kind == "li13" else None])
                (folder / f"{lang}-{kind}.png").write_bytes(base64.b64decode(data))
            print(lang, kind, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Optional installed Chromium channel, e.g. msedge.")
    parser.add_argument("--only", choices=PAGES, help="Render one edition in all languages.")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                with playwright.chromium.launch(channel=args.channel) as browser:
                    build(browser, f"http://127.0.0.1:{server.server_port}/", args.only)
        finally:
            server.shutdown()
