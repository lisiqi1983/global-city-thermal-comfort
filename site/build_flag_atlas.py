"""Build the project's country/area flag atlas from a checksum-pinned flag-icons release."""
import argparse
import base64
import csv
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

import pycountry
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent
VERSION = "7.6.0"
INTEGRITY = "hir/PsXwr0EESyizKrXJzmkzpLIMf+1vlNKLqAfvdh+bsU94a7LYWTiubkHKqptGoCPzOUGcm6c4PfC9/BaGSQ=="


def build(channel):
    with urllib.request.urlopen(f"https://registry.npmjs.org/flag-icons/-/flag-icons-{VERSION}.tgz", timeout=45) as response:
        archive = response.read()
    if base64.b64encode(hashlib.sha512(archive).digest()).decode() != INTEGRITY:
        raise ValueError("flag-icons package checksum mismatch")
    with (SITE.parent / "data/cities.csv").open(encoding="utf8") as stream:
        codes = sorted({row["iso3"] for row in csv.DictReader(stream)})
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
        license_text = source.extractfile("package/LICENSE").read()
        images = []
        for code in codes:
            iso = pycountry.countries.get(alpha_3=code).alpha_2.lower()
            svg = source.extractfile(f"package/flags/4x3/{iso}.svg").read()
            images.append("data:image/svg+xml;base64," + base64.b64encode(svg).decode())
    width, height, columns = 64, 48, 16
    with sync_playwright() as playwright:
        with playwright.chromium.launch(channel=channel) as browser:
            png = browser.new_page().evaluate("""async ({images, width, height, columns}) => {
                const canvas = document.createElement('canvas');
                canvas.width = width * columns;
                canvas.height = height * Math.ceil(images.length / columns);
                const ctx = canvas.getContext('2d');
                await Promise.all(images.map(async (src, i) => {
                    const img = new Image(); img.src = src; await img.decode();
                    ctx.drawImage(img, i % columns * width, Math.floor(i / columns) * height, width, height);
                }));
                return canvas.toDataURL('image/png');
            }""", dict(images=images, width=width, height=height, columns=columns))
    out = SITE / "flags" / f"v{VERSION}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "LICENSE.txt").write_bytes(license_text)
    with (out / "atlas.json").open("w", encoding="utf8", newline="\n") as stream:
        json.dump(dict(codes=codes, width=width, height=height, columns=columns, png=png), stream, separators=(",", ":"))
        stream.write("\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--channel", help="Optional browser channel such as msedge.")
    build(cli.parse_args().channel)
