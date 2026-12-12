"""Check the six annual ranking comparisons against the source CSVs in Chromium."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright

from build_pages import ROOT
from check_outdoor_site import Quiet, read_rows
from i18n import LOCALES


KUNMING = "530100"
SHANGHAI = "310000"
QUJING = "530300"
SHENZHEN = "440300"
VALENCIA_VE = "3043"
VALENCIA_ES = "4574"
SOURCES = {
    "original": ("ranking.csv", "rank", "comfort_score"),
    "li13": ("li13/v1/ranking.csv", "rank", "comfort_score"),
    "travel": ("outdoor/annual.csv", "rank_travel", "travel_activity_shower"),
    "comfort-travel": ("outdoor/comfort/annual.csv", "rank_travel", "travel"),
    "relocation": ("outdoor/annual.csv", "rank_relocation", "relocation"),
    "comfort-relocation": ("outdoor/comfort/annual.csv", "rank_relocation", "relocation"),
}


def references():
    city_ids = {r["city_id"] for r in read_rows(ROOT / "data/cities.csv")}
    assert len(city_ids) == 689
    data = {}
    for key, (source, rank, score) in SOURCES.items():
        rows = read_rows(ROOT / "data" / source)
        assert len(rows) == len(city_ids) and {r["city_id"] for r in rows} == city_ids, key
        data[key] = {r["city_id"]: (r[rank], float(r[score])) for r in rows}
    return city_ids, data


def format_score(page, score):
    return page.evaluate("""value => new Intl.NumberFormat(document.documentElement.lang,
        {minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false}).format(value)""", score)


def check_city(page, home, city, data):
    guide = page.locator("#ranking-guide")
    expect(guide).to_be_visible()
    expect(guide.locator("#guide-city")).to_have_value(city)
    expect(guide.locator("[data-guide-key]")).to_have_count(len(SOURCES))
    links = {}
    for key, records in data.items():
        row = guide.locator(f'[data-guide-key="{key}"]')
        rank, score = records[city]
        assert int(rank) == 1 + sum(value > score for _, value in records.values())
        expect(row.locator(".guide-rank")).to_have_text(rank)
        expect(row.locator(".guide-score")).to_have_text(format_score(page, score))
        link = row.locator("a.guide-open")
        expect(link).to_be_visible()
        links[key] = link.evaluate("a => a.href")
        target = urlsplit(links[key])
        route = {"original": "./", "li13": "li-13/"}.get(key, "outdoor.html")
        assert target._replace(query="", fragment="").geturl() == urljoin(home, route), links[key]
        assert target.fragment == f"city-{city}", links[key]
        if route == "outdoor.html":
            query = parse_qs(target.query)
            assert query.get("profile", ["travel"]) == [key], links[key]
            assert query.get("month", ["0"]) == ["0"], links[key]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    assert guide.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url
    return links


def check_matrix(page, home, data, selected):
    """Check column order, values, highlight, exact URL and each city's link."""
    guide = page.locator("#ranking-guide")
    expect(guide.locator("a.guide-comparison")).to_have_count(len(SOURCES) * len(selected))
    params = {"cities": [",".join(selected)]} if len(selected) > 2 else {
        "city": [selected[0]], "city2": [selected[1]]}
    assert parse_qs(urlsplit(page.url).query) == params, page.url
    assert urlsplit(page.url).fragment == "ranking-guide", page.url
    chips = guide.locator("#guide-chips button[data-remove]")
    assert chips.evaluate_all("nodes => nodes.map(n => n.dataset.remove)") == selected
    # Batch all cells, including those outside the horizontal viewport.
    matrix = guide.locator("[data-guide-key]").evaluate_all("""rows => rows.map(row => [
        row.dataset.guideKey, [...row.querySelectorAll('a.guide-comparison')].map(a => [
            a.dataset.city, a.querySelector('strong').textContent, a.querySelector('span[data-label]').textContent,
            !!a.closest('.guide-best'), a.href, a.getBoundingClientRect().width
        ])])""")
    assert [key for key, cells in matrix] == list(data)
    for key, cells in matrix:
        records = data[key]
        assert [cell[0] for cell in cells] == selected, (key, cells)
        best = min(int(records[city][0]) for city in selected)
        scores = page.evaluate("""values => {
            const format = new Intl.NumberFormat(document.documentElement.lang,
                {minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false});
            return values.map(value => format.format(value));
        }""", [records[city][1] for city in selected])
        path = {"original": "./", "li13": "li-13/"}.get(key, "outdoor.html?profile=" + key)
        for (city, rank, score, highlighted, href, width), expected in zip(cells, scores, strict=True):
            assert width > 0 and rank == records[city][0] and score == expected, (city, key, rank, score)
            assert highlighted == (int(rank) == best), (city, key, rank, best)
            assert href == urljoin(home, path) + "#city-" + city, href
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    assert guide.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url
    if len(selected) >= 4 and page.viewport_size["width"] <= 390:
        scroll = guide.locator("#guide-scroll")
        fits_four = (len(selected) == 4 and page.viewport_size["width"] == 390 and
                     page.locator("html").get_attribute("lang") == "zh-Hans")
        assert scroll.evaluate("el => el.scrollWidth <= el.clientWidth") == fits_four
        last = guide.locator('a.guide-comparison').nth(len(selected) - 1)
        last.scroll_into_view_if_needed()
        expect(last).to_be_in_viewport()


