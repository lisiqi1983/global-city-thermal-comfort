"""Exercise filtered PNG exports against published CSV rows, locally or on GitHub Pages."""
import argparse
import base64
import csv
import struct
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from build_pages import graphic_edition
from build_rank_graphics import PAGES, ROOT, Quiet
from i18n import LOCALES, runtime_messages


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


def check_palette(page):
    result = page.evaluate("""() => {
        const cold = document.querySelector('.exposure-bar .cold');
        const band = document.querySelector('.exposure-bar .band');
        const css = getComputedStyle(cold);
        const rgb = hex => hex.trim().slice(1).match(/../g).map(pair => parseInt(pair, 16));
        const blue = rgb(css.getPropertyValue('--cold'));
        const green = rgb(css.getPropertyValue('--comfortable'));
        function luminance(color) {
            const linear = color.map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
            return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2];
        }
        const canvas = document.createElement('canvas');
        rankingGraphic.paint(canvas);
        const ctx = canvas.getContext('2d');
        const image = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
        const counts = [0, 0];
        const palette = [blue, green];
        for (let i = 0; i < image.length; i += 4) {
            for (let j = 0; j < palette.length; j++) {
                const color = palette[j];
                if (image[i] === color[0] && image[i+1] === color[1] && image[i+2] === color[2]) counts[j]++;
            }
        }
        return {ratio:(luminance(blue)+.05)/(luminance(green)+.05), counts,
            hatched:css.backgroundImage.includes('repeating-linear-gradient'),
            solid:getComputedStyle(band).backgroundImage === 'none'};
    }""")
    assert result["ratio"] >= 3 and result["hatched"] and result["solid"], result
    assert min(result["counts"]) > 100, result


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
    for code, settings in LOCALES.items():
        language, folder = code.lower(), settings["path"]
        for name, route in PAGES.items():
            page.goto(base + folder + route + "#ranking-graphic", timeout=90000)
            canvas = page.locator("#ranking-graphic canvas[data-flags-ready]")
            canvas.wait_for(timeout=60000)
            assert runtime_messages(code)["chart.band"] in capture(page)
            assert flag_count(page) == 20
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert canvas.evaluate("c => c.width === 1080 && c.height > 2000")
            if name == "annual":
                assert page.locator("#rows tr").first.get_attribute("data-city-id") == annual[0]["city_id"]
                assert page.evaluate("decimal(99.73, 2)") in capture(page)
                page.locator("#next").click()
                assert page.locator("#rows tr").first.get_attribute("data-city-id") == annual[20]["city_id"]
                assert "21" in capture(page)
            if name == "monthly":
                page.locator("#month").select_option("2")
                page.locator("#country").select_option("CHN")
                page.locator("#query").fill("Chongqing")
                expect(page.locator("#rows")).to_have_attribute("aria-busy", "false", timeout=60000)
                expect(page.locator("#rows tr")).to_have_count(1, timeout=60000)
                expect(page.locator('#rows [data-field="world"] .visual-value')).to_have_text(chongqing["rank"])
                check_palette(page)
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
                expect(page.locator("#rows")).to_have_attribute("aria-busy", "false", timeout=60000)
                expect(page.locator(".exposure-key small")).to_have_text("9–26 °C UTCI", timeout=60000)
                assert any("9–26" in s for s in capture(page))
                page.locator("#country").select_option("MAC")
                assert page.locator("#rows tr").count() == 1 and flag_count(page) == 0
            if name == "night":
                labels = capture(page)
                title = page.evaluate('tr("chart.nightTitle")')
                assert any(title in label for label in labels)
                assert labels.count("=1") == 2
                full_mark = page.evaluate("decimal(100, 2)")
                assert labels.count(full_mark) == 2
                assert "<" + full_mark in labels
                page.locator("#view").select_option("range")
                page.locator("#start").select_option("12")
                page.locator("#end").select_option("2")
                page.locator("#country").select_option("NER")
                expect(page.locator("#rows")).to_have_attribute("aria-busy", "false", timeout=60000)
                expect(page.locator("#rows tr")).to_have_count(1, timeout=60000)
                assert page.evaluate("document.querySelector('#rows .place-meta').textContent.includes(shortMonths[11]+'–'+shortMonths[1])")
                assert any("689" in s and "1 " in s for s in capture(page))
            social = page.locator('meta[property="og:image"]').get_attribute("content")
            edition = graphic_edition(name)
            assert f"/share/{edition}/" in social
            poster_shape = None
            if name == "li13":
                labels = capture(page)
                assert any(runtime_messages(code)["li.title"] in s for s in labels)
                assert any("13–26" in s for s in labels)
                poster_shape = tuple(page.evaluate("""() => {
                    const poster = document.createElement('canvas');
                    rankingGraphic.paint(poster, false, 10);
                    return [poster.width, poster.height];
                }"""))
            for root, shape in [(ROOT/"figures"/"editions"/edition, poster_shape), (ROOT/"site"/"share"/edition,(1200,630))]:
                data = (root / f"{language}-{name}.png").read_bytes()
                size = struct.unpack(">II", data[16:24])
                assert size == shape if shape else size[0] == 1080 and size[1] > 2000
    assert not errors, errors
    print(f"Checked {len(LOCALES)} languages, {len(PAGES)} comparisons, colors, pagination, filtered downloads, ties and versioned assets.")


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
