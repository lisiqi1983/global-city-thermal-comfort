"""Build the localized GitHub Pages site from site/templates and site/locales."""
import csv
import hashlib
import json
import re
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

from first_rows import render as render_first_rows
from i18n import CITY_CATALOG_EDITION, LOCALES, build_city_catalogs, fallback_chain, page_label, render_template, runtime_messages

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
PUBLIC = "https://lisiqi1983.github.io/global-city-thermal-comfort/"
PAGES = {"index":"nav.annual", "monthly":"nav.monthly", "seasonal":"nav.seasonal", "night":"nav.night", "method":"nav.method"}
DEFAULT_SLICES = {
    "monthly":"monthly/01.csv", "night":"night/annual.csv",
    "seasonal":"seasonal/preference-2/winter_warmth/local_quarter.csv",
}


def route(page):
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
                                          script("ranking-graphic"), script("explorer"), script("records"), *analytics]),
               "method":bundle("method", [script("language"), script("explorer"), *analytics])}
    with (ROOT / "figures/localization/editions.tsv").open(encoding="utf-8", newline="") as fp:
        editions = {r["iso3"]:r["language"] for r in csv.DictReader(fp, delimiter="\t")}
    # The annual chart, search, country ranks and histogram hydrate with a single deferred resource.
    sources["index"] = bundle("annual", ["const annualCsv=" + json_text(read("data/ranking.csv")),
                                         "const editionLanguages=" + json_text(editions), script("site")])
    for page in DEFAULT_SLICES:
        sources[page] = bundle(page, [script("periods"), script("rank-slice"), script(page)])
    return sources


def navigation(page, lang, translate, messages, prefix):
    nav, switches = [], []
    for target, label in PAGES.items():
        current = ' aria-current="page"' if target == page else ""
        nav.append(f'<a href="{route(target) or "./"}"{current}>{escape(translate(label))}</a>')
    for code, config in LOCALES.items():
        current = ' aria-current="true"' if code == lang else ""
        href = prefix + config["path"] + route(page) or "./"
        switches.append(f'<a data-language="{code}" lang="{code}" dir="{config["dir"]}" hreflang="{code}" href="{href}"{current}>{escape(config["name"])}</a>')
    name = escape(LOCALES[lang]["name"])
    title = escape(messages["navLanguage"])
    return (f'<header><div class="wrap nav"><a class="brand" href="./"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span>{escape(messages["brand"])}</a>'
            f'<nav class="sections-nav" aria-label="{escape(translate("nav.label"))}">{" ".join(nav)}</nav>'
            f'<details class="language-menu"><summary aria-label="{title} · {name}">{name}</summary>'
            f'<nav class="languages" aria-label="{title}">{" ".join(switches)}</nav></details></div></header>')


def graphic_edition(kind):
    return "v1.4.6" if kind == "night" else "v1.4.4"


def metadata(page, lang, title, description, messages):
    url = PUBLIC + LOCALES[lang]["path"] + route(page)
    slug = "annual" if page == "index" else page
    folder = "site/share" if page == "method" else f"site/share/{graphic_edition(slug)}"
    image = PUBLIC + f"{folder}/{lang.lower()}-{slug}.png"
    parts = [f'<link rel="canonical" href="{url}">']
    for code, config in LOCALES.items():
        parts.append(f'<link rel="alternate" hreflang="{code}" href="{PUBLIC}{config["path"]}{route(page)}">')
    parts.append(f'<link rel="alternate" hreflang="x-default" href="{PUBLIC}{route(page)}">')
    alt = messages["shareGraphic"] + " · " + title
    og = {"type":"website", "site_name":"Global City Thermal Comfort", "locale":LOCALES[lang]["og"], "url":url,
          "title":title, "description":description, "image":image, "image:type":"image/png",
          "image:width":"1200", "image:height":"630", "image:alt":alt}
    for key, val in og.items():
        parts.append(f'<meta property="og:{key}" content="{escape(val, quote=True)}">')
    for key, val in {"card":"summary_large_image","title":title,"description":description,"image":image,"image:alt":alt}.items():
        parts.append(f'<meta name="twitter:{key}" content="{escape(val, quote=True)}">')
    return "\n".join(parts)


def build(source, page, lang, places, assets):
    def translate(key):
        return page_label(key, lang)

    config = LOCALES[lang]
    messages = runtime_messages(lang)
    prefix = "../" * config["path"].count("/")
    doc = BeautifulSoup(render_template(source, lang), "html.parser")
    doc.html.attrs.update({"lang":lang, "dir":config["dir"], "data-root":prefix or "./",
                           "data-locale-fallback":" ".join(fallback_chain(lang)[1:])})
    if page != "method":
        doc.html["data-city-catalog"] = f"site/locales/city/{CITY_CATALOG_EDITION}/{lang}.json"
    title = doc.title.get_text(strip=True)
    description = doc.select_one('meta[name="description"]')["content"]
    doc.header.replace_with(BeautifulSoup(navigation(page,lang,translate,messages,prefix), "html.parser").header)
    if page != "method":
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
    styles = ["site"] + ([] if page == "index" else ["periods"]) + ["languages","explorer"]
    style = doc.new_tag("style")
    style.string = "\n".join(read("site/"+name+".css") for name in styles)
    doc.head.append(style)
    if page == "index":
        render_first_rows(doc, ROOT, lang, places, messages)
        # Never present worldwide default rows as a filtered, paged or data-table result.
        style.string += '\nhtml[data-query] :is(#summary,#rows){visibility:hidden}'
        head_script(doc, 'if (["country","q","page","layout"].some(k=>new URLSearchParams(location.search).get(k))) document.documentElement.dataset.query="1";')
    if page in DEFAULT_SLICES:
        url = prefix + "site/rank-data/v1.4.4/" + DEFAULT_SLICES[page]
        head_script(doc, 'if (!location.search) { const p=document.createElement("link");p.rel="preload";p.as="fetch";p.crossOrigin="anonymous";p.href='+json_text(url)+';document.head.append(p); }')
    head_script(doc, json_text(messages), type="application/json", id="locale-messages")
    for name in (["method"] if page=="method" else ["shared",page]):
        doc.head.append(doc.new_tag("script", src=prefix+assets[name], defer=""))
    doc.head.append(BeautifulSoup(metadata(page, lang, title, description,messages), "html.parser"))
    return re.sub(r"\n{3,}", "\n\n", str(doc)).strip() + "\n"


if __name__ == "__main__":
    build_city_catalogs()
    places = json.loads(read("site/locales/places.json"))
    assets = bundles(places)
    for page in PAGES:
        name = page + ".html"
        source = read("site/templates/" + name)
        for code, config in LOCALES.items():
            target = ROOT / config["path"] / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(build(source,page,code,places,assets), encoding="utf-8", newline="\n")
