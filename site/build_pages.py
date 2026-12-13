"""Build the localized GitHub Pages site from site/templates and site/locales."""
import csv
import hashlib
import json
import re
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

from first_rows import render as render_first_rows
from custom_fast import annual_13, build_full_period
from outdoor_data import build_outdoor_data
from ranking_guide import city_comparisons, render_guide
from i18n import CITY_CATALOG_EDITION, LOCALES, build_city_catalogs, fallback_chain, page_label, page_text, render_template, runtime_messages

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
PUBLIC = "https://lisiqi1983.github.io/global-city-thermal-comfort/"
PAGES = {"index":"nav.annual", "monthly":"nav.monthly", "seasonal":"nav.seasonal", "night":"nav.night", "custom":"nav.custom", "method":"nav.method"}
ANNUAL_FILES = {"index":"data/ranking.csv", "li13":"data/li13/v1/ranking.csv"}
DEFAULT_SLICES = {
    "monthly":"monthly/01.csv", "night":"night/annual.csv",
    "seasonal":"seasonal/preference-2/winter_warmth/local_quarter.csv",
}


def route(page):
    if page == "li13":
        return "li-13/"
    if page == "custom":
        return "custom/"
    return "" if page == "index" else page + ".html"


def head_script(doc, source, **attrs):
    script = doc.new_tag("script", attrs=attrs)
    script.string = source
    doc.head.append(script)


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def bundle(name, parts):
    directory = SITE / "bundles"
    directory.mkdir(exist_ok=True)
    contents = "\n;\n".join(part.rstrip() for part in parts) + "\n"
    path = directory / (name + ".js")
    path.write_text(contents, encoding="utf-8", newline="\n")
    digest = hashlib.sha256(contents.encode()).hexdigest()[:12]
    return f"site/bundles/{name}.js?v={digest}"


def bundles(places):
    script = lambda name: read("site/" + name + ".js")
    analytics = ["const analyticsConfig=" + json_text(json.loads(read("site/analytics-config.json"))), script("analytics")]
    sources = {"shared":bundle("shared", ["const webPlaces=" + json_text(places), script("language"),
                                          script("compare-rows"), script("ranking-graphic"), script("explorer"), script("records"), *analytics]),
               "method":bundle("method", [script("language"), script("explorer"), script("ranking-guide"), *analytics])}
    with (ROOT / "figures/localization/editions.tsv").open(encoding="utf-8", newline="") as fp:
        editions = {r["iso3"]:r["language"] for r in csv.DictReader(fp, delimiter="\t")}
    # The annual chart, search, country ranks and histogram hydrate with a single deferred resource.
    for page, file in ANNUAL_FILES.items():
        sources[page] = bundle("annual" if page == "index" else "li13",
                               ["const annualCsv=" + json_text(read(file)),
                                "const editionLanguages=" + json_text(editions), script("site")])
    build_full_period()
    sources["city"] = bundle("city-detail", [
        "const cityComparison=" + json_text(city_comparisons()), script("city-detail")])
    sources["custom"] = bundle("custom", [
        "const annualCsv=" + json_text(read("data/ranking.csv")),
        "const annual13=" + json_text(annual_13()),
        script("outdoor-custom"), script("custom")])
    sources["outdoor"] = bundle("outdoor", [
        "const outdoorDataVersion=" + json_text(build_outdoor_data()), script("outdoor")])
    for page in DEFAULT_SLICES:
        sources[page] = bundle(page, [script("periods"), script("rank-slice"), script(page)])
    return sources


def navigation(page, lang, translate, messages, prefix):
    nav, switches = [], []
    local = "../" if page in ("li13", "custom") else ""
    for target, label in PAGES.items():
        current = ' aria-current="page"' if target == page or (page in ("li13", "outdoor") and target == "index") else ""
        href = "./" if target == page == "custom" else (local + route(target) or "./")
        nav.append(f'<a href="{href}"{current}>{escape(translate(label))}</a>')
    for code, config in LOCALES.items():
        current = ' aria-current="true"' if code == lang else ""
        href = prefix + config["path"] + route(page) or "./"
        switches.append(f'<a data-language="{code}" lang="{code}" dir="{config["dir"]}" hreflang="{code}" href="{href}"{current}>{escape(config["name"])}</a>')
    name = escape(LOCALES[lang]["name"])
    title = escape(messages["navLanguage"])
    return (f'<header><div class="wrap nav"><a class="brand" href="{local or "./"}"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span>{escape(messages["brand"])}</a>'
            f'<nav class="sections-nav" aria-label="{escape(translate("nav.label"))}">{" ".join(nav)}</nav>'
            f'<details class="language-menu"><summary aria-label="{title} · {name}">{name}</summary>'
            f'<nav class="languages" aria-label="{title}">{" ".join(switches)}</nav></details></div></header>')


