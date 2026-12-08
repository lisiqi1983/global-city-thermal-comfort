"""Publish lossless CSV slices for the comparisons used by the web explorer."""
import argparse
import csv
import io
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "site/rank-data/v1.4.4"


def comparisons(source, destination, key):
    with source.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        groups = defaultdict(list)
        for row in reader:
            groups[key(row)].append(row)
        for name, rows in groups.items():
            output = io.StringIO(newline="")
            writer = csv.DictWriter(output, reader.fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            yield destination / (name + ".csv"), output.getvalue().encode("utf-8")


def slices():
    data = ROOT / "data"
    yield from comparisons(data / "calendar_rankings.csv", DEST / "monthly",
                           lambda r: r["calendar_month"].zfill(2))
    for source in sorted((data / "seasonal").glob("*.csv")):
        yield from comparisons(source, DEST / "seasonal" / source.stem,
                               lambda r: r["aim"] + "/" + r["period"])
    yield from comparisons(data / "night_rankings.csv", DEST / "night", lambda r: r["period"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the versioned site files with the full source CSVs.")
    check = parser.parse_args().check
    expected = set()
    for path, content in slices():
        expected.add(path)
        if check:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"Missing or stale slice: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    extra = set(DEST.rglob("*.csv")) - expected
    if extra:
        raise SystemExit(f"Unexpected slices: {sorted(extra)}")
    print(f"{'Verified' if check else 'Generated'} {len(expected)} comparison slices.")


if __name__ == "__main__":
    main()
