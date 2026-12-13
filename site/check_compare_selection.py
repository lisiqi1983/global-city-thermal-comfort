"""Exercise cross-ranking city checkboxes and the six-ranking comparison in Chromium."""
import argparse
import re
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from check_outdoor_custom import OUTDOOR, THERMAL, Quiet, ROOT, ROWS, rows_from
from i18n import LOCALES, runtime_messages

KUNMING, QUJING, SHANGHAI, SHENZHEN = "530100", "530300", "310000", "440300"
CHECK = "input.compare-check"
TOP = ".hero .guide-link, .intro .guide-link"


def box(page, city):
    return page.locator(f'{ROWS}[data-city-id="{city}"] {CHECK}')


def check_link(link, home, selected):
    if len(selected) > 2:
        query = {"cities": [",".join(selected)]}
    elif selected:
        query = {"city": selected[:1]}
        if len(selected) == 2:
            query["city2"] = selected[1:]
    else:
        query = {"choose": ["1"]}
    target = urlsplit(link.evaluate("a => a.href"))
    assert target._replace(query="", fragment="").geturl() == home + "method.html", target
    assert parse_qs(target.query) == query and target.fragment == "ranking-guide", (query, target)


def check_selection(page, home, selected):
    """Selection order is the order of clicks, independent of row order or filters."""
    rows = page.locator(ROWS)
    expect(rows.first.locator(CHECK)).to_be_visible()
    assert rows.evaluate_all("""(rows, ids) => rows.every(row => {
        const boxes = row.querySelectorAll('input.compare-check[type=checkbox]');
        return boxes.length === 1 && boxes[0].checked === ids.includes(row.dataset.cityId);
    })""", selected), (page.url, selected)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url
    bar = page.locator("#compare-bar")
    if selected:
        expect(bar).to_be_visible()
        expect(page.locator("#compare-count")).to_contain_text(str(len(selected)))
        expect(page.locator("#compare-open")).to_be_in_viewport()
        assert bar.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url
        for selector in (TOP, "#compare-open"):
            check_link(page.locator(selector), home, selected)
    else:
        expect(bar).to_be_hidden()


def check_matrix(page, home, selected, selector, edit=False):
    source = page.url
    page.locator(selector).click()
    expect(page.locator("#guide-table")).to_be_visible()
    expect(page.locator(".guide-comparison")).to_have_count(len(selected) * 6)
    assert page.locator("#guide-results tr").evaluate_all("""rows => rows.map(row =>
        [...row.querySelectorAll('a.guide-comparison')].map(a => a.dataset.city))""") == [selected] * 6
    if edit:
        page.locator("#guide-add").click()
        page.locator("#guide-query").fill("532900")
        page.locator("#guide-query").press("Enter")
        page.locator("#guide-cancel").click()
        page.locator(f'#guide-chips button[data-remove="{KUNMING}"]').click()
        selected = [cid for cid in selected if cid != KUNMING] + ["532900"]
        expect(page.locator(".guide-comparison")).to_have_count(len(selected) * 6)
    page.go_back()
    expect(page).to_have_url(source)
    check_selection(page, home, selected)


def check_paging(page, home):
    page.goto(home)
    check_selection(page, home, [])
    check_link(page.locator(TOP), home, [])
    rows = page.locator(ROWS)
    first = rows.first.get_attribute("data-city-id")
    original = page.url
    checkbox = box(page, first)
    expect(checkbox).to_have_accessible_name(re.compile(r"\S"))
    checkbox.focus()
    page.keyboard.press("Space")
    check_selection(page, home, [first])
    expect(page.locator("dialog[open]")).to_have_count(0)
    assert page.url == original
    page.locator("#next").click()
    expect(checkbox).to_have_count(0)
    second = rows.first.get_attribute("data-city-id")
    box(page, second).check()
    check_selection(page, home, [first, second])
    page.locator("#prev").click()
    expect(checkbox).to_be_checked()
    page.locator('[data-view="data"]').click()
    expect(page.locator("body")).to_have_attribute("data-layout", "data")
    check_selection(page, home, [first, second])
    page.reload()
    check_selection(page, home, [first, second])
    check_matrix(page, home, [first, second], "#compare-open")
    checkbox.uncheck()
    check_selection(page, home, [second])
    page.locator("#compare-clear").click()
    check_selection(page, home, [])


