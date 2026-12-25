"""Collect paired Ohio thermal observations. See OHIO.md for source requests."""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

from gary import crop

SITES = [(-81.439369, 40.755388), (-81.396889, 40.778466)]


def select(folder, early=False, fourth=False):
    features = {
        r["id"]: r
        for f in ("fair", "early")
        for r in json.loads((folder / f).read_text())["features"]
    }
    groups = {}
    for name, r in features.items():
        if not re.fullmatch(r"LC0[89]_L2SP_[0-9]{6}_[0-9]{8}_02_T1", name):
            continue
        d = r["properties"]["datetime"][:10]
        m = int(d[5:7])
        if early and m % 3 == 0:
            continue
        if (m > 9) != fourth or r["properties"]["eo:cloud_cover"] >= 35:
            continue
        groups.setdefault((d[:4], (m - 1) // 3), []).append(r)
    for key in sorted(groups):
        chosen = set()
        for item in sorted(
            groups[key], key=lambda r: (r["properties"]["eo:cloud_cover"], r["id"])
        ):
            day = item["properties"]["datetime"][:10]
            if early and day in chosen:
                continue
            yield item
            chosen.add(day if early else item["id"])
            if len(chosen) == 2:
                break


def read_pair(item, token):
    trans = Transformer.from_crs(
        4326,
        item["properties"].get("proj:epsg") or item["properties"]["proj:code"],
        always_xy=True,
    )
    result = []
    for lon, lat in SITES:
        xy = trans.transform(lon, lat)
        dn, qa = [
            crop(item["assets"][k]["href"] + "?" + token, xy)
            for k in ("lwir11", "qa_pixel")
        ]
        good = (dn > 0) & ((qa & 63) == 0)
        y, x = np.indices(dn.shape)
        for c in [15, 73]:
            pixels = dn[good & ((x - 15) ** 2 + (y - c) ** 2 <= 225)]
            result.append(
                [len(pixels), float(np.median(pixels)) if len(pixels) else None]
            )
    return result


def main(folder, early=False, fourth=False):
    token = json.loads((folder / "access.json").read_text())["token"]

    def one(item):
        path = folder / (item["id"] + ".json")
        if not path.exists():
            try:
                path.write_text(json.dumps(read_pair(item, token)))
            except (OSError, ValueError, KeyError) as e:
                print(item["id"], type(e).__name__, flush=True)
        return path.exists()

    items = list(select(folder, early, fourth))
    with ThreadPoolExecutor(10) as pool:
        flags = list(pool.map(one, items))
    print(sum(flags), len(items))
    if not all(flags):
        raise SystemExit("Incomplete scene set")


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--early" in sys.argv, "--fourth" in sys.argv)
