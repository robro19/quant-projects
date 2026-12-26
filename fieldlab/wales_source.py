"""Select one Landsat overpass per month, including the 2024 transition."""

import json
import re
import sys
from pathlib import Path

from granite_source import collect


def select(root, exclude=None):
    months = {}
    for year in (["2013", "2020"] if exclude is None else ["2020"]):
        data = json.loads((root / year).read_text())
        if any(link["rel"] == "next" for link in data["links"]):
            raise ValueError("Paginate first")
        for item in data["features"]:
            if exclude is not None and item["id"] in exclude:
                continue
            props = item["properties"]
            month = props["datetime"][:7]
            if (
                re.fullmatch(r"LC0[89]_L2SP_\d{6}_\d{8}_02_T1", item["id"])
                and props["eo:cloud_cover"] < 50
                and "2013-04" <= month <= "2026-11"
            ):
                months.setdefault(month, []).append(item)
    return [
        min(group, key=lambda i: (i["properties"]["eo:cloud_cover"], i["id"]))
        for _, group in sorted(months.items())
    ]


if __name__ == "__main__":
    exclude = (
        {r[0] for r in json.loads(Path(sys.argv[3]).read_text())}
        if len(sys.argv) > 3
        else None
    )
    rows = collect(
        Path(sys.argv[1]), lambda root: select(root, exclude), (-3.783013, 51.577368)
    )
    Path(sys.argv[2]).write_text(
        json.dumps(rows, allow_nan=False, separators=(",", ":"))
    )