def graphic_edition(kind):
    if kind == "li13":
        return "v1.5.0"
    if kind == "custom":
        return "v1.5.1"
    return "v1.4.6" if kind == "night" else "v1.4.4"


def metadata(page, lang, title, description, messages):
    url = PUBLIC + LOCALES[lang]["path"] + route(page)
    slug = "annual" if page in ("index", "custom") else page
    folder = "site/share" if page in ("method", "outdoor") else f"site/share/{graphic_edition(slug)}"
    image = PUBLIC + f"{folder}/{lang.lower()}-{slug}.png"
    parts = [f'<link rel="canonical" href="{url}">']
    for code, config in LOCALES.items():
        parts.append(f'<link rel="alternate" hreflang="{code}" href="{PUBLIC}{config["path"]}{route(page)}">')
    parts.append(f'<link rel="alternate" hreflang="x-default" href="{PUBLIC}{route(page)}">')
    alt = messages["shareGraphic"] + " · " + title
    og = {"type":"website", "site_name":"Global City Thermal Comfort", "locale":LOCALES[lang]["og"], "url":url,
          "title":title, "description":description}
    twitter = {"card":"summary","title":title,"description":description}
    if page != "outdoor":
        og.update({"image":image, "image:type":"image/png", "image:width":"1200", "image:height":"630", "image:alt":alt})
        twitter.update({"card":"summary_large_image","image":image,"image:alt":alt})
    for key, val in og.items():
        parts.append(f'<meta property="og:{key}" content="{escape(val, quote=True)}">')
    for key, val in twitter.items():
        parts.append(f'<meta name="twitter:{key}" content="{escape(val, quote=True)}">')
    return "\n".join(parts)


def annual_purposes(doc, page, translate):
    """Keep the same three destinations above the two methods for each purpose."""
    menu = doc.select_one(".hero-actions")
    menu.clear()
    menu["class"] = ["annual-purposes"]
    menu["role"] = "group"
    menu["aria-label"] = translate("annual.purpose")
    local = "../" if page == "li13" else ""
    thermal = page in ANNUAL_FILES
    for key, href, label in [("thermal" if thermal else "index", "#rankings" if thermal else "./", "annual.thermal"),
                             ("outdoor", local + "outdoor.html", "annual.travel"),
                             ("relocation", local + "outdoor.html?profile=relocation", "annual.move")]:
        link = doc.new_tag("a", href=href, attrs={"data-annual-switch":key})
        link.string = translate(label)
        if key == ("thermal" if thermal else "outdoor"):
            link["aria-current"] = "page"
        menu.append(link)


