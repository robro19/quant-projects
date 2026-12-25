"""Offline snapshots with explicit availability and target windows."""

import csv
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from signals import evaluate

DATA = Path(__file__).with_name("data")


def rows(name):
    with (DATA / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def earnings():
    scenes = {}
    for row in rows("landsat.csv"):
        signal = (float(row["site_dn"]) - float(row["control_dn"])) * 0.00341802
        scenes.setdefault(row["quarter"], []).append(signal)
    records = [r for r in rows("clf.csv") if r["quarter"] in scenes]
    x = np.array([np.median(scenes[r["quarter"]]) for r in records])
    y = np.array([float(r["eps"]) for r in records])
    dates = [r["end"] for r in records]
    filed = [r["filed"] for r in records]
    return dict(
        evaluate(x, y, 6, dates, filed),
        signal=x[6:],
        labels=dates[6:],
        source="Landsat 8/9 + SEC · Cleveland-Cliffs",
        scenes=sum(map(len, scenes.values())),
        quarters=len(records),
        thermal=np.loadtxt(DATA/"burns.csv",delimiter=",",dtype=int),
        custom=False,
    )


def inventories():
    r = rows("crude.csv")
    stock = np.array([float(v["stocks_kb"]) for v in r])
    price = np.array([float(v["wti_usd"]) for v in r])
    # Signal month t, decision after t+2, target average t+3 to t+4.
    x = (stock[12:-4] / stock[:-16] - 1) * 100
    y = (price[16:] / price[15:-1] - 1) * 100
    origins = [v["month"] for v in r[14:-2]]
    known = [v["month"] for v in r[16:]]
    return dict(
        evaluate(x, y, 24, origins, known),
        labels=known[24:],
        signal=x[24:],
        source="EIA commercial stocks + WTI",
        custom=False,
    )


def event(path=None):
    r = rows("deribit.csv" if path is None else Path(path).resolve())

    times = [datetime.fromisoformat(v["hour_utc"]) for v in r]
    hour = timedelta(hours=1)
    if len(times) < 26 or any(b - a != hour for a, b in zip(times, times[1:])):
        raise ValueError("Expected consecutive hourly bars")
    labels = [(t + hour).strftime("%Y-%m-%d %H:%M") for t in times]
    iv, price = np.array(
        [[float(v["dvol_close"]), float(v["perp_close"])] for v in r]
    ).T
    if not np.isfinite([iv, price]).all() or np.any(iv <= 0) or np.any(price <= 0):
        raise ValueError("Expected positive finite volatility and prices")
    # Trailing 24 one-hour log returns, no forward filling.
    ret = np.diff(np.log(price))
    realized = np.sqrt(np.convolve(ret**2, np.ones(24), mode="valid") * 365) * 100
    near = 24 + int(iv[24:].argmax())
    low = 24 + int(price[24:].argmin())
    return dict(
        labels=labels[24:],
        dvol=iv[24:],
        price=price[24:],
        realized=realized,
        peak=iv[near],
        peak_time=labels[near],
        lag=near - low,
        drawdown=100 * np.min(price[24:] / np.maximum.accumulate(price[24:]) - 1),
        source="Deribit · Hourly closes · UTC"
        if path is None
        else "Imported hourly closes · UTC",
        imported=path is not None,
        custom=False,
    )
