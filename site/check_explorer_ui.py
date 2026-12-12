"""Check the actual responsive ranking rows and filters against the released seasonal CSV."""
import argparse
import csv
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from build_rank_graphics import Quiet, ROOT


def check_width(page):
    assert page.evaluate("""() => {
      const box=document.querySelector('.tablebox');
      return document.documentElement.scrollWidth<=innerWidth+1 && (!box || box.scrollWidth<=box.clientWidth+1);
    }""")


def check(browser, base):
    errors = []
    page = browser.new_page(viewport={"width":390, "height":844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    with (ROOT / "data/seasonal/preference-2.csv").open(encoding="utf8") as file:
        source = {r["city_id"]:r for r in csv.DictReader(file)
                  if r["aim"]=="summer_coolness" and r["period"]=="local_quarter"}
    page.goto(base+"zh-hans/seasonal.html?aim=summer_coolness", timeout=90000)
    rows=page.locator("#rows tr")
    expect(rows).to_have_count(20, timeout=90000)
    row=rows.first
    expect(row.locator(".place-flag")).to_have_count(1,timeout=60000)
    expected=source[row.get_attribute("data-city-id")]
    assert expected["city"]=="Dublin"
    assert row.locator(".value-number").all_text_contents()==[
        f"{float(expected[key])*100:.1f}%" for key in ("below_target_fraction","target_fraction","above_target_fraction")]
    expect(row.locator('[data-field="score"] .visual-value')).to_have_text(f"{float(expected['comfort_score']):.2f}")
    expect(page.locator(".exposure-key")).to_contain_text("舒适区")
    for width in (320,390,760,768,1024,1440):
        page.set_viewport_size({"width":width,"height":844})
        check_width(page)
        sizes=row.evaluate("""r=>[...r.querySelectorAll('.exposure-bar>span')].map(s=>
          s.getBoundingClientRect().width / s.parentElement.getBoundingClientRect().width)""")
        assert all(abs(size-float(expected[key]))<.006 for size,key in zip(
            sizes, ("below_target_fraction","target_fraction","above_target_fraction")))
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#country").select_option("CHN")
    expect(page.locator("#summary .place-flag")).to_have_count(1)
    expect(row.locator(".place-flag")).to_have_count(0)
    expect(row.locator('[data-field="world"] .visual-value')).to_have_text("23")
    expect(row.locator('[data-field="local"] .visual-value')).to_have_text("1")
    expect(row.locator(".place-meta")).to_contain_text("青海")
    expect(row.locator(".place-meta")).to_contain_text("6月–8月")
    check_width(page)
    ids=rows.evaluate_all("rs=>rs.map(r=>r.dataset.cityId)")
    page.locator('[data-view="data"]').click()
    expect(row.locator('[data-field="coldloss"]')).to_be_visible()
    expect(row.locator('[data-field="exposure"]')).to_be_hidden()
    assert page.locator(".tablebox").evaluate("b=>b.scrollWidth>b.clientWidth")
    page.locator(".language-menu summary").click()
    page.locator('[data-language="es"]').click()
    expect(page.locator("body")).to_have_attribute("data-layout","data")
    expect(rows).to_have_count(20,timeout=90000)
    assert ids==rows.evaluate_all("rs=>rs.map(r=>r.dataset.cityId)")
    page.locator('[data-view="visual"]').click()
    expect(page.locator("#country")).to_have_value("CHN")
    expect(row.locator(".value-number").nth(1)).to_have_text("55,2%")
    page.locator(".advanced-switch").click()
    page.locator("#profile").select_option("baseline")
    expect(page.locator(".exposure-key small")).to_have_text("9–26 °C UTCI",timeout=90000)
    page.locator("#country").select_option("MAC")
    expect(rows).to_have_count(1)
    expect(row.locator(".place-flag")).to_have_count(0)
    expect(page.locator("#summary .place-flag")).to_have_count(0)
    page.goto(base+"night.html", timeout=90000)
    expect(rows).to_have_count(20,timeout=90000)
    expect(row.locator('[data-field="world"] .visual-value')).to_have_text("=1")
    expect(rows.nth(2).locator('[data-field="score"] .visual-value')).to_contain_text("<100.00")
    assert row.locator(".value-number").all_text_contents()==["0.0%","100.0%","0.0%"]
    px=row.locator(".exposure-bar>span").evaluate_all("els=>els.map(e=>e.getBoundingClientRect().width)")
    assert px[0]==px[2]==0 and px[1]>100
    page.locator("#view").select_option("range")
    page.locator("#start").select_option("12")
    page.locator("#end").select_option("2")
    expect(row.locator(".place-meta")).to_contain_text("Dec–Feb")
    check_width(page)
    # These scores round to 100 even at six decimals. The tooltip and the
    # compact row must agree on enough digits to distinguish them from ties.
    for month, city in ((2, "Mogadishu"), (11, "Lubumbashi")):
        page.goto(base+f"night.html?view=month&month={month}&q={city}", timeout=90000)
        expect(rows).to_have_count(1, timeout=90000)
        score = row.locator('[data-field="score"]')
        precise = score.locator(".precise-score").text_content()
        assert 99.999999 < float(precise) < 100
        assert precise in score.get_attribute("title")
    assert not errors, errors
    print("Verified chart rows, fractions, rankings, flags, compact/scoped views, language and data-table state.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--url",help="Public explorer base URL. Defaults to this checkout.")
    args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as engine, engine.chromium.launch(channel=args.channel) as browser:
                check(browser,(args.url or f"http://127.0.0.1:{server.server_port}").rstrip("/")+"/")
        finally:
            server.shutdown()
