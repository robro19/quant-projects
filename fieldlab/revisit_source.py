"""Extract Granite City overpasses absent from the published monthly sample."""

import json
import re
import sys
from pathlib import Path

import granite_source
from field_models import ROOT, active


def additional(root):
    seen = {r[0] for r in json.loads((ROOT / "data/granite.json").read_text())}
    items = {}
    for year in ("2021", "2024"):
        features = json.loads((root / year).read_text())["features"]
        if len(features) >= 1000:
            raise ValueError("Paginate catalog")
        for item in features:
            name = item["id"]
            p = item["properties"]
            if (
                name in seen
                or p["eo:cloud_cover"] >= 35
                or not re.fullmatch(r"LC0[89]_L2SP_\d{6}_\d{8}_02_T1", name)
                or "2025-12" <= p["datetime"][:7] <= "2026-03"
            ):
                continue
            active(p["datetime"])
            items[name] = item
    return sorted(items.values(), key=lambda r: r["properties"]["datetime"])


if __name__ == "__main__":
    rows = granite_source.collect(Path(sys.argv[1]), selector=additional)
    Path(sys.argv[2]).write_text(json.dumps(rows, separators=(",", ":")))
