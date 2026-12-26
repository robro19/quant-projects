"""Cushing forecasts at one and four weeks. See BASIS.md for the timing."""

import argparse
from datetime import date, timedelta
import json
from pathlib import Path

import numpy as np
from challenge import continuous
from external import score
from research import ridge
from revisit import read


def collect(root):
    import xlrd

    def daily(code, title):
        book = xlrd.open_workbook(str(root / code))
        sheet = book.sheet_by_index(1)
        if title not in sheet.cell_value(2, 1):
            raise ValueError(code)
        out = {}
        for j in range(3, sheet.nrows):
            d = xlrd.xldate_as_datetime(sheet.cell_value(j, 0), book.datemode).date()
            if d in out:
                raise ValueError("Duplicate date")
            value = sheet.cell_value(j, 1)
            if isinstance(value, (int, float)):
                out[d] = value
        return out

    wti = daily("RWTC", "Cushing")
    brent = daily("RBRTE", "Brent")
    weeks = []
    for day, *_ in read("challenge.json")["oil"]:
        end = date.fromisoformat(day)
        dates = [end - timedelta(days=i) for i in range(7)]
        paired = [[wti[d], brent[d]] for d in dates if d in wti and d in brent]
        means = np.mean(paired, axis=0) if paired else weeks[-1][2:]
        weeks.append([day, len(paired), *means])
    return weeks


def forecast(stocks, prices, h, *, method="spread"):
    if method not in ("spread", "blend", "expand"):
        raise ValueError("Unknown method")
    if h not in (1, 4):
        raise ValueError("Unsupported horizon")
    days, c, n = zip(*stocks)
    continuous(days, 7)
    if list(days) != [r[0] for r in prices]:
        raise ValueError("Mismatched price calendar")
    c = np.array(c) / 1000
    other = np.array(n) / 1000 - c
    spreads = np.array([b - w for _, _, w, b in prices])
    if not np.isfinite([c, other, spreads]).all() or min(c) <= 0 or min(other) <= 0:
        raise ValueError("Bad levels")
    history = []
    result = []
    for t in range(53, len(days) - h + 1):
        origin = t - 1
        target = origin + h
        lag = c[origin]
        a = t * 2 * np.pi / 52.18
        j = origin - 2
        features = [
            lag - c[t - 2],
            (lag - c[t - 5]) / 4,
            lag - c[t - 14],
            lag - c[t - 53],
            lag,
            np.mean(other[t - 4 : t]) - np.mean(other[t - 8 : t - 4]),
            other[t - 1] - other[t - 2],
            np.cos(a),
            np.sin(a),
            spreads[j],
            spreads[j] - spreads[j - 1],
            spreads[j] - spreads[j - 4],
            spreads[j] - spreads[j - 12 : j + 1].mean(),
        ]
        if days[target] >= "2015" and len(history) >= 259 + h:
            # Training origins end h steps before the current origin.
            end = len(history) - h + 1
            X = np.array(history[end - 260 : end])
            Y = c[t - 260 : t] - c[t - 260 - h : t - h]
            if method == "expand":
                # First usable origin is index 52. Stop labels at the origin.
                all_y = c[52 + h : t] - c[52 : t - h]
                preds = [
                    ridge(X[:, :9], Y, np.array(features[:9]), 40),
                    ridge(
                        np.array(history[:end])[:, :9],
                        all_y,
                        np.array(features[:9]),
                        40 * end / 260,
                    ),
                ]
            elif method == "blend":
                models = [
                    ridge(X[-n:, :9], Y[-n:], np.array(features[:9]), 40 * n / 260)
                    for n in (52, 104, 260)
                ]
                preds = [models[-1], np.mean(models)]
            else:
                preds = [
                    ridge(X[:, :k], Y, np.array(features[:k]), 40) for k in (9, 13)
                ]
            result.append((days[target], "Cushing", c[target] - lag, 0, *preds))
        history.append(features)
    return result


def uncertainty(rows, h, window=104):
    """Use only forecasts whose full change is known by the new origin."""
    values = np.asarray([r[2:] for r in rows])
    errors = np.abs(values[:, 1:] - values[:, :1])
    bands = {}
    hits = []
    for j in range(window + h - 1, len(rows)):
        end = j - h + 1
        width = np.quantile(errors[end - window : end], 0.90, axis=0, method="higher")
        bands[rows[j][0]] = np.column_stack(
            (values[j, 1:] - width, values[j, 1:] + width)
        ).tolist()
        hits.append(errors[j] <= width)
    return dict(bands=bands, coverage=np.mean(hits, axis=0).tolist(), n=len(hits))


def evaluate(rows, h, method="spread"):
    label = f"Cushing {h}-week spread"
    result = score(
        "oil",
        rows,
        label,
        "Million barrels",
        ["No change", "Stocks", "With spread"],
        "Brent minus WTI quotes end two weeks before the last stock reference Friday. The target is the full inventory change over the horizon. Weekly labels precede publication. Four-week outcomes overlap.",
    )
    if method == "expand":
        result.update(
            title=f"Cushing {h}-week expanding",
            models=["No change", "Five years", "Expanding"],
            note="Expanding uses all settled changes since the first usable origin in 2005. Both regressions use stocks and calendar features only. Weekly dates precede publication. Four-week targets overlap. Exploratory follow-up after testing shorter histories.",
        )
    elif method == "blend":
        result.update(
            title=f"Cushing {h}-week history",
            models=["No change", "Five years", "Three windows"],
            note="The last model averages separate fits on 52, 104 and 260 settled changes. Each uses only stocks and calendar features. Weekly dates precede publication. Four-week targets overlap.",
        )
    result["uncertainty"] = uncertainty(rows, h)
    result["eras"] = {}
    for start, end in [("2015", "2020"), ("2020", "2023"), ("2023", "2027")]:
        values = np.array([r[2:] for r in rows if start <= r[0] < end])
        result["eras"][start] = dict(
            n=len(values), mae=abs(values[:, 1:] - values[:, :1]).mean(0).tolist()
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    args = parser.parse_args()
    if args.collect:
        output = collect(args.collect)
    else:
        output = [
            evaluate(
                forecast(
                    read("challenge.json")["oil"], read("basis.json"), h, method=b
                ),
                h,
                b,
            )
            for b in ("spread", "blend", "expand")
            for h in (1, 4)
        ]
    print(json.dumps(output, allow_nan=False, separators=(",", ":")))
