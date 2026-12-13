"""Check the single Custom ranking, its environmental modes and exported scores."""
import argparse
import csv
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from i18n import LOCALES


ROOT = Path(__file__).resolve().parents[1]
ROWS = "#rows tr[data-city-id]"
BOXES = '#custom-environment input[type="checkbox"]'
THERMAL = '[data-custom-mode="thermal"]'
OUTDOOR = '[data-custom-mode="outdoor"]'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def rows_from(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_mode(page, mask):
    active = mask is not None
    expect(page.locator(OUTDOOR)).to_have_attribute("aria-pressed", str(active).lower())
    expect(page.locator(THERMAL)).to_have_attribute("aria-pressed", str(not active).lower())
    expect(page.locator("#rankings table:visible")).to_have_count(1)
    expect(page.locator("#custom-environment table")).to_have_count(0)
    flags = parse_qs(urlsplit(page.url).query).get("environment")
    if active:
        assert flags == [str(mask)], page.url
        expect(page.locator("#custom-environment")).to_be_visible()
        boxes = page.locator(BOXES)
        expect(boxes).to_have_count(3)
        assert boxes.evaluate_all("nodes => nodes.map(n => n.checked)") == [
            bool(mask & bit) for bit in (1, 2, 4)]
    else:
        assert not flags, page.url
        expect(page.locator("#custom-environment")).to_be_hidden()


def wait_results(page, count=20):
    expect(page.locator("#custom-csv")).to_be_enabled()
    expect(page.locator("#custom-status")).not_to_have_attribute("aria-busy", "true")
    expect(page.locator(ROWS)).to_have_count(count)


def check_order(page, records):
    wait_results(page, len(records))
    actual = page.locator(ROWS).evaluate_all("rows => rows.map(row => row.dataset.cityId)")
    assert actual == [r["city_id"] for r in records], (page.url, actual)


def export_outdoor(page, mask, years="2006-2025", start=1, end=12, *, band=(13, 26), duration=0):
    with page.expect_download() as event:
        page.locator("#custom-csv").click()
    records = rows_from(event.value.path())
    assert f"env{mask}-{years}-m{start}-{end}-all-{len(records)}.csv" in event.value.suggested_filename
    assert records and len({r["city_id"] for r in records}) == len(records)
    for row in records:
        assert (int(row["environment"]), row["years"], int(row["start_month"]), int(row["end_month"])) == (
            mask, years, start, end)
        assert (float(row["low_c"]), float(row["high_c"])) == band
        assert row["duration_hours"] == (str(duration) if duration else "mean")
        assert int(row["rain_included"]) == (mask & 1)
        assert float(row["air_weight"]) == (0.2 if mask & 2 else 0)
        assert int(row["elevation_exponent"]) == ((2 if mask & 2 else 1) if mask & 4 else 0)
        total = float(row["base"])
        for bit, key in [(1, "rain"), (2, "air"), (4, "altitude")]:
            if mask & bit:
                total += float(row[key])
            else:
                assert row[key] == "", (mask, key, row)
        assert abs(float(row["outdoor_score"]) - total) <= 0.000003, row
    return records


def check_official(page, mask, reference, **dates):
    field, rank = ("relocation", "rank_relocation") if mask == 7 else ("travel_activity_shower", "rank_travel")
    ordered = sorted((r for r in reference if r[rank]), key=lambda r: (int(r[rank]), int(r["city_id"])))
    check_order(page, ordered[:20])
    records = export_outdoor(page, mask, **dates)
    assert len(records) == len(ordered)
    for row, expected in zip(records, ordered, strict=True):
        assert row["city_id"] == expected["city_id"] and row["rank"] == expected[rank], row
        assert abs(float(row["outdoor_score"]) - float(expected[field])) < 1e-6, row
        assert abs(float(row["base"]) - float(expected["outdoor_thermal_activity"])) < 1e-6, row
    return records


def check_impacts(page, records):
    """Read the four values as displayed, including Spanish decimal commas."""
    values = page.locator(ROWS).evaluate_all("""rows => rows.map(row => [
      row.dataset.cityId, [...row.querySelectorAll(".env-impacts > div > span")].map(n => n.textContent)
    ])""")
    lookup = {r["city_id"]: r for r in records}
    assert values
    for cid, cells in values:
        for key, text in zip(("base", "rain", "air", "altitude"), cells, strict=True):
            raw = lookup[cid][key]
            if not raw:
                assert "—" in text, (key, text)
                continue
            numbers = re.findall(r"[+-]?\d+[.,]\d{2}", text.replace("−", "-"))
            assert numbers and abs(float(numbers[-1].replace(",", ".")) - float(raw)) <= .005001, (cid, key, raw, text)


def check_detail_and_graphic(page, band=None):
    """The table, full-data view, city dialog and export must show the same method."""
    parts = page.locator("#rows .env-impacts > div > span").all_text_contents()
    assert len(parts) == 4
    page.locator('#rows .city-link').click()
    dialog = page.locator("dialog[open]")
    expect(dialog.locator(".city-context .city-environment dd")).to_have_text(parts)
    if band:
        expect(dialog.locator(".city-context .city-band-label")).to_contain_text(band)
    expect(dialog.locator(".city-context .exposure-bar")).to_have_count(0)
    assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    page.locator('[data-view="data"]').click()
    for key, text in zip(("base", "rain", "air", "altitude"), parts, strict=True):
        cell = page.locator(f'#rows td[data-field="{key}"]')
        expect(cell).to_be_visible()
        expect(cell).to_have_text(text)
    page.locator('[data-view="visual"]').click()
    page.evaluate("""() => {
        for (const compact of [true, false]) {
            const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
            const labels = [];
            ctx.fillText = value => labels.push(String(value));
            rankingGraphic.paint(canvas, compact);
            const names = outdoorFields.map(key => tr("custom." + key));
            const values = [...document.querySelectorAll("#rows .env-impacts > div > span")].map(s => s.textContent);
            if (![...names, ...values].every(t => labels.includes(t)) ||
                labels.some(t => /NaN|undefined/.test(t)) || labels.includes(tr("chart.cold"))) {
                throw new Error("Wrong outdoor graphic: " + JSON.stringify(labels));
            }
        }
    }""")


def check_mobile(page, home, annual, july):
    requests = []
    page.on("request", lambda req: requests.append(urlsplit(req.url).path))
    page.goto(home + "custom/")
    wait_results(page)
    check_mode(page, None)
    assert not any("outdoor-v1/" in p or p.endswith(".zbin") for p in requests)
    page.locator(OUTDOOR).click()
    wait_results(page)
    check_mode(page, 5)
    travel = check_official(page, 5, annual)
    check_impacts(page, travel)
    page.locator("#next").click()
    check_order(page, travel[20:40])
    expect(page.locator(ROWS).first).to_be_in_viewport()
    page.locator("#prev").click()
    check_order(page, travel[:20])
    expect(page.locator(ROWS).first).to_be_in_viewport()
    boxes = page.locator(BOXES)
    boxes.nth(1).check()
    wait_results(page)
    check_mode(page, 7)
    moving = check_official(page, 7, annual)
    check_impacts(page, moving)
    page.locator("#country").select_option("CHN")
    page.locator("#search").fill("Kunming")
    check_order(page, [{"city_id": "530100"}])
    check_impacts(page, moving)
    kunming = next(r for r in moving if r["city_id"] == "530100")
    expect(page.locator('#rows td[data-field="local"]')).to_contain_text(kunming["local_rank"])
    assert export_outdoor(page, 7) == moving
    with page.expect_download() as event:
        page.locator("#custom-filtered-csv").click()
    assert rows_from(event.value.path()) == [kunming]
    assert event.value.suggested_filename.endswith("filtered-530100-1.csv")
    check_detail_and_graphic(page)
    page.locator("#reset").click()
    check_order(page, moving[:20])
    expect(page.locator("#custom-filtered-csv")).to_be_hidden()

    # Each transition changes one flag. In particular, 0 still requests an
    # outing-opportunity ranking distinct from the thermal-only view.
    for mask, index in [(3, 2), (2, 0), (6, 2), (4, 1), (0, 2), (1, 0), (5, 2)]:
        boxes.nth(index).click()
        wait_results(page)
        check_mode(page, mask)
        records = export_outdoor(page, mask)
        assert len(records) == 689
        check_order(page, records[:20])
        check_impacts(page, records)
        if mask == 0:
            expected = {r["city_id"]: float(r["outdoor_thermal_activity"]) for r in annual}
            assert all(abs(float(r["outdoor_score"]) - expected[r["city_id"]]) < 1e-6 for r in records)
            page.reload()
            wait_results(page)
            check_mode(page, 0)
    if not page.locator("#custom-start").is_visible():
        page.locator(".custom-mobile-toggle").click()
    page.locator("#custom-start").select_option("7")
    page.locator("#custom-end").select_option("7")
    assert len(check_official(page, 5, july, start=7, end=7)) == 688
    iran = page.locator('#country option[value="IRN"]')
    expect(iran).to_contain_text("(6/7)")
    page.locator("#country").select_option("IRN")
    wait_results(page, 6)
    expect(page.locator("#summary")).to_contain_text("6/7")
    page.locator("#reset").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    assert page.locator("#custom-environment").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    assert not any("/utci-" in p and p.endswith(".zbin") for p in requests), requests
    page.locator(THERMAL).click()
    wait_results(page)
    check_mode(page, None)
    expect(page.locator("#custom-start")).to_have_value("7")
    expect(page.locator("#custom-end")).to_have_value("7")
    expect(page.locator("#rows .env-impacts")).to_have_count(0)
    expect(iran).to_contain_text("(7)")


def check_personal_outings(page, base, annual):
    """Reproduce the Singapore link and compare the custom scores to hourly calculations."""
    page.goto(base + "zh-hans/custom/?low=22&high=30&slope=steep&environment=7&q=新加坡")
    wait_results(page, 1)
    expect(page.locator("#custom-temperature")).to_be_visible()
    for key in ("low", "high"):
        expect(page.locator("#custom-" + key)).to_be_visible()
    picker = page.locator("#custom-duration")

    def read(mask, duration=0, **dates):
        wait_results(page, 1)
        check_mode(page, mask)
        expect(page.locator(ROWS)).to_have_attribute("data-city-id", "165")
        expect(page.locator("#custom-low")).to_have_value("22")
        expect(page.locator("#custom-high")).to_have_value("30")
        expect(picker).to_have_value(str(duration))
        query = parse_qs(urlsplit(page.url).query)
        assert query.get("duration") == ([str(duration)] if duration else None), page.url
        records = export_outdoor(page, mask, band=(22, 30), duration=duration, **dates)
        assert len(records) == 689
        check_impacts(page, records)
        return {row["city_id"]: row for row in records}

    # Independent window enumeration over four Singapore cells and 7,305 local days.
    moving = read(7)
    assert moving["165"]["rank"] == "81"
    assert abs(float(moving["165"]["outdoor_score"]) - 76.362880867479) < 1e-6
    check_detail_and_graphic(page, "22–30")
    travel = page.locator('[data-outdoor-profile="5"]')
    relocation = page.locator('[data-outdoor-profile="7"]')
    travel.click()
    mean = read(5)
    assert mean["165"]["rank"] == "97"
    assert abs(float(mean["165"]["outdoor_score"]) - 72.115736845176) < 1e-6
    assert abs(float(mean["165"]["base"]) - 89.462664815094) < 1e-6
    outings = []
    for hours, score in [(2, 86.435838889447), (3, 74.839160863527), (4, 55.072210782553)]:
        picker.select_option(str(hours))
        by_city = read(5, hours)
        assert abs(float(by_city["165"]["outdoor_score"]) - score) < 1e-6
        outings.append(by_city)
    for city, row in mean.items():
        for field in ("base", "outdoor_score"):
            values = [float(index[city][field]) for index in outings]
            assert values[0] >= values[1] >= values[2], (city, field, values)
            assert abs(float(row[field]) - sum(values) / 3) <= 1.1e-6, (city, field)
    page.reload()
    assert read(5, 4) == outings[-1]
    page.locator("#custom-rain").uncheck()
    for cid, row in read(4, 4).items():
        wet = outings[-1][cid]
        assert row["base"] == wet["base"] and float(wet["rain"]) <= 0, cid
        assert float(wet["outdoor_score"]) <= float(row["outdoor_score"]), cid

    # Profile shortcuts leave the user's band, duration, dates and city untouched.
    if not page.locator("#custom-start").is_visible():
        page.locator(".custom-mobile-toggle").click()
    page.locator("#custom-years").select_option("2021-2025")
    page.locator("#custom-start").select_option("12")
    page.locator("#custom-end").select_option("2")
    winter = dict(years="2021-2025", start=12, end=2)
    for button, mask in [(relocation, 7), (travel, 5), (relocation, 7)]:
        button.click()
        read(mask, 4, **winter)
    page.locator("#custom-reference").click()
    wait_results(page, 1)
    expect(picker).to_have_value("0")
    page.locator("#reset").click()
    check_official(page, 7, annual)

    # 9°C is the default in thermal mode only. It must survive a shared outing URL.
    page.locator("#custom-low").fill("9")
    wait_results(page)
    page.wait_for_function("new URLSearchParams(location.search).get('low') === '9'")
    cool = export_outdoor(page, 7, band=(9, 26))
    page.reload()
    wait_results(page)
    expect(page.locator("#custom-low")).to_have_value("9")
    assert export_outdoor(page, 7, band=(9, 26)) == cool

    page.set_viewport_size({"width": 320, "height": 844})
    page.goto(base + "es/custom/?low=22&high=30&environment=5&duration=4")
    wait_results(page)
    check_mode(page, 5)
    expect(picker).to_have_value("4")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    for selector in ("#custom-controls", "#custom-environment"):
        assert page.locator(selector).evaluate("el => el.scrollWidth <= el.clientWidth + 1"), selector

    # Offsets of 45 minutes, two half-degree limits and a wrap-around month selection.
    page.goto(base + "custom/?environment=7&low=12.5&high=27.5&start=12&end=2&years=2021-2025")
    wait_results(page)
    rows = export_outdoor(page, 7, "2021-2025", 12, 2, band=(12.5, 27.5))
    kathmandu = next(r for r in rows if r["city_id"] == "1712")
    assert kathmandu["rank"] == "83"
    assert abs(float(kathmandu["outdoor_score"]) - 90.623538319929) < 1e-6


def check(browser, base):
    annual = rows_from(ROOT / "data/outdoor/annual.csv")
    july = [r for r in rows_from(ROOT / "data/outdoor/monthly.csv") if r["month"] == "7"]
    errors = []
    for lang, config in LOCALES.items():
        width = 320 if lang == "es" else 390
        page = browser.new_page(viewport={"width": width, "height": 844})
        page.on("pageerror", lambda error: errors.append(str(error)))
        check_mobile(page, base + config["path"], annual, july)
        page.close()
        print(lang, "verified all eight combinations, monthly and annual exports, search and paging.")
    page = browser.new_page()
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: requests.append(urlsplit(req.url).path))
    page.goto(base + "custom/?years=2021-2025&start=12&end=2&low=13&high=26&environment=7")
    wait_results(page)
    check_mode(page, 7)
    winter = export_outdoor(page, 7, "2021-2025", 12, 2)
    check_order(page, winter[:20])
    assert sum(p.endswith("/cells.json") for p in requests) == 1
    assert [p.rsplit("/", 1)[-1] for p in requests if p.endswith(".zbin")] == ["opportunities-2021-2025.zbin"]
    page.locator(".language-menu summary").click()
    page.locator('[data-language="es"]').click()
    expect(page.locator("html")).to_have_attribute("lang", "es")
    wait_results(page)
    check_mode(page, 7)
    assert export_outdoor(page, 7, "2021-2025", 12, 2) == winter
    check_personal_outings(page, base, annual)
    page.close()
    assert not errors, errors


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
    print("Verified one shared ranking and the legacy winter link across languages.")
