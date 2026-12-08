"""Build static Spanish and Chinese pages and the shared navigation/metadata from the English HTML.

Run with Python and beautifulsoup4 after editing the English pages or locales/page-text.tsv.
"""
import csv
import hashlib
import re
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup, Comment

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
PUBLIC = "https://lisiqi1983.github.io/global-city-thermal-comfort/"
LANGS = {"en": ("", "English", "en_US"), "es": ("es/", "Español", "es_ES"),
         "zh-Hans": ("zh-hans/", "简体中文", "zh_CN")}
PAGES = {"index": "Annual", "monthly": "Monthly", "seasonal": "Seasonal", "night": "At night", "method": "Method"}
IMAGE_ALT = {"en":"Share graphic for", "es":"Gráfico para compartir", "zh-Hans":"分享图"}


def route(page):
    return page + ".html" if page != "index" else ""


def language_text():
    with (SITE / "locales/page-text.tsv").open(encoding="utf-8", newline="") as file:
        return {en: {"en":en, "es":es, "zh-Hans":zh} for en, es, zh in list(csv.reader(file, delimiter="\t"))[1:]}


def navigation(page, lang, translate):
    prefix = "../" if lang != "en" else ""
    nav = []
    for target, label in PAGES.items():
        current = ' aria-current="page"' if target == page else ""
        nav.append(f'<a href="{route(target) or "./"}"{current}>{translate(label)}</a>')
    switches = []
    for code, (directory, name, _) in LANGS.items():
        current = ' aria-current="true"' if code == lang else ""
        href = prefix + directory + route(page) or "./"
        switches.append(f'<a data-language="{code}" lang="{code}" hreflang="{code}" href="{href}"{current}>{name}</a>')
    title = {"en":"Language", "es":"Idioma", "zh-Hans":"切换语言"}[lang]
    brand = {"en":"Global City Thermal Comfort", "es":"Confort Térmico Urbano", "zh-Hans":"全球城市热舒适度"}[lang]
    return (f'<header><div class="wrap nav"><a class="brand" href="./"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span>{brand}</a>'
            f'<nav class="sections-nav" aria-label="{translate("Main navigation")}">{" ".join(nav)}</nav>'
            f'<details class="language-menu"><summary aria-label="{title} · {LANGS[lang][1]}">{LANGS[lang][1]}</summary>'
            f'<nav class="languages" aria-label="{title}">{" ".join(switches)}</nav></details></div></header>')


def metadata(page, lang, title, description):
    directory, _, culture = LANGS[lang]
    url = PUBLIC + directory + route(page)
    slug = "annual" if page == "index" else page
    folder = "site/share" if page == "method" else "site/share/v1.4.2"
    image = PUBLIC + f"{folder}/{lang.lower()}-{slug}.png"
    parts = [f'<link rel="canonical" href="{url}">']
    for code, (folder, _, _) in LANGS.items():
        parts.append(f'<link rel="alternate" hreflang="{code}" href="{PUBLIC}{folder}{route(page)}">')
    parts.append(f'<link rel="alternate" hreflang="x-default" href="{PUBLIC}{route(page)}">')
    alt = f"{IMAGE_ALT[lang]} · {title}"
    og = {"type":"website","site_name":"Global City Thermal Comfort","locale":culture,"url":url,
          "title":title,"description":description,"image":image,"image:type":"image/png",
          "image:width":"1200","image:height":"630","image:alt":alt}
    for key, val in og.items():
        parts.append(f'<meta property="og:{key}" content="{escape(val, quote=True)}">')
    for key, val in {"card":"summary_large_image","title":title,"description":description,"image":image,"image:alt":alt}.items():
        parts.append(f'<meta name="twitter:{key}" content="{escape(val, quote=True)}">')
    return "\n".join(parts)


def build(source, page, lang, translations):
    def translate(value):
        return translations.get(value, {}).get(lang, value)

    doc = BeautifulSoup(source, "html.parser")
    title = translate(doc.title.string.strip())
    description = translate(doc.select_one('meta[name="description"]')["content"])
    doc.html["lang"] = lang
    doc.title.string = title
    doc.select_one('meta[name="description"]')["content"] = description
    for tag in doc.select('meta[property^="og:"],meta[name^="twitter:"],link[rel="canonical"],link[hreflang],script[src*="language.js"],script[src*="explorer.js"],script[src*="ranking-graphic.js"],#ranking-graphic,link[href*="languages.css"],link[href*="explorer.css"]'):
        tag.decompose()
    for tag in doc.body.find_all(string=True):
        if isinstance(tag, Comment) or tag.find_parent("header"):
            continue
        key = tag.strip()
        if key in translations:
            tag.replace_with(str(tag).replace(key, translate(key)))
    for tag in doc.body.select("[placeholder],[aria-label],[alt]"):
        for attr in ("placeholder", "aria-label", "alt"):
            if attr in tag.attrs:
                tag[attr] = translate(tag[attr])
    doc.header.replace_with(BeautifulSoup(navigation(page, lang, translate), "html.parser").header)
    for link in doc.select("main a[href]"):
        if "/METHODS.md" in link["href"] and page not in ("method", "night"):
            suffix = {"monthly":"#monthly","seasonal":"#seasonal"}.get(page, "")
            link["href"] = "method.html" + suffix
    prefix = "../" if lang != "en" else ""
    language_script = doc.new_tag("script", src="site/language.js", defer="")
    existing = doc.head.find("script")
    if existing:
        existing.insert_before(language_script)
    else:
        doc.head.append(language_script)
    explorer = doc.new_tag("script", src="site/explorer.js", defer="")
    language_script.insert_after(explorer)
    if page != "method":
        graphic = doc.new_tag("script", src="site/ranking-graphic.js", defer="")
        language_script.insert_after(graphic)
        kind = "annual" if page == "index" else page
        panel = BeautifulSoup(f'<details id="ranking-graphic" data-kind="{kind}" hidden>'
            f'<summary>{translate("Chart this page of results")}</summary><div>'
            f'<button type="button">{translate("Download chart (PNG)")}</button></div>'
            f'<canvas role="img"></canvas></details>', "html.parser").details
        doc.select_one(".view-tools").append(panel)
    doc.head.append(doc.new_tag("link", rel="stylesheet", href="site/languages.css"))
    doc.head.append(doc.new_tag("link", rel="stylesheet", href="site/explorer.css"))
    for tag in doc.select("[href],[src]"):
        attr = "href" if "href" in tag.attrs else "src"
        value = tag[attr]
        if value.startswith("site/") and value.split("?")[0].endswith((".js", ".css")):
            path = value.split("?")[0]
            checksum = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:10]
            value = f"{path}?v={checksum}"
        if value.startswith(("site/","data/","figures/","es/quito-bogota-lima/")):
            tag[attr] = prefix + value
    doc.head.append(BeautifulSoup(metadata(page, lang, title, description), "html.parser"))
    return re.sub(r"\n{3,}", "\n\n", str(doc)).strip() + "\n"


if __name__ == "__main__":
    texts = language_text()
    for page in PAGES:
        name = page + ".html"
        original = (ROOT / name).read_text(encoding="utf-8")
        for lang, (folder, _, _) in LANGS.items():
            target = ROOT / folder / name
            target.parent.mkdir(exist_ok=True)
            target.write_text(build(original, page, lang, texts), encoding="utf-8", newline="\n")
