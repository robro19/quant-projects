"""Download closed hourly BTC bars for an inclusive UTC date range."""

import argparse
import csv
import json
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

HOUR = 3600000


def query(name, **values):
    url = "https://www.deribit.com/api/v2/public/" + name + "?" + urlencode(values)
    body = subprocess.run(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--retry",
            "2",
            "--max-time",
            "30",
            url,
        ],
        capture_output=True,
        check=True,
    )
    response = json.loads(body.stdout)
    if "result" not in response:
        raise ValueError(response.get("error", "No market data"))
    return response["result"]


def download(start, end):
    if not 1 <= (end - start).days <= 29 or end >= datetime.now(timezone.utc).date():
        raise ValueError("Choose 2 to 30 completed UTC days")
    t0 = (start - date(1970, 1, 1)).days * 24 * HOUR
    stop = t0 + ((end - start).days + 1) * 24 * HOUR
    limits = dict(start_timestamp=t0, end_timestamp=stop - 1)
    iv = query("get_volatility_index_data", currency="BTC", **limits, resolution=3600)[
        "data"
    ]
    spot = query(
        "get_tradingview_chart_data",
        instrument_name="BTC-PERPETUAL",
        **limits,
        resolution=60,
    )
    expected = list(range(t0, stop, HOUR))
    if (
        [bar[0] for bar in iv] != expected
        or spot.get("ticks") != expected
        or len(spot["close"]) != len(iv)
    ):
        raise ValueError("Incomplete or misaligned response. No output written")
    return [
        (
            datetime.fromtimestamp(row[0] / 1000, timezone.utc).strftime(
                "%Y-%m-%d %H:00"
            ),
            row[4],
            px,
        )
        for row, px in zip(iv, spot["close"])
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = download(args.start, args.end)
    with args.out.open("x", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["hour_utc", "dvol_close", "perp_close"])
        writer.writerows(data)
    print(len(data), "complete bars")
