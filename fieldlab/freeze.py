"""Capture additional observations from the source files described in TRANSFER.md."""

import json
import sys
from pathlib import Path

from prepare_transfer import earnings, industries, weekly


def freeze(folder):
    return {
        "filings": [
            r
            for r in earnings(folder, "2027")
            if r[0] >= "2026" and r[2] < "2026-12-25"
        ],
        "btc": weekly(folder / "CBBTCUSD", "2020-12-28", "2026-12-25", 365),
        "oil": weekly(folder / "DCOILBRENTEU", "2024-12-30", "2026-12-25", 252),
        "earlier": industries(folder, 1970, 1995),
    }


if __name__ == "__main__":
    with Path(sys.argv[2]).open("x") as f:
        json.dump(freeze(Path(sys.argv[1])), f, allow_nan=False, separators=(",", ":"))
