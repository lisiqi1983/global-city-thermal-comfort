"""Exercise the interactive Custom Comfort Band & Month-Range page across locales and scenarios."""
import argparse
import csv
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SITE) not in sys.path:
    sys.path.insert(0, str(SITE))

from i18n import LOCALES
from pipeline.build_utci_hist import YEAR_BLOCKS, load_binary, score_from_hist, score_from_hists


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_width(page):
    ok = page.evaluate("""() => {
      const box = document.querySelector('.tablebox');
      const dataMode = document.body.dataset.layout === 'data';
      return document.documentElement.scrollWidth <= innerWidth + 1 &&
        (dataMode || !box || box.scrollWidth <= box.clientWidth + 1);
    }""")
    assert ok, f"Horizontal overflow detected at width={page.viewport_size['width']}"


def wait_custom_ready(page):
    expect(page.locator("#custom-status")).to_have_text("", timeout=60000)
    expect(page.locator("#custom-csv")).to_be_enabled(timeout=60000)
    expect(page.locator("#rows tr")).to_have_count(20, timeout=60000)


def check(browser, base, screenshot_dir=None):
    hist = load_binary()
    with (ROOT / "data/ranking.csv").open(encoding="utf-8", newline="") as fp:
        base_rows = sorted(csv.DictReader(fp), key=lambda r: int(r["rank"]))
        base_top20 = [r["city_id"] for r in base_rows[:20]]
    with (ROOT / "data/li13/v1/ranking.csv").open(encoding="utf-8", newline="") as fp:
        li13_top20 = [r["city_id"] for r in sorted(csv.DictReader(fp), key=lambda r: int(r["rank"]))[:20]]

    ref_warm_f = score_from_hist(hist, (55.0 - 32.0) * 5.0 / 9.0, (85.0 - 32.0) * 5.0 / 9.0)
    ref_winter = score_from_hist(hist, 15.0, 28.0, slope="steep", cold_weight=1.5, start_month=12, end_month=2)
    h16 = load_binary(YEAR_BLOCKS[2][3])
    h21 = load_binary(YEAR_BLOCKS[3][3])
    ref_recent5 = score_from_hist(h21, 9.0, 26.0)
    ref_recent10 = score_from_hists([h16, h21], 9.0, 26.0)

    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        page.goto(base, wait_until="domcontentloaded")
        expect(page.locator("#rows tr")).to_have_count(20, timeout=60000)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        page.screenshot(path=str(Path(screenshot_dir) / "home_en_1280.png"))

    for lang, config in LOCALES.items():
        home = urljoin(base, config["path"])
        custom_url = urljoin(home, "custom/")
        page.set_viewport_size({"width": 1280, "height": 900})
        page.goto(custom_url, wait_until="domcontentloaded")
        wait_custom_ready(page)
        assert page.locator("#rows tr").evaluate_all("ns => ns.map(n => n.dataset.cityId)") == base_top20
        expect(page.locator("#rankings")).to_have_class(r"section is-default-band")
        assert page.locator("#error a[data-custom-csv]").count() == 0
        # Verify Belgrade (#176) & Maputo (#177) exact baseline ranks are preserved on default 9-26C
        assert page.evaluate("""() => state.rows.every((r, idx) =>
            Number(r.rank) === r.origRank && r.rankDelta === 0)""")
        expect(page.locator('.sections-nav a[aria-current="page"]')).to_have_attribute("href", "./")
        assert page.locator(".annual-methods").count() == 0
        assert page.locator(".map-panel").count() == 0
        assert page.locator("section.intro").count() == 1
        assert page.evaluate("() => [getComputedStyle(document.getElementById('custom-low')).height, getComputedStyle(document.getElementById('custom-high')).height]") == ["28px", "28px"]

        for width, height in ((1280, 900), (1024, 768)):
            page.set_viewport_size({"width": width, "height": height})
            check_width(page)
            ys = page.locator(".custom-quick-months button").evaluate_all("els => els.map(e => Math.round(e.getBoundingClientRect().top))")
            assert len(ys) == 5 and max(ys) - min(ys) <= 2, (lang, width, ys)
            if screenshot_dir:
                page.evaluate("window.scrollTo(0, 0)")
                page.wait_for_timeout(150)
                page.screenshot(path=str(Path(screenshot_dir) / f"custom_{lang.lower()}_{width}.png"))

        page.set_viewport_size({"width": 1280, "height": 900})
        # Test Li-13 preset matches published data/li13/v1/ranking.csv top-20 & caption spacing
        page.locator('[data-preset="li13"]').click()
        assert page.locator("#rows tr").evaluate_all("ns => ns.map(n => n.dataset.cityId)") == li13_top20
        assert page.locator(".rank-delta").count() == 20
        caption = page.locator(".custom-band-caption").first.text_content()
        assert " · " in caption and not any(ch != " " and caption[i:i+2] == "· " for i, ch in enumerate(caption[1:]) if caption[i-1] != " "), caption
        print(f"[{lang}] default, layout & li13 preset matched published rankings.", flush=True)

    # Test unit toggle F <-> C recomputes live & matches direct URL reload
    page.goto(base + "custom/", wait_until="domcontentloaded")
    wait_custom_ready(page)
    page.locator('[data-unit="F"]').click()
    wait_custom_ready(page)
    expect(page.locator('[data-unit="F"]')).to_have_attribute("aria-pressed", "true")
    f_band = page.locator(".exposure-key small").text_content()
    assert f_band.startswith("48–79 °F UTCI"), f_band
    top_after_toggle = page.locator("#rows tr").evaluate_all("ns => ns.map(n => n.dataset.cityId)")
    toggled_url = page.url
    page.goto(toggled_url, wait_until="domcontentloaded")
    wait_custom_ready(page)
    assert page.locator("#rows tr").evaluate_all("ns => ns.map(n => n.dataset.cityId)") == top_after_toggle

    # Test 55-85 F URL state + reference accuracy + deep-link modal (#3883 Bogotá)
    page.goto(base + "custom/?low=55&high=85&unit=F#city-3883", wait_until="domcontentloaded")
    wait_custom_ready(page)
    expect(page.locator('[data-unit="F"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator('[data-preset="warm"]')).to_have_attribute("aria-pressed", "true")
    js_ids = page.locator("#rows tr").evaluate_all("ns => ns.map(n => Number(n.dataset.cityId))")
    assert js_ids == list(ref_warm_f.city_id[:20]), (js_ids[:5], list(ref_warm_f.city_id[:5]))
    js_scores = page.locator('#rows tr td[data-field="score"] .visual-value').all_text_contents()
    for i, s_text in enumerate(js_scores):
        val = float(s_text.replace("<", "").splitlines()[0])
        assert abs(val - float(ref_warm_f.iloc[i].comfort_score)) < 0.011, (i, val, ref_warm_f.iloc[i].comfort_score)
    assert page.locator(".exposure-key small").text_content().startswith("55–85 °F UTCI")
    # Modal must already reflect 55-85 F score (~99.90) not stale 9-26 C (98.69)
    expect(page.locator("dialog[open] .city-context")).to_be_visible(timeout=30000)
    expect(page.locator("dialog[open] .city-band-label")).to_contain_text("55–85 °F UTCI")
    expect(page.locator("dialog[open] .city-stats dd").first).to_have_text("99.90")
    page.keyboard.press("Escape")
    expect(page.locator("dialog[open]")).to_have_count(0)

    # Graphic canvas footer in °F mode (must NOT append stray °C)
    page.locator("#ranking-graphic summary").click()
    page.locator("#ranking-graphic canvas[data-flags-ready]").wait_for(timeout=60000)
    f_labels = page.evaluate("""() => {
      const c = document.createElement('canvas'), ctx = c.getContext('2d');
      const out = [], f = ctx.fillText.bind(ctx);
      ctx.fillText = (...a) => { out.push(String(a[0])); f(...a); };
      rankingGraphic.paint(c);
      return out;
    }""")
    assert any("55–85 °F UTCI (12.8–29.4 °C)" in s and "°C UTCI" not in s for s in f_labels), f_labels[-8:]
    page.locator("#ranking-graphic summary").click()

    if screenshot_dir:
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(Path(screenshot_dir) / "custom_en_55_85F_desktop.png"))
    print("[en] 55-85 F live scores, °F canvas & deep-link modal verified vs Python reference.", flush=True)

    # Mobile check (worldwide & scoped CHN) + screenshot on 55-85 F
    for width in (320, 390, 768, 1024, 1280):
        page.set_viewport_size({"width": width, "height": 844})
        check_width(page)
        if width == 390 and screenshot_dir:
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            page.screenshot(path=str(Path(screenshot_dir) / "custom_en_55_85F_mobile.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#country").select_option("CHN")
    expect(page.locator("#rows tr")).to_have_count(20)
    check_width(page)

    # Empty/malformed URL params must fall back safely to defaults (not clamp empty string to 0)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(base + "custom/?low=&high=&cw=&hw=", wait_until="domcontentloaded")
    wait_custom_ready(page)
    assert page.locator("#custom-low").input_value() == "9"
    assert page.locator("#custom-high").input_value() == "26"
    assert page.locator("#custom-cw").input_value() == "1"

    # Data-table layout with wide band 6-30 C verifies <100.00 formatting
    page.goto(base + "custom/?low=6&high=30&layout=data", wait_until="domcontentloaded")
    wait_custom_ready(page)
    expect(page.locator("body")).to_have_attribute("data-layout", "data")
    assert any("<100.00" in t for t in page.locator('#rows tr td[data-field="score"] b').all_text_contents())

    # Test wrap-around Dec-Feb + steep slope + cold weight 1.5x
    page.goto(base + "custom/?low=15&high=28&start=12&end=2&slope=steep&cw=1.5", wait_until="domcontentloaded")
    wait_custom_ready(page)
    js_ids_win = page.locator("#rows tr").evaluate_all("ns => ns.map(n => Number(n.dataset.cityId))")
    assert js_ids_win == list(ref_winter.city_id[:20]), (js_ids_win[:5], list(ref_winter.city_id[:5]))

    # Open live ranking graphic & verify canvas renders cleanly with custom limits & steep curve
    page.locator("#ranking-graphic summary").click()
    page.locator("#ranking-graphic canvas[data-flags-ready]").wait_for(timeout=60000)
    labels = page.evaluate("""() => {
      const c = document.createElement('canvas'), ctx = c.getContext('2d');
      const out = [], f = ctx.fillText.bind(ctx);
      ctx.fillText = (...a) => { out.push(String(a[0])); f(...a); };
      rankingGraphic.paint(c);
      return { w: c.width, h: c.height, labels: out };
    }""")
    assert labels["w"] == 1080 and labels["h"] > 2000
    assert any("15–28 °C UTCI" in s and "−27 °C" in s for s in labels["labels"]), labels["labels"][-8:]

    # Country filter, search, language switch & CSV download
    page.locator("#country").select_option("CHN")
    expect(page.locator("#rows tr")).to_have_count(20)
    page.locator(".language-menu summary").click()
    page.locator('[data-language="zh-Hans"]').click()
    wait_custom_ready(page)
    assert page.locator("html").get_attribute("lang") == "zh-Hans"
    qs = parse_qs(urlsplit(page.url).query)
    assert qs["low"] == ["15"] and qs["high"] == ["28"] and qs["start"] == ["12"] and qs["end"] == ["2"]
    assert qs["country"] == ["CHN"] and qs["slope"] == ["steep"] and qs["cw"] == ["1.5"]
    if screenshot_dir:
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(Path(screenshot_dir) / "custom_zh_winter_desktop.png"))

    # CSV download from .sectionhead button
    with page.expect_download() as dl:
        page.locator("#custom-csv").click()
    csv_lines = Path(dl.value.path()).read_text(encoding="utf-8").strip().splitlines()
    assert len(csv_lines) == 690, len(csv_lines)

    # Test out-of-bounds clamping (2-35 C -> 6-30 C; 35-95 F -> 43-86 F)
    page.goto(base + "custom/?low=2&high=35", wait_until="domcontentloaded")
    wait_custom_ready(page)
    assert page.locator("#custom-low").input_value() == "6"
    assert page.locator("#custom-high").input_value() == "30"
    page.goto(base + "custom/?unit=F&low=35&high=95", wait_until="domcontentloaded")
    wait_custom_ready(page)
    assert page.locator("#custom-low").input_value() == "43"
    assert page.locator("#custom-high").input_value() == "86"

    # Navigation between Custom, modal annualPair link, Homepage custom-entry, and Annual nav link
    page.goto(base + "custom/?country=CHN&low=15&high=28&years=2021-2025#city-530100", wait_until="domcontentloaded")
    wait_custom_ready(page)
    expect(page.locator("dialog[open] .annual-pair a[data-compare-thermal]")).to_be_visible(timeout=30000)
    page.locator("dialog[open] .annual-pair a[data-compare-thermal]").click()
    expect(page.locator("body")).to_have_attribute("data-annual-method", "li13")
    assert page.url.endswith("#city-530100"), page.url
    qs_pair = parse_qs(urlsplit(page.url).query)
    assert qs_pair.get("country") == ["CHN"]
    assert not any(k in qs_pair for k in ("low", "high", "unit", "start", "end", "slope", "cw", "hw", "years")), qs_pair

    page.goto(base + "?country=CHN", wait_until="domcontentloaded")
    expect(page.locator("#country")).to_have_value("CHN")
    page.locator(".hero-sublinks .custom-entry").click()
    wait_custom_ready(page)
    expect(page.locator("#country")).to_have_value("CHN")
    assert parse_qs(urlsplit(page.url).query).get("country") == ["CHN"]

    page.goto(base + "custom/?country=CHN&low=15&high=28&years=2021-2025", wait_until="domcontentloaded")
    wait_custom_ready(page)
    page.locator(".sections-nav a").first.click()
    expect(page.locator("body")).to_have_attribute("data-annual-method", "original")
    qs_back = parse_qs(urlsplit(page.url).query)
    assert not any(k in qs_back for k in ("low", "high", "unit", "start", "end", "slope", "cw", "hw", "years", "country")), qs_back

    # Test recent 5-year (2021-2025) block lazy-load + hero year sync + deep-link + graphic + 2-block merge (2016-2025)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(base + "custom/?years=2021-2025#city-3883", wait_until="domcontentloaded")
    wait_custom_ready(page)
    expect(page.locator("#custom-years")).to_have_value("2021-2025")
    expect(page.locator("#custom-hero-years")).to_have_text("2021–2025")
    js_ids_r5 = page.locator("#rows tr").evaluate_all("ns => ns.map(n => Number(n.dataset.cityId))")
    assert js_ids_r5 == list(ref_recent5.city_id[:20]), (js_ids_r5[:5], list(ref_recent5.city_id[:5]))
    expect(page.locator("dialog[open] .city-context h3")).to_contain_text("2021–2025")
    page.keyboard.press("Escape")
    expect(page.locator("dialog[open]")).to_have_count(0)
    page.locator("#ranking-graphic summary").click()
    page.locator("#ranking-graphic canvas[data-flags-ready]").wait_for(timeout=60000)
    y_labels = page.evaluate("""() => {
      const c = document.createElement('canvas'), ctx = c.getContext('2d');
      const out = [], f = ctx.fillText.bind(ctx);
      ctx.fillText = (...a) => { out.push(String(a[0])); f(...a); };
      rankingGraphic.paint(c);
      return out;
    }""")
    assert "2021–2025" in y_labels, y_labels[:8]
    page.locator("#ranking-graphic summary").click()
    if screenshot_dir:
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        page.screenshot(path=str(Path(screenshot_dir) / "custom_en_2021_2025_desktop.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    check_width(page)
    if screenshot_dir:
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        page.screenshot(path=str(Path(screenshot_dir) / "custom_en_2021_2025_mobile.png"))

    # Switch dynamically via #custom-years to 2016-2025 (2-block merge) and verify top-20 match Python reference
    page.set_viewport_size({"width": 1280, "height": 900})
    page.locator("#custom-years").select_option("2016-2025")
    wait_custom_ready(page)
    page.wait_for_function("() => state.params.years === '2016-2025' && state.rows.length === 689 && state.rows[0].years === '2016-2025'")
    js_ids_r10 = page.locator("#rows tr").evaluate_all("ns => ns.map(n => Number(n.dataset.cityId))")
    assert js_ids_r10 == list(ref_recent10.city_id[:20]), (js_ids_r10[:5], list(ref_recent10.city_id[:5]))
    print("[en] 2021-2025 & merged 2016-2025 year-block checks passed.", flush=True)

    # A failed on-demand request can be retried or bypassed with the default preset.
    err_page = browser.new_page()
    err_page.route("**/utci-monthly-1c.zbin", lambda route: route.abort())
    err_page.goto(base + "custom/?low=11", wait_until="domcontentloaded")
    expect(err_page.locator("#custom-retry")).to_be_visible(timeout=30000)
    expect(err_page.locator("#custom-low")).to_be_enabled()
    expect(err_page.locator("#custom-csv")).to_be_disabled()
    err_page.locator('[data-preset="standard"]').click()
    wait_custom_ready(err_page)
    err_page.close()

    page.close()
    assert not errors, errors
    print("Verified custom tabs across 3 locales, F/C bounds, wrap-around months, graphics, modal, CSV, error fallback & mobile layout.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--url")
    parser.add_argument("--screenshots", help="Optional directory to write desktop & mobile screenshots.")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
                check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/", args.screenshots)
        finally:
            server.shutdown()
