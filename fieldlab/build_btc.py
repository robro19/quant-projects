"""Aggregate contiguous Deribit hourly exports into daily realized volatility."""

import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np


def aggregate(bars):
    previous = None
    last = None
    returns = []
    output = []
    for t, iv, price in bars:
        stamp = datetime.fromisoformat(t)
        if (
            stamp.minute
            or stamp.second
            or stamp.microsecond
            or stamp.tzinfo is not None
        ):
            raise ValueError("Expected UTC hourly bar starts without offset")
        if (last is None and stamp.hour != 0) or (
            last is not None and stamp - last != timedelta(hours=1)
        ):
            raise ValueError("Missing, duplicate or misordered hour")
        px = float(price)
        if not np.isfinite([px, float(iv)]).all() or min(px, float(iv)) <= 0:
            raise ValueError("Invalid market level")
        if previous is not None:
            returns.append(np.log(px) - np.log(previous))
        if stamp.hour == 23:
            if len(returns) == 24:
                output.append(
                    [
                        t[:10],
                        round(100 * np.sqrt(365 * np.sum(np.square(returns))), 6),
                        iv,
                    ]
                )
            returns = []
        last = stamp
        previous = px
    if not output or returns:
        raise ValueError("Need two or more complete days")
    return output


def read_chunks(paths):
    for path in paths:
        with path.open() as f:
            reader = csv.reader(f)
            if next(reader) != ["hour_utc", "dvol_close", "perp_close"]:
                raise ValueError("Use fetch_event.py output")
            yield from reader


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("chunks", nargs="+", type=Path)
    args = parser.parse_args()
    daily = aggregate(read_chunks(args.chunks))
    with args.out.open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "rv", "dvol"])
        w.writerows(daily)
