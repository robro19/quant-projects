"""Build the source snapshot from public filings, EIA workbooks and Deribit."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from fetch_event import HOUR, query
from prepare_transfer import industries
from replication import load


def closes(start, days):
    t = (start - date(1970, 1, 1)).days * 24 * HOUR
    params = dict(start_timestamp=t, end_timestamp=t + days * 24 * HOUR - 1)
    spot = query(
        "get_tradingview_chart_data",
        instrument_name="BTC-PERPETUAL",
        resolution=60,
        **params,
    )
    bars = query(
        "get_volatility_index_data", currency="BTC", resolution=3600, **params
    )["data"]
    iv = {b[0]: b[4] for b in bars}
    ticks = list(range(t, t + days * 24 * HOUR, HOUR))
    if (
        len(iv) != len(bars)
        or ticks != spot["ticks"]
        or len(ticks) != len(spot["close"])
    ):
        raise ValueError("Missing or duplicate prices")
    return [
        (
            str(start + timedelta(days=i)),
            spot["close"][24 * i : 24 * (i + 1)],
            iv[ticks[24 * i + 23]],
        )
        for i in range(days)
    ]


def bitcoin():
    bars = closes(date(2026, 10, 31), 28) + closes(date(2026, 11, 28), 27)
    data = []
    prior = bars[0][1][-1]
    for d, px, iv in bars[1:]:
        if min(px) <= 0 or iv <= 0:
            raise ValueError(d)
        rv = 100 * np.sqrt(365 * np.sum(np.diff(np.log([prior, *px])) ** 2))
        data.append([d, round(rv, 6), iv])
        prior = px[-1]
    return data


def revenue(folder):
    results = []
    for symbol, cik in [("STLD", 1022671), ("NUE", 73309), ("CMC", 22444)]:
        facts = json.loads((folder / f"{cik:010d}").read_text())["facts"]["us-gaap"]
        for r in load("mills.csv"):
            if r["symbol"] != symbol:
                continue
            for key in [
                "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueNet",
                "SalesRevenueGoodsNet",
                "Revenues",
            ]:
                matches = {
                    p["val"]
                    for p in facts.get(key, {}).get("units", {}).get("USD", [])
                    if p["accn"] == r["accession"]
                    and p.get("start") == r["start"]
                    and p["end"] == r["end"]
                    and p["form"] == "10-Q"
                }
                if len(matches) == 1:
                    results.append([r["accession"], key, matches.pop()])
                    break
    return results


def storage(folder, stop="2026-12-18"):
    import xlrd

    def series(name, title):
        wb = xlrd.open_workbook(str(folder / name))
        s = wb.sheet_by_index(1)
        if title not in s.cell_value(2, 1):
            raise ValueError("Wrong location")
        return {
            str(
                xlrd.xldate_as_datetime(s.cell_value(i, 0), wb.datemode).date()
            ): s.cell_value(i, 1)
            for i in range(3, s.nrows)
        }

    c = series("cushing.xls", "Cushing")
    usa = series("stocks.xls", "U.S.")
    return [[d, c[d], usa[d]] for d in sorted(c) if d <= stop]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    x = {
        "industry": industries(folder, 1935, 1970),
        "oil": storage(folder),
        "sales": revenue(folder),
        "btc": bitcoin(),
    }
    with Path(sys.argv[2]).open("x") as f:
        json.dump(x, f, allow_nan=False, separators=(",", ":"))
