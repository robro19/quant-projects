"""Score the pinned forecast batch using local public-source exports."""

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from daily_panel import read_prices
from prepare_transfer import FIRMS
from replication import interval_score

BASE = Path(__file__).resolve().parent


def weekly_actual(path, series, as_of):
    end = date(2027, 1, 3)
    if not path.exists() or as_of <= end:
        return None
    prices = {}
    with path.open(encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != ["observation_date", series]:
            raise ValueError(f"Wrong FRED series for {series}")
        for row in rows:
            day = date.fromisoformat(row["observation_date"])
            if day > as_of or day < end - timedelta(days=14) or not row[series]:
                continue
            price = float(row[series])
            if not np.isfinite(price) or price <= 0 or day in prices:
                raise ValueError("Invalid or duplicate close")
            prices[day] = price
    btc = series == "CBBTCUSD"
    expected = (
        [end - timedelta(days=i) for i in range(7, -1, -1)]
        if btc
        else [date(2026, 12, d) for d in (24, 29, 30, 31)]
    )
    if not all(d in prices for d in expected):
        return None
    first = end - timedelta(days=6)
    prior = max(d for d in prices if d < first)
    samples = [prices[prior]] + [prices[d] for d in sorted(prices) if first <= d <= end]
    return float(
        100 * np.sqrt((365 if btc else 252) * np.mean(np.diff(np.log(samples)) ** 2))
    )


def filing(folder, ticker, issued, as_of):
    cik = FIRMS[ticker]
    path = folder / f"{cik:010d}"
    if not path.is_file():
        return None
    facts = json.loads(path.read_text())
    if int(facts["cik"]) != cik:
        raise ValueError("Issuer mismatch")
    rows = facts["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"]["USD/shares"]
    matches = []
    for r in rows:
        if r["form"] != "10-Q" or not issued <= r["end"] < r["filed"] <= str(as_of):
            continue
        end = date.fromisoformat(r["end"])
        if (
            80 <= (end - date.fromisoformat(r["start"])).days <= 100
            and (date.fromisoformat(r["filed"]) - end).days <= 90
        ):
            matches.append((r["end"], r["filed"], r["accn"], float(r["val"])))
    if not matches:
        return None
    end, day, acc, val = min(matches)
    if not np.isfinite(val) or any(
        r[:2] == (end, day) and r[3] != val for r in matches
    ):
        raise ValueError("Ambiguous or invalid EPS")
    return {"actual": val, "period": end, "filed": day, "accession": acc}


def stock_return(path, as_of):
    start, end = date(2026, 12, 31), date(2027, 1, 29)
    if as_of <= end or not path.is_file():
        return None
    px = read_prices(path)
    if start in px and end in px:
        return 100 * (px[end] / px[start] - 1)
    return None


def score(book, folder, as_of):
    scores = {}
    for key, s in book.items():
        observed = {}
        if key == "factory":
            for symbol in s["values"]:
                f = filing(folder, symbol, s["issued"], as_of)
                if f:
                    observed[symbol] = f
        elif key in ("btc", "oil"):
            series = "CBBTCUSD" if key == "btc" else "DCOILBRENTEU"
            value = weekly_actual(folder / series, series, as_of)
            if value is not None:
                observed[next(iter(s["values"]))] = {"actual": value}
        else:
            for ticker in s["values"]:
                value = stock_return(folder / (ticker + ".csv"), as_of)
                if value is not None:
                    observed[ticker] = {"actual": value}
        n = len(observed)
        result = {
            "as_of": str(as_of),
            "observed": observed,
            "pending": len(s["values"]) - n,
        }
        if n and key == "clusters" and not result["pending"]:
            r = np.array([a["actual"] for a in observed.values()])
            w = np.array([s["values"][k] for k in observed])
            result["net_return"] = ((100 + r @ w) * (1 - 0.001) - 100).tolist()
        elif n and key != "clusters":
            for symbol, item in observed.items():
                a = item["actual"]
                pred = np.asarray(s["values"][symbol])
                if key == "paths":
                    lo, hi = pred.T
                    item["loss"] = interval_score(a, lo, hi).tolist()
                    item["covered"] = ((lo <= a) & (a <= hi)).tolist()
                else:
                    item["loss"] = abs(a - pred).tolist()
            result["mean_loss"] = np.mean(
                [v["loss"] for v in observed.values()], axis=0
            ).tolist()
        scores[key] = result
    return scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error("Missing source folder")
    print(
        json.dumps(
            score(
                json.loads((BASE / "forecasts.json").read_text()),
                args.folder,
                date.today(),
            ),
            indent=2,
            allow_nan=False,
        )
    )
