"""Extract clear Landsat thermal pixels from tiled USGS Collection 2 files."""

import io
import json
import re
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer


def fetch(url, a, b):
    if (
        not url.startswith(
            "https://landsateuwest.blob.core.windows.net/landsat-c2/level-2/"
        )
        or b < a
        or b - a > 1048576
    ):
        raise ValueError("Unexpected Landsat range")
    p = subprocess.run(
        [
            "curl",
            "--globoff",
            "--fail",
            "--silent",
            "--retry",
            "2",
            "--max-time",
            "40",
            "-r",
            f"{a}-{b}",
            url,
        ],
        capture_output=True,
    )
    if p.returncode or len(p.stdout) != b - a + 1:
        raise ValueError("Range unavailable")
    return p.stdout


def crop(url, xy, width=31, height=89, offset=15):
    im = Image.open(io.BytesIO(fetch(url, 0, 16383)))
    tags = im.tag_v2
    w, h = tags[322], tags[323]
    if (
        tags[259] != 8
        or tags.get(317, 1) != 1
        or tags[258] != (16,)
        or tags[33550][:2] != (30, 30)
    ):
        raise ValueError("Unsupported TIFF")
    ox, oy = tags[33922][3:5]
    x = int((xy[0] - ox) / 30) - offset
    y = int((oy - xy[1]) / 30) - offset
    if x < 0 or y < 0 or x + width > im.width or y + height > im.height:
        raise ValueError("Site outside raster")
    out = np.empty((height, width), dtype=np.uint16)
    for j in range(y // h, (y + height - 1) // h + 1):
        for i in range(x // w, (x + width - 1) // w + 1):
            k = j * ((im.width + w - 1) // w) + i
            a = tags[324][k]
            tile = np.frombuffer(
                zlib.decompress(fetch(url, a, a + tags[325][k] - 1)), dtype="<u2"
            ).reshape(h, w)
            l, r = max(x, i * w), min(x + width, (i + 1) * w)
            t, b = max(y, j * h), min(y + height, (j + 1) * h)
            out[t - y : b - y, l - x : r - x] = tile[
                t - j * h : b - j * h, l - i * w : r - i * w
            ]
    return out


def extract(item, token):
    xy = Transformer.from_crs(
        4326, item["properties"]["proj:epsg"], always_xy=True
    ).transform(-87.348266, 41.620799)
    dn, qa = [
        crop(item["assets"][k]["href"] + "?" + token, xy)
        for k in ("lwir11", "qa_pixel")
    ]
    valid = (dn > 0) & ((qa & 63) == 0)
    y, x = np.indices(dn.shape)
    zones = [dn[valid & ((x - 15) ** 2 + (y - c) ** 2 <= 225)] for c in (15, 73)]
    return [[len(v), float(np.median(v)) if len(v) else None] for v in zones]


def select(features):
    eligible = [
        f
        for f in features
        if re.fullmatch(r"LC0[89]_L2SP_[0-9]{6}_[0-9]{8}_02_T1", f["id"])
        and f["id"].endswith("T1")
        and f["properties"]["eo:cloud_cover"] < 35
    ]
    for year in range(2015, 2026):
        for q in range(3):
            candidates = [
                f
                for f in eligible
                if f["properties"]["datetime"][:4] == str(year)
                and (int(f["properties"]["datetime"][5:7]) - 1) // 3 == q
            ]
            yield from sorted(
                candidates, key=lambda f: (f["properties"]["eo:cloud_cover"], f["id"])
            )[:2]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    token = json.loads((root / "access.json").read_text())["token"]
    items = list(select(json.loads((root / "gary").read_text())["features"]))

    def work(item):
        p = root / (item["id"] + ".json")
        if p.exists():
            return
        try:
            v = extract(item, token)
            p.write_text(json.dumps(v))
            print(p.stem, v, flush=True)
        except Exception as exc:
            print(p.stem, type(exc).__name__, flush=True)

    print(len(items), flush=True)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(work, items))
    if any(not (root / (item["id"] + ".json")).exists() for item in items):
        raise SystemExit(
            "Incomplete harvest. Refresh credentials if expired and retry missing scenes."
        )
