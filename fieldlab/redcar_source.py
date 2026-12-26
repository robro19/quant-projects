"""Collect Redcar Landsat scenes, including cloudy days for local QA screening."""

import json
from pathlib import Path
import re
import sys

from granite_source import collect


def select(root, ashland=False):
    start, end, stop = (
        ("2015-12", "2016-01", "2018") if ashland else ("2015-09", "2015-11", "2020")
    )
    raw = json.loads((root / "2013").read_text())
    if any(link["rel"] == "next" for link in raw["links"]):
        raise ValueError("Paginate first")
    days = {}
    for item in raw["features"]:
        props = item["properties"]
        day = props["datetime"][:10]
        if (
            re.fullmatch(r"LC08_L2SP_\d{6}_\d{8}_02_T1", item["id"])
            and props["eo:cloud_cover"] < 60
            and "2013-04" <= day < stop
            and not start <= day < end
        ):
            days.setdefault(day, []).append(item)
    return [
        min(group, key=lambda r: (r["properties"]["eo:cloud_cover"], r["id"]))
        for day, group in sorted(days.items())
    ]


if __name__ == "__main__":
    ashland = sys.argv[3:] == ["--ashland"]
    location = (-82.672161, 38.500128) if ashland else (-1.124739, 54.624265)
    rows = collect(Path(sys.argv[1]), lambda root: select(root, ashland), location)
    Path(sys.argv[2]).write_text(
        json.dumps(rows, separators=(",", ":"), allow_nan=False)
    )
