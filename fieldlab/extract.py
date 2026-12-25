"""Convert a scene manifest into model-ready observations."""

import argparse
import csv
import sys
from pathlib import Path

import factory
import tanks

FACTORY = ["date", "thermal", "qa", "zones", "surprise_pp"]
OIL = [
    "date",
    "image",
    "cx",
    "cy",
    "radius",
    "metres_px",
    "height",
    "elevation",
    "bearing",
    "threshold",
    "next_return_pct",
]


def extract(path, out):
    with path.open(encoding="utf-8-sig", newline="") as f:
        fields, *rows = csv.reader(f)
    if fields not in (FACTORY, OIL) or not rows:
        raise ValueError("Expected a factory or oil manifest")
    key = "heat_c" if fields == FACTORY else "fill_pct"
    results = []
    for row in rows:
        if len(row) != len(fields):
            raise ValueError("Ragged manifest")
        if fields == FACTORY:
            value = factory.scene(*(path.parent / name for name in row[1:4]))
        else:
            measurement = tanks.measure(path.parent / row[1], *map(float, row[2:-1]))
            value = 100 * measurement["fill"]
            print(row[0], measurement, file=sys.stderr)
        results.append([row[0], value, float(row[-1])])
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["date", key, fields[-1]])
    writer.writerows(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    extract(parser.parse_args().manifest, sys.stdout)