def check_selection(page, base, lang, other, data):
    home = base + LOCALES[lang]["path"]
    query = page.locator("#guide-query")
    picker = page.locator("#guide-city")
    add = page.locator("#guide-add")
    add.click()
    expect(picker).to_have_value("")
    query.fill(SHANGHAI)
    duplicate = page.locator("#guide-empty")
    expect(duplicate).to_be_visible()
    expect(duplicate).to_have_text(duplicate.get_attribute("data-duplicate"))
    assert parse_qs(urlsplit(page.url).query) == {"city": [SHANGHAI]}
    query.fill("云南 昆明")
    expect(picker).to_have_value(KUNMING)
    add.click()
    pair = [SHANGHAI, KUNMING]
    check_matrix(page, home, data, pair)
    expect(query).to_have_value("")
    query.fill("Shenzhen")
    query.press("Enter")
    query.fill("Qujing")
    add.click()
    selected = pair + [SHENZHEN, QUJING]
    page.set_viewport_size({"width": 390, "height": 844})
    check_matrix(page, home, data, selected)

    # Both cities must be selectable, but never silently choose between namesakes.
    query.fill("Valencia")
    expect(picker).to_have_value("")
    for city in [VALENCIA_ES, VALENCIA_VE]:
        expect(picker.locator(f'option[value="{city}"]')).to_have_count(1)
    query.press("Enter")
    check_matrix(page, home, data, selected)
    picker.select_option(VALENCIA_ES)
    add.click()
    query.fill("Valencia VEN")
    expect(picker).to_have_value(VALENCIA_VE)
    add.click()
    selected += [VALENCIA_ES, VALENCIA_VE]
    query.fill(QUJING)
    expect(page.locator("#guide-empty")).to_be_visible()
    query.press("Enter")
    page.locator("#guide-cancel").click()
    check_matrix(page, home, data, selected)

    page.locator("#guide-copy").click()
    page.wait_for_function("() => window.guideCopiedUrl === location.href")
    shared = page.evaluate("window.guideCopiedUrl")
    page.goto("about:blank")
    page.goto(shared)
    for width in [390, 768, 1280, 320]:
        page.set_viewport_size({"width": width, "height": 820})
        check_matrix(page, home, data, selected)
    page.locator(".language-menu summary").click()
    page.locator(f'[data-language="{other}"]').click()
    expect(page.locator("html")).to_have_attribute("lang", other)
    home = base + LOCALES[other]["path"]
    check_matrix(page, home, data, selected)

    # Removing the first or a middle column keeps the other cities in their original order.
    for city in [SHANGHAI, QUJING, VALENCIA_ES, VALENCIA_VE]:
        page.locator(f'#guide-chips button[data-remove="{city}"]').click()
        selected.remove(city)
        check_matrix(page, home, data, selected)
    page.reload()  # Legacy two-city links must still open directly.
    check_matrix(page, home, data, selected)
    page.locator(f'#guide-chips button[data-remove="{SHENZHEN}"]').click()
    check_city(page, home, KUNMING, data)
    assert parse_qs(urlsplit(page.url).query) == {"city": [KUNMING]}

    # Verify a larger shared group with both long and non-Latin place names.
    many = [QUJING, SHANGHAI, KUNMING, SHENZHEN, "2295", "532900", "7303", "1069", "4459", "522300"]
    page.goto(home + "method.html?cities=" + ",".join(many) + "#ranking-guide")
    check_matrix(page, home, data, many)
    expect(page.locator("#guide-rules")).to_be_visible()
    page.locator("#guide-rules summary").click()
    expect(page.locator("#guide-rules dt")).to_have_count(len(SOURCES))
    # The last column is now in view. Scrolling through the city columns must
    # leave the ranking names fixed, without moving the entire page sideways.
    scroll = page.locator("#guide-scroll")
    first_label = page.locator("[data-guide-key] th").first
    start_x = first_label.bounding_box()["x"]
    start_scroll = scroll.evaluate("el => el.scrollLeft")
    page.locator("#guide-prev").click()
    page.wait_for_function("start => document.getElementById('guide-scroll').scrollLeft < start", arg=start_scroll)
    assert abs(first_label.bounding_box()["x"] - start_x) < 1
    page.locator("#guide-next").click()
    assert page.evaluate("window.scrollX") == 0
    add.click()
    query.fill("Suzhou")
    expect(picker).to_have_value("")
    options = [picker.locator(f'option[value="{cid}"]').text_content() for cid in ("320500", "341300")]
    assert options[0] != options[1], options
    page.locator("#guide-reset").click()
    check_city(page, home, QUJING, data)
    assert parse_qs(urlsplit(page.url).query) == {"city": [QUJING]}
    assert urlsplit(page.url).fragment == "ranking-guide"

    # Mistyped URLs must never silently supply the default example.
    page.goto(home + f"method.html?city2={SHENZHEN}#ranking-guide")
    assert picker.input_value() in ("", SHENZHEN)
    expect(page.locator(f'#guide-chips [data-remove="{KUNMING}"]')).to_have_count(0)
    page.goto(home + "method.html?cities=unknown,0,invalid#ranking-guide")
    expect(picker).to_have_value("")
    expect(page.locator("#guide-table")).to_be_hidden()
    page.goto(home + f"method.html?cities={SHENZHEN},unknown,{SHENZHEN},{QUJING},{KUNMING}#ranking-guide")
    page.locator("#guide-copy").click()
    check_matrix(page, home, data, [SHENZHEN, QUJING, KUNMING])


