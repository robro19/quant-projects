"""Replay both stock studies from local daily adjusted CSVs. Writes only to stdout."""

import argparse
import csv
import itertools
import json
from datetime import date
from pathlib import Path

import numpy as np

from replication import allocations, estimate, stock_bands


def read_prices(path):
    prices = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"timestamp", "adjusted_close"} <= set(reader.fieldnames or []):
            raise ValueError(f"{path}: expected timestamp and adjusted_close")
        for row in reader:
            day = date.fromisoformat(row["timestamp"])
            price = float(row["adjusted_close"])
            if (
                day in prices
                or day.weekday() >= 5
                or price <= 0
                or not np.isfinite(price)
            ):
                raise ValueError(f"{path}: invalid or duplicate observation on {day}")
            prices[day] = price
    return prices


def aggregate(days, prices):
    # Discard partial boundary months. Keep the first month's last close as an anchor.
    months = np.array([d.isoformat()[:7] for d in days])
    if any(not 0 < (b - a).days <= 5 for a, b in itertools.pairwise(days)):
        raise ValueError("Missing or unordered sessions")
    labels = sorted(set(months))[1:-1]
    if len(labels) < 26:
        raise ValueError("Need 24 training months and at least two evaluation months")
    logs = np.diff(np.log(prices), axis=0)
    returns, vols = [], []
    for label in labels:
        chunk = logs[months[1:] == label]
        if len(chunk) < 17:
            raise ValueError(f"Sparse observations in {label}")
        returns.append(np.expm1(chunk.sum(axis=0)))
        vols.append(np.sqrt(252 * np.mean(chunk**2, axis=0)))
    if np.min(vols) <= 0:
        raise ValueError("Zero monthly volatility")
    return labels, np.array(returns), np.array(vols)


def replay(folder):
    paths = sorted(folder.glob("*.csv"))
    names = [p.stem.upper() for p in paths]
    if len(set(names)) != 24 or len(names) != 24:
        raise ValueError("Supply exactly 24 distinct ticker CSVs")
    series = [read_prices(p) for p in paths]
    days = sorted(series[0])
    if any(s.keys() != series[0].keys() for s in series):
        raise ValueError("Supply identical session dates for all tickers")
    dates, r, v = aggregate(days, np.array([[s[d] for s in series] for d in days]))
    return {
        "symbols": names,
        "bands": estimate("bands", stock_bands(dates, names, r, v)),
        "allocation": estimate("allocation", allocations(dates, r)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(replay(parser.parse_args().folder), indent=2, allow_nan=False))
