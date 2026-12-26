"""Prepare the external histories described in FURNACE.md."""

import csv
import json
from pathlib import Path
import sys

from cross_source import portfolios
from field_sources import ROOT, bitcoin
from market_revisit import inventory_levels


def collect(folder):
    oil = {}
    for code, product, regions in [
        ("WKJST", "Kerosene-Type Jet Fuel", "13"),
        ("WPRST", "Propane and Propylene", "23"),
    ]:
        national = inventory_levels(folder / (code + "US1"), "U.S.", product)
        for region in regions:
            local = inventory_levels(
                folder / (code + "P" + region + "1"), "PADD " + region, product
            )
            oil[code + region] = [
                [d, v, national[d]]
                for d, v in sorted(local.items())
                if d <= "2026-12-18"
            ]
    iv = {
        d: v
        for d, _, v in json.loads((ROOT / "data/external.json").read_text())["gemini"]
    }
    with (ROOT / "data/replication/btc.csv").open() as f:
        iv.update({r["date"]: float(r["dvol"]) for r in csv.DictReader(f)})
    return dict(
        oil=oil,
        btc={k: bitcoin(folder / ("BTC" + k), iv) for k in ["GBP", "AUD", "TRY"]},
        equity={
            k: portfolios(folder / k)
            for k in ["Asia_Pacific_ex_Japan", "North_America"]
        },
    )


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(
        json.dumps(collect(Path(sys.argv[1])), allow_nan=False, separators=(",", ":"))
    )