def check_families(page, base, lang, other):
    home = base + LOCALES[lang]["path"]
    check_paging(page, home)
    selected = []
    for route, term, city in (("li-13/", "Qujing", QUJING), ("monthly.html", "Kunming", KUNMING),
                              ("seasonal.html", "Shanghai", SHANGHAI), ("night.html", "Shenzhen", SHENZHEN)):
        if route == "li-13/":
            page.locator('[data-annual-switch="li13"]').click()
        else:
            page.locator(f'.sections-nav a[href$="{route}"]').click()
        expect(page.locator(f"{ROWS} {CHECK}").first).to_be_visible()
        if route == "monthly.html":
            page.locator("#month").select_option("7")
        page.locator("#query, #search").fill(term)
        checkbox = box(page, city)
        expect(checkbox).to_be_visible()
        prefix = runtime_messages(lang)["compare.pick"].split("{city}")[0]
        expect(checkbox).to_have_accessible_name(re.compile("^" + re.escape(prefix)))
        check_selection(page, home, selected)
        if not selected:
            check_link(page.locator(TOP), home, [city])
        checkbox.check()
        selected.append(city)
        check_selection(page, home, selected)
        expect(page.locator("dialog[open]")).to_have_count(0)
    # A city detail link always targets its own city, even with several selected.
    page.locator("#rows .city-link").click()
    dialog = page.locator("dialog[open] .guide-link")
    expect(dialog).to_be_visible()
    check_link(dialog, home, [SHENZHEN])
    page.keyboard.press("Escape")
    expect(page.locator("dialog[open]")).to_have_count(0)
    check_matrix(page, home, selected, TOP)

    # An unrelated comparison opened in this tab must not replace the checked cities.
    page.goto(home + "method.html?city=530100&city2=530300#ranking-guide")
    page.locator(f'#guide-chips button[data-remove="{QUJING}"]').click()
    expect(page.locator("#guide-city")).to_have_value(KUNMING)
    page.go_back()
    check_selection(page, home, selected)

    page.locator(".language-menu summary").click()
    page.locator(f'[data-language="{other}"]').click()
    expect(page.locator("html")).to_have_attribute("lang", other)
    home = base + LOCALES[other]["path"]
    check_selection(page, home, selected)
    page.locator("#query").fill("no_such_city")
    expect(page.locator(ROWS)).to_have_count(0)
    check_link(page.locator("#compare-open"), home, selected)
    page.locator("#compare-toggle").click()
    remove = page.locator('#compare-list button[data-remove]')
    expect(remove).to_have_count(len(selected))
    assert remove.evaluate_all("buttons => buttons.map(b => b.dataset.remove)") == selected
    page.locator(f'#compare-list button[data-remove="{KUNMING}"]').click()
    selected.remove(KUNMING)
    expect(page.locator("#compare-list")).to_be_visible()
    expect(remove).to_have_count(len(selected))
    page.keyboard.press("Escape")
    expect(page.locator("#compare-list")).to_be_hidden()
    expect(page.locator("#compare-toggle")).to_be_focused()
    check_link(page.locator("#compare-open"), home, selected)

    page.goto(home + "outdoor.html?q=Kunming")
    expect(box(page, KUNMING)).not_to_be_checked()
    box(page, KUNMING).check()
    selected.append(KUNMING)
    check_selection(page, home, selected)
    page.locator('[data-annual-switch="relocation"]').click()
    expect(page.locator("#month")).to_be_hidden()
    page.locator('#out-mode button[data-mode="comfort"]').click()
    expect(page.locator('#out-mode button[data-mode="comfort"]')).to_have_attribute("aria-pressed", "true")
    check_selection(page, home, selected)
    page.locator("#rows .city-link").click()
    details = page.locator(".out-detail-content .guide-link")
    expect(details).to_be_visible()
    check_link(details, home, [KUNMING])
    check_selection(page, home, selected)

    # The checked list must not act as a CSV filter or leak into the ranking URL.
    page.goto(home + "custom/?low=13&slope=steep&q=Kunming")
    check_selection(page, home, selected)
    box(page, KUNMING).uncheck()
    selected.remove(KUNMING)
    source = page.url
    for button, size in (("#custom-csv", 689), ("#custom-filtered-csv", 1)):
        with page.expect_download() as event:
            page.locator(button).click()
        records = rows_from(event.value.path())
        assert len(records) == size
        if size == 1:
            assert records[0]["city_id"] == KUNMING
    page.locator("#custom-share").click()
    page.wait_for_function("url => window.sharedRanking === url", arg=source)
    assert parse_qs(urlsplit(source).query) == {"low":["13"], "slope":["steep"], "q":["Kunming"]}
    page.locator(OUTDOOR).click()
    expect(page.locator("#rows .env-impacts")).to_have_count(1)
    check_selection(page, home, selected)
    box(page, KUNMING).check()
    selected.append(KUNMING)
    page.locator(THERMAL).click()
    expect(page.locator("#rows .env-impacts")).to_have_count(0)
    check_selection(page, home, selected)
    check_matrix(page, home, selected, "#compare-open", edit=True)
    expect(box(page, KUNMING)).not_to_be_checked()
    page.locator("#compare-clear").click()
    check_selection(page, home, [])
    check_link(page.locator(TOP), home, [KUNMING])
    page.reload()
    check_selection(page, home, [])


def check_storage_fallback(browser, base, errors):
    # Blocking storage should not break selection, rerenders or the destination URL.
    with browser.new_context(viewport={"width":390, "height":844}) as context:
        context.add_init_script("""Object.defineProperty(window, "sessionStorage", {
            get() { throw new DOMException("Unavailable", "SecurityError"); }
        })""")
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "?q=Kunming")
        box(page, KUNMING).check()
        page.locator("#search").fill("Qujing")
        box(page, QUJING).check()
        check_selection(page, base, [KUNMING, QUJING])
        page.locator("#compare-open").click()
        expect(page.locator(".guide-comparison")).to_have_count(12)


def check(browser, base):
    errors = []
    languages = list(LOCALES)
    for lang, other, width in zip(languages, languages[1:] + languages[:1], (1280, 320, 390)):
        with browser.new_context(viewport={"width":width, "height":844}) as context:
            context.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                value: {writeText: async url => { window.sharedRanking = url; }}
            })""")
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            check_families(page, base, lang, other)
            print(lang, width, "verified selection across rankings, filters, paging, language and exports.", flush=True)
    check_storage_fallback(browser, base, errors)
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Installed Chromium channel, e.g. chrome")
    parser.add_argument("--url", help="Public site root. Defaults to the local checkout.")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as runtime, runtime.chromium.launch(channel=args.channel) as browser:
                check(browser, (args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/") + "/")
        finally:
            server.shutdown()
