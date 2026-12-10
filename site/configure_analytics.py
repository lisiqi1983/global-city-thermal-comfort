"""Configure or disable cookie-less GoatCounter analytics across all 18 site pages."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
CONFIG_PATH = SITE / "analytics-config.json"
STORY_PAGES = (
    ROOT / "cape-town-durban" / "index.html",
    ROOT / "es" / "quito-bogota-lima" / "index.html",
    ROOT / "zh-hans" / "kunming-qujing" / "index.html",
)
CODE_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
META_PATTERN = re.compile(r'<meta\s+name="goatcounter-endpoint"\s+content="[^"]*"\s*/?>')


def update_stories(endpoint):
    replacement = f'<meta name="goatcounter-endpoint" content="{endpoint}">'
    for page in STORY_PAGES:
        html = page.read_text(encoding="utf-8")
        if not META_PATTERN.search(html):
            raise ValueError(f"Missing goatcounter-endpoint meta tag in {page}")
        updated = META_PATTERN.sub(replacement, html, count=1)
        page.write_text(updated, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("code", nargs="?", help="GoatCounter site code (the subdomain before .goatcounter.com)")
    group.add_argument("--disable", action="store_true", help="Disable analytics across all pages")
    args = parser.parse_args()

    if args.disable:
        code = ""
        endpoint = ""
    else:
        code = args.code.strip().lower()
        if not CODE_PATTERN.match(code):
            parser.error("Site code must match ^[a-z0-9][a-z0-9-]{1,62}$ (without .goatcounter.com).")
        endpoint = f"https://{code}.goatcounter.com/count"

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    config["goatcounter_code"] = code
    CONFIG_PATH.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    update_stories(endpoint)
    subprocess.run([sys.executable, str(SITE / "build_pages.py")], check=True)
    status = "disabled" if args.disable else f"configured for {endpoint}"
    print(f"Analytics {status} across 15 localized pages and 3 story pages.")


if __name__ == "__main__":
    main()