def annual_controls(doc, page, lang, translate, messages):
    subroute = page in ("li13", "custom")
    li13 = page == "li13"
    custom = page == "custom"
    local = "../" if subroute else ""
    doc.body["data-annual-method"] = "custom" if custom else ("li13" if li13 else "original")
    doc.body["data-locale-root"] = local or "./"
    menu = doc.select_one(".hero-actions")
    if not custom:
        methods = doc.new_tag("div", attrs={"class":"annual-methods", "role":"group",
                                           "aria-label":translate("li.switchLabel")})
        for key, href, label in [("index", local or "./", "li.original"),
                                 ("li13", "./" if li13 else "li-13/", "li.short")]:
            link = doc.new_tag("a", href=href, attrs={"data-annual-switch":key})
            link.string = translate(label)
            if key == page:
                link["aria-current"] = "page"
            methods.append(link)
        title = doc.select_one("#rank-title")
        title["class"] = ["sr"]
        title.insert_after(methods)
        sublinks = doc.new_tag("div", attrs={"class":"hero-sublinks"})
        compare = doc.new_tag("a", href=local + "method.html#annual-methods", attrs={"class":"compare-methods"})
        compare.string = translate("li.compare")
        download = doc.new_tag("a", href="#charts")
        download.string = translate("annual.download")
        custom_entry = doc.new_tag("a", href=local + "custom/", attrs={"class":"custom-entry", "data-preserve-filter":""})
        custom_entry.string = translate("annual.customLink")
        sublinks.extend([compare, download, custom_entry])
        menu.insert_after(sublinks)
    doc.select_one(".lead").string = translate("custom.lead" if custom else ("li.lead" if li13 else "li.baseLead"))
    band = doc.new_tag("small")
    band.string = "13–26 °C UTCI" if li13 else "9–26 °C UTCI"
    doc.select_one(".exposure-key").append(band)
    if custom:
        hero = doc.select_one(".hero")
        hero["class"] = ["intro"]
        hero.attrs.pop("aria-labelledby", None)
        map_panel = hero.select_one(".map-panel")
        if map_panel:
            if lead := map_panel.select_one(".lead"):
                map_panel.insert_before(lead)
            map_panel.decompose()
        menu.decompose()
        if hero.div:
            hero.div.unwrap()
        period = hero.select_one(".period")
        if period and period.contents:
            first_text = str(period.contents[0])
            if "2006–2025" in first_text:
                years_tag = doc.new_tag("time", id="custom-hero-years")
                years_tag.string = "2006–2025"
                period.contents[0].replace_with(years_tag)
                years_tag.insert_after(first_text.replace("2006–2025", "", 1))
        doc.h1.string = translate("custom.title")
        controls = doc.new_tag("section", id="custom-controls", attrs={"class":"custom-panel", "aria-label":messages["custom.controlsLabel"]})
        progress = doc.new_tag("span", attrs={"role":"status", "aria-busy":"true"})
        progress.string = messages["custom.loadingData"]
        controls.append(progress)
        doc.select_one("#rankings .filters").insert_before(controls)
        doc.select_one("#rankings .view-switch").insert_after(doc.select_one("#summary"))
        charts = doc.select_one("#charts")
        if charts:
            charts.decompose()
        head_csv = doc.select_one("#rankings .sectionhead a")
        if head_csv:
            actions = doc.new_tag("div", attrs={"class":"sectionhead-actions"})
            share_btn = doc.new_tag("button", type="button", id="custom-share", attrs={"class":"head-action-btn"})
            share_btn.string = messages["custom.shareLink"]
            csv_btn = doc.new_tag("button", type="button", id="custom-csv", attrs={"class":"head-action-btn head-csv-btn", "disabled":""})
            csv_btn.string = translate("custom.csv")
            filtered = doc.new_tag("button", type="button", id="custom-filtered-csv",
                                   attrs={"class":"head-action-btn head-csv-btn", "hidden":"", "disabled":""})
            actions.extend([share_btn, filtered, csv_btn])
            head_csv.replace_with(actions)
        for link in doc.select('a[href="method.html"]'):
            link["href"] = "../method.html#annual-methods"
        return
    if not li13:
        return
    doc.h1.string = translate("li.title")
    chart = doc.select_one("#charts .chart-layout")
    stem = lang.lower() + "-li13.png"
    poster = "figures/editions/v1.5.0/" + stem
    thumb = "site/share/v1.5.0/" + stem
    chart.replace_with(BeautifulSoup(
        f'<div class="li13-downloads"><a href="{poster}" download>{escape(translate("li.card"))}</a>'
        f'<a href="data/li13/v1/comparison.csv" download>{escape(translate("li.pairedCsv"))}</a>'
        f'<a href="{poster}"><img alt="{escape(translate("li.title"), quote=True)}" width="1200" height="630" loading="lazy" src="{thumb}"/></a></div>',
        "html.parser").div)
    for link in doc.select('a[href="data/ranking.csv"]'):
        link["href"] = ANNUAL_FILES[page]
        link["download"] = "li13-annual-ranking.csv"
    fallback = doc.select_one('noscript a[href^="figures/"]')
    fallback["href"] = poster
    fallback.string = translate("li.card")
    doc.select_one('a[href="zh-hans/kunming-qujing/"]').string = translate("li.yunnan")
    for link in doc.select('a[href="method.html"]'):
        link["href"] = "../method.html#annual-methods"


