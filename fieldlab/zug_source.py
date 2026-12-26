"""One low-cloud Landsat thermal scene per month at Zug Island."""

import json
import re
import sys
from pathlib import Path

from granite_source import collect


def select(root, exclude=()):
    months = {}
    for year in ["2013", "2021"]:
        items = json.loads((root / year).read_text())["features"]
        if len(items) >= 1000:
            raise ValueError("Paginate first")
        for item in items:
            if item["id"] in exclude:
                continue
            props = item["properties"]
            month = props["datetime"][:7]
            if not ("2013-04" <= month <= "2019-06" or "2023-01" <= month <= "2026-11"):
                continue
            if (
                re.fullmatch(r"LC0[89]_L2SP_\d{6}_\d{8}_02_T1", item["id"])
                and props["eo:cloud_cover"] < 35
            ):
                months.setdefault(month, []).append(item)
    return [
        min(group, key=lambda i: (i["properties"]["eo:cloud_cover"], i["id"]))
        for _, group in sorted(months.items())
    ]


if __name__ == "__main__":
    excluded = (
        {r[0] for r in json.loads(Path(sys.argv[3]).read_text())}
        if len(sys.argv) > 3
        else set()
    )
    rows = collect(
        Path(sys.argv[1]), lambda root: select(root, excluded), (-83.11139, 42.28278)
    )
    Path(sys.argv[2]).write_text(
        json.dumps(rows, separators=(",", ":"), allow_nan=False)
    )
