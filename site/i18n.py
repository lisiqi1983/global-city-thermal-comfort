"""Locale registry and checked catalogs used by the static Pages build."""
import csv
import json
import re
from collections import Counter
from functools import lru_cache
from html import escape
from pathlib import Path

LOCALE_DIR = Path(__file__).resolve().parent / "locales"
LOCALES = json.loads((LOCALE_DIR / "languages.json").read_text(encoding="utf-8"))
DEFAULT_LOCALE = "en"
CITY_CATALOG_EDITION = "v1.4.7"
PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z_0-9]*)\}")


def fallback_chain(code):
    """Prefer an explicit fallback, then a registered parent, then English."""
    chain = []
    while code:
        if code in chain:
            raise ValueError(f"Circular language fallback: {' -> '.join([*chain, code])}")
        chain.append(code)
        parent = code.rpartition("-")[0]
        code = LOCALES.get(code, {}).get("fallback") or parent
    if DEFAULT_LOCALE not in chain:
        chain.append(DEFAULT_LOCALE)
    return chain


def place_label(labels, lang, published_name):
    return next((labels[code] for code in fallback_chain(lang) if labels.get(code)), published_name)


def validate_registry():
    if LOCALES[DEFAULT_LOCALE]["path"] != "":
        raise ValueError("The English root route must remain stable")
    paths = set()
    for code, entry in LOCALES.items():
        path = entry["path"]
        if (not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", code)
                or entry["dir"] not in ("ltr", "rtl") or not entry["name"] or not entry["og"]
                or path in paths or (path and not re.fullmatch(r"[a-z0-9-]+/", path))):
            raise ValueError(f"Invalid or duplicate language route: {code} {entry}")
        if "fallback" in entry and entry["fallback"] not in LOCALES:
            raise ValueError(f"Unregistered fallback for {code}")
        fallback_chain(code)
        paths.add(path)


@lru_cache(maxsize=None)
def _table(filename):
    entries = {}
    path = LOCALE_DIR / filename
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        expected = set(LOCALES) | {"key"}
        if set(reader.fieldnames or []) != expected or len(reader.fieldnames) != len(expected):
            raise ValueError(f"{path.name} needs the columns {sorted(expected)}")
        for row in reader:
            key = row["key"]
            source = row[DEFAULT_LOCALE]
            if not key or not re.fullmatch(r"[A-Za-z][\w.]*", key) or not source or None in row:
                raise ValueError(f"{path.name}:{reader.line_num}: invalid message")
            fields = Counter(PLACEHOLDER.findall(source))
            for code in LOCALES:
                if not row[code] or Counter(PLACEHOLDER.findall(row[code])) != fields:
                    raise ValueError(f"{path.name}:{reader.line_num}: empty translation or placeholder mismatch ({code}, {key})")
                remainder = PLACEHOLDER.sub("", row[code])
                if "{" in remainder or "}" in remainder:
                    raise ValueError(f"{path.name}:{reader.line_num}: malformed placeholder ({code}, {key})")
            if key in entries:
                raise ValueError(f"{path.name}:{reader.line_num}: duplicate key {key!r}")
            entries[key] = {code: row[code] for code in LOCALES}
    return entries


def page_text():
    return _table("page-text.tsv")


def page_label(key, code):
    return page_text()[key][code]


def render_template(template, code):
    """Substitute catalog text safely in text nodes and quoted HTML attributes."""
    result = re.sub(r"\{\{msg:([A-Za-z][\w.]*)\}\}",
                    lambda match: escape(page_label(match[1], code), quote=True), template)
    if "{{msg:" in result:
        raise ValueError("Malformed translation marker")
    return result


def runtime_messages(code):
    messages = {key: translations[code] for key, translations in _table("messages.tsv").items()
                if not key.startswith("city.")}
    for key in ("li.title", "li.chartHeadline", "li.cityCompare", "li.original", "li.short", "li.originalMonths",
                "custom.tab", "custom.title", "custom.utciNote", "nav.outdoor", "out.travel", "out.relocation",
                "out.field.methodUnavailable"):
        messages[key] = page_label(key, code)
    return messages


def city_messages(code):
    return {key.removeprefix("city."): translations[code] for key, translations in _table("messages.tsv").items()
            if key.startswith("city.")}


def build_city_catalogs():
    directory = LOCALE_DIR / "city" / CITY_CATALOG_EDITION
    directory.mkdir(parents=True, exist_ok=True)
    for code in LOCALES:
        catalog = json.dumps(city_messages(code), ensure_ascii=False, separators=(",", ":"))
        (directory / f"{code}.json").write_text(catalog + "\n", encoding="utf-8", newline="\n")


validate_registry()