def build(source, page, lang, places, assets):
    def translate(key):
        return page_label(key, lang)

    config = LOCALES[lang]
    messages = runtime_messages(lang)
    prefix = "../" * (config["path"] + route(page)).count("/")
    annual_like = page in ANNUAL_FILES or page == "custom"
    if page in ("li13", "custom"):
        replaces = (
            {"annual.title":"li.title", "annual.caption":"li.title",
             "annual.description":"li.description", "annual.fullCsv":"li.csv",
             "annual.credit":"li.credit", "rankings.comfortHours":"li.bandHours",
             "annual.perfectExplanation":"li.perfect", "annual.metricExplanation":"li.metrics"}
            if page == "li13" else
            {"annual.title":"custom.title", "annual.caption":"custom.title",
             "annual.description":"custom.description", "annual.fullCsv":"custom.csv",
             "annual.credit":"custom.credit", "rankings.comfortHours":"custom.bandHours",
             "annual.perfectExplanation":"custom.perfect", "annual.metricExplanation":"custom.metrics"}
        )
        for old, new in replaces.items():
            source = source.replace("{{msg:" + old + "}}", "{{msg:" + new + "}}")
    doc = BeautifulSoup(render_template(source, lang), "html.parser")
    if annual_like:
        annual_controls(doc, page, lang, translate, messages)
    if page in ANNUAL_FILES or page == "outdoor":
        annual_purposes(doc, page, translate)
    if page != "method":
        local = "../" if page in ("li13", "custom") else ""
        guide = doc.new_tag("a", href=local + "method.html#ranking-guide", attrs={"class":"guide-link"})
        guide.string = translate("guide.link")
        if page in ANNUAL_FILES:
            sublinks = doc.select_one(".hero-sublinks")
            sublinks.insert(0, guide)
        else:
            links = doc.select_one(".intro .links")
            if links is None:
                links = doc.new_tag("p", attrs={"class":"links"})
                doc.select_one(".intro").append(links)
            links.append(guide)
    doc.html.attrs.update({"lang":lang, "dir":config["dir"], "data-root":prefix or "./",
                           "data-locale-fallback":" ".join(fallback_chain(lang)[1:])})
    if page != "method":
        doc.html["data-city-catalog"] = f"site/locales/city/{CITY_CATALOG_EDITION}/{lang}.json"
        doc.html["data-city-module"] = assets["city"]
    title = doc.title.get_text(strip=True)
    description = doc.select_one('meta[name="description"]')["content"]
    doc.header.replace_with(BeautifulSoup(navigation(page,lang,translate,messages,prefix), "html.parser").header)
    if page not in ("method", "outdoor"):
        kind = "annual" if page == "index" else page
        panel = BeautifulSoup(f'<details id="ranking-graphic" data-kind="{kind}" data-art-edition="{graphic_edition(kind)}" hidden>'
            f'<summary>{translate("chart.show")}</summary><div>'
            f'<button type="button">{translate("chart.download")}</button></div>'
            f'<canvas role="img"></canvas></details>', "html.parser").details
        doc.select_one(".view-tools").append(panel)
    for tag in doc.select("[href],[src],[data-src]"):
        for attr in ("href", "src", "data-src"):
            value = tag.get(attr,"")
            if value.startswith(("site/","data/","figures/","es/quito-bogota-lima/","cape-town-durban/","zh-hans/kunming-qujing/")):
                tag[attr] = prefix + value
    styles = ["site"] + ([] if annual_like else ["periods"]) + ["languages","explorer"]
    if annual_like or page in ("method", "outdoor"):
        styles.append("annual-methods")
    if page == "custom":
        styles.append("custom")
    if page == "outdoor":
        styles.append("outdoor")
    if page == "method":
        styles.append("ranking-guide")
        # A direct link must not briefly show the example city while JS loads.
        head_script(doc, 'if(location.search) document.documentElement.dataset.guideQuery="1";')
        head_script(doc, json_text(render_guide(doc, lang, places, translate)),
                    type="application/json", id="guide-data")
    if page != "method":
        styles.extend(["weather", "compare-rows", "compare-bar"])
        bar = render_template(read("site/templates/compare-bar.html"), lang)
        doc.body.append(BeautifulSoup(bar, "html.parser").aside)
    if page == "outdoor" or page in DEFAULT_SLICES:
        doc.select_one("#summary")["aria-busy"] = "true"
    style = doc.new_tag("style")
    style.string = "\n".join(read("site/"+name+".css") for name in styles)
    doc.head.append(style)
    if annual_like:
        render_first_rows(doc, ROOT / ANNUAL_FILES.get(page, "data/ranking.csv"), lang, places, messages)
        # Never present worldwide default rows as a filtered, paged or data-table result.
        style.string += '\nhtml[data-query] :is(#summary,#rows){visibility:hidden}'
        keys = ["country","q","page","layout"] + (["environment","duration","low","high","unit","display","start","end","cw","hw","slope","years"] if page == "custom" else [])
        head_script(doc, f'if ({json.dumps(keys)}.some(k=>new URLSearchParams(location.search).get(k))) document.documentElement.dataset.query="1";')
    if page in DEFAULT_SLICES:
        url = prefix + "site/rank-data/v1.4.4/" + DEFAULT_SLICES[page]
        head_script(doc, 'if (!location.search) { const p=document.createElement("link");p.rel="preload";p.as="fetch";p.crossOrigin="anonymous";p.href='+json_text(url)+';document.head.append(p); }')
    if page == "custom":
        # Preload only unambiguous links. Legacy or off-grid inputs are resolved in custom.js.
        base = json_text(prefix + "site/custom-data/outdoor-v1/")
        head_script(doc, """{
          const q = new URLSearchParams(location.search);
          if (/^[0-7]$/.test(q.get("environment"))) {
            const names = ["cells.json"];
            const lo = Number(q.get("low") ?? (q.has("high") ? 9 : 13)), hi = Number(q.get("high") ?? 26);
            if (q.get("unit") !== "F" && lo >= 6 && lo <= 22 && hi >= 18 && hi <= 30 &&
                hi-lo >= 3 && Number.isInteger(lo*2) && Number.isInteger(hi*2)) {
              if (lo !== 13 || hi !== 26 || /^[234]$/.test(q.get("duration"))) {
                names.push("windows/calendar.zbin", "windows/"+Math.floor(lo)+"-"+Math.floor(hi)+".zbin");
              } else if ((q.get("years")||"2006-2025")==="2006-2025") names.push("opportunities-2006-2025.zbin");
            }
            for (const name of names) {
              const p=document.createElement("link");
              p.rel="preload";p.as="fetch";p.crossOrigin="anonymous";p.href=""" + base + """+name;
              document.head.append(p);
            }
          }
        }""")
    if page == "outdoor":
        labels = {key.removeprefix("out.field."): value[lang] for key, value in page_text().items()
                  if key.startswith("out.field.")}
        head_script(doc, json_text(labels), type="application/json", id="outdoor-labels")
    head_script(doc, json_text(messages), type="application/json", id="locale-messages")
    for name in (["method"] if page=="method" else ["shared",page]):
        doc.head.append(doc.new_tag("script", src=prefix+assets[name], defer=""))
    doc.head.append(BeautifulSoup(metadata(page, lang, title, description,messages), "html.parser"))
    return re.sub(r"\n{3,}", "\n\n", str(doc)).strip() + "\n"


if __name__ == "__main__":
    build_city_catalogs()
    places = json.loads(read("site/locales/places.json"))
    assets = bundles(places)
    for page in [*PAGES, "li13", "outdoor"]:
        name = "index.html" if page in ("li13", "custom") else page + ".html"
        source = read("site/templates/" + name)
        for code, config in LOCALES.items():
            sub = "li-13" if page == "li13" else ("custom" if page == "custom" else "")
            target = ROOT / config["path"] / sub / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(build(source,page,code,places,assets), encoding="utf-8", newline="\n")
