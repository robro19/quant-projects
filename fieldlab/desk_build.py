"""Package a standalone forecasting page from local snapshots."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def inputs():
    data = ROOT / "data"
    extra = json.loads((data / "challenge.json").read_text())
    oil = "date,cushing_kb,us_kb\n" + "\n".join(
        ",".join(map(str, r)) for r in extra["oil"]
    )
    btc = (
        (data / "validation/btc.csv").read_text().strip()
        + "\n"
        + "\n".join(",".join(map(str, r)) for r in extra["btc"])
    )
    return [
        (data / "desk/firms.csv").read_text(),
        oil,
        (data / "desk/stocks.csv").read_text(),
        btc,
    ]


if __name__ == "__main__":
    raw = json.dumps(inputs(), allow_nan=False).replace("<", r"\u003c")
    page = (
        (ROOT / "desk_template.html")
        .read_text()
        .replace("/*ENGINE*/", (ROOT / "desk.js").read_text())
        .replace("/*SCREEN*/", (ROOT / "screen.js").read_text())
        .replace("__SOURCES__", raw)
    )
    (ROOT / "desk.html").write_text(page, encoding="utf8")
