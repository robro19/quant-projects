"""Normalize new market samples from local downloads."""

import csv
import json
import sys
from pathlib import Path

import xlrd

from field_sources import ROOT, bitcoin, prices

FUNDS = "VTI VEA VWO VTV VUG VIG VXUS BND BNDX VGK VPL VBR VGT VHT VFH VIS VDC VDE VPU VNQI VAW VCR VO VB".split()
PAIRS = ["Binance_BTCBUSD", "Bitfinex_BTCUST"]


def inventory_levels(path, area, product="Total Gasoline"):
    book = xlrd.open_workbook(str(path))
    sheet = book.sheet_by_index(1)
    title = sheet.cell_value(2, 1)
    if area not in title or product not in title:
        raise ValueError(title)
    result = {}
    for i in range(3, sheet.nrows):
        d = (
            xlrd.xldate_as_datetime(sheet.cell_value(i, 0), book.datemode)
            .date()
            .isoformat()
        )
        if d in result:
            raise ValueError(d)
        result[d] = sheet.cell_value(i, 1)
    return result


def collect(folder):
    dates = [
        r[0] for r in json.loads((ROOT / "data/field.json").read_text())["oil"]["1"]
    ]
    national = inventory_levels(folder / "WGTSTUS1", "U.S.")
    gas = {}
    for k in ["1", "3"]:
        region = inventory_levels(folder / f"WGTSTP{k}1", "PADD " + k)
        gas[k] = [[d, region[d], national[d]] for d in dates]
    iv = {
        d: v
        for d, _, v in json.loads((ROOT / "data/external.json").read_text())["gemini"]
    }
    with (ROOT / "data/replication/btc.csv").open() as f:
        iv.update({r["date"]: float(r["dvol"]) for r in csv.DictReader(f)})
    return dict(
        gas=gas,
        funds=sorted(prices(folder, FUNDS)),
        btc={k: bitcoin(folder / k, iv) for k in PAIRS},
    )


if __name__ == "__main__":
    data = collect(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
