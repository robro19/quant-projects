"""Extract monthly Granite City gridded temperature contrasts from Landsat."""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

from gary import crop


def select(root):
    months = {}
    for f in ("2013", "2021", "2024"):
        features = json.loads((root / f).read_text())["features"]
        if len(features) >= 1000:
            raise ValueError("Paginate the catalog first")
        for item in features:
            name = item["id"]
            props = item["properties"]
            if (
                not re.fullmatch(r"LC0[89]_L2SP_\d{6}_\d{8}_02_T1", name)
                or props["eo:cloud_cover"] >= 35
            ):
                continue
            month = props["datetime"][:7]
            if (
                "2015-11" <= month <= "2015-12"
                or "2018-03" <= month <= "2018-06"
                or "2025-12" <= month <= "2026-03"
            ):
                continue
            months.setdefault(month, []).append(item)
    return [
        min(items, key=lambda r: (r["properties"]["eo:cloud_cover"], r["id"]))
        for m, items in sorted(months.items())
    ]


def measure(item, token, location=(-90.136073, 38.695049)):
    props = item["properties"]
    epsg = props.get("proj:epsg") or props["proj:code"]
    xy = Transformer.from_crs(4326, epsg, always_xy=True).transform(*location)
    a, b = [
        crop(item["assets"][k]["href"] + "?" + token, xy, 105, 105, 52)
        for k in ["lwir11", "qa_pixel"]
    ]
    valid = (a > 0) & ((b & 63) == 0)
    baseline = np.median(a[valid]) if valid.any() else 0
    result = []
    for j in range(0, 105, 5):
        for i in range(0, 105, 5):
            v = a[j : j + 5, i : i + 5][valid[j : j + 5, i : i + 5]]
            result.append(
                round(float((np.median(v) - baseline) * 0.00341802), 2)
                if len(v) >= 15
                else None
            )
    return [item["id"], props["datetime"][:10], int(valid.sum()), result]


def collect(root, selector=select, location=(-90.136073, 38.695049)):
    token = json.loads((root / "access.json").read_text())["token"]

    def fetch(item):
        prefix = (
            ""
            if location == (-90.136073, 38.695049)
            else f"{location[0]}_{location[1]}_"
        )
        p = root / (prefix + item["id"] + ".json")
        if not p.exists():
            try:
                p.write_text(
                    json.dumps(measure(item, token, location), allow_nan=False)
                )
            except (ValueError, KeyError, OSError) as e:
                print(item["id"], type(e).__name__, flush=True)
        return p

    with ThreadPoolExecutor(12) as pool:
        paths = list(pool.map(fetch, selector(root)))
    print(len(paths), sum(p.exists() for p in paths))
    return [json.loads(p.read_text()) for p in paths]


if __name__ == "__main__":
    records = collect(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(records, f, separators=(",", ":"))