def check_destinations(page, lang, links):
    """Resolve all six links and check where the selected city actually opens."""
    for key, url in links.items():
        page.goto(url)
        expect(page.locator("html")).to_have_attribute("lang", lang)
        if key in ("original", "li13"):
            expect(page.locator("body")).to_have_attribute("data-annual-method", key)
            expect(page.locator("dialog[open] .annual-pair")).to_be_visible()
        else:
            mode = "comfort" if key.startswith("comfort-") else "windows"
            expect(page.locator(f'#out-mode [data-mode="{mode}"]')).to_have_attribute("aria-pressed", "true")
            expect(page.locator('.annual-purposes a[aria-current="page"]')).to_have_attribute(
                "data-annual-switch", "relocation" if key.endswith("relocation") else "outdoor")
            expect(page.locator(f"#out-details-{KUNMING}")).to_be_visible()
        assert urlsplit(page.url).fragment == f"city-{KUNMING}", page.url
        back = page.locator("dialog[open] .guide-link, .out-detail-content .guide-link")
        expect(back).to_be_visible()
        target = urlsplit(back.evaluate("a => a.href"))
        assert target.path == urlsplit(url).path.split("li-13/")[0].removesuffix("outdoor.html") + "method.html"
        assert target.fragment == "ranking-guide" and parse_qs(target.query)["city"] == [KUNMING]


def check(browser, base):
    city_ids, data = references()
    errors = []
    with browser.new_context() as context:
        # Exercise the copy action without touching the system clipboard.
        context.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
            value: {writeText: async url => { window.guideCopiedUrl = url; }}
        })""")
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        languages = list(LOCALES)
        for lang, other in zip(languages, languages[1:] + languages[:1]):
            home = base + LOCALES[lang]["path"]
            page.set_viewport_size({"width": 1280, "height": 900})
            page.goto(home + f"method.html?city={KUNMING}#ranking-guide")
            expect(page.locator("html")).to_have_attribute("lang", lang)
            links = check_city(page, home, KUNMING, data)
            picker = page.locator("#guide-city")
            options = picker.evaluate("el => [...el.options].filter(o => o.value).map(o => o.value)")
            assert len(options) == len(city_ids) and set(options) == city_ids, lang
            packed = page.locator("#guide-data").evaluate("el => JSON.parse(el.textContent).cities")
            assert set(packed) == city_ids
            assert len({name for name, _, _ in packed.values()}) == len(city_ids), lang
            for cid, (name, aliases, values) in packed.items():
                assert name and aliases
                for key, (rank, score) in zip(SOURCES, values, strict=True):
                    source_rank, source_score = data[key][cid]
                    assert rank == int(source_rank) and abs(score-source_score) < 1e-8, (key, cid)
            page.locator("#guide-query").fill("Qujing")
            check_city(page, home, "530300", data)
            page.locator("#guide-query").fill("no-match-99999")
            expect(page.locator("#guide-empty")).to_be_visible()
            expect(page.locator("#guide-table")).to_be_hidden()
            page.locator("#guide-query").fill("")
            for width, city in [(390, "2295"), (320, SHANGHAI)]:
                page.set_viewport_size({"width": width, "height": 820})
                picker.select_option(city)
                check_city(page, home, city, data)
            page.goto(home + "method.html?choose=1#ranking-guide")
            expect(picker).to_have_value("")
            expect(page.locator("#guide-table")).to_be_hidden()
            page.locator("#guide-query").fill("Shanghai 310000")
            check_city(page, home, SHANGHAI, data)
            check_selection(page, base, lang, other, data)
            check_destinations(page, lang, links)
            print(lang, "verified 689 cities, 1–10 city comparisons at 320/390/768/1280px")
        assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Optional installed Chromium channel")
    parser.add_argument("--url", help="Optional deployed site root")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as runtime, runtime.chromium.launch(channel=args.channel) as browser:
                check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/")
        finally:
            server.shutdown()
