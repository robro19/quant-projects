"""Reproduce comparisons and validate browser forecasts against Python."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from challenge import inventory, options
from field_models import bitcoin
from research import minimum_variance
from check_release import equivalent
from desk_build import inputs, sector_csv
from forward import earnings_model
from lead import weights
from replication import stock_bands
from transfer import summarize

BASE = Path(__file__).resolve().parent


def node(*args):
    return json.loads(
        subprocess.check_output(
            ["node", *args], cwd=BASE, input=json.dumps(inputs()), text=True
        )
    )


def check_sectors():
    raw = sector_csv()
    plans = json.loads(
        subprocess.check_output(
            [
                "node",
                "-e",
                """
    const d=require('./desk.js'), csv=require('fs').readFileSync(0,'utf8');
    const panel=d.matrix(d.parse(csv,2,'2026-12-26'));
    console.log(JSON.stringify(d.portfolio(panel)));
    """,
            ],
            cwd=BASE,
            input=raw,
            text=True,
        )
    )
    rows = list(csv.reader(raw.splitlines()))[1:]
    r = np.array([float(x[2]) for x in rows]).reshape(-1, 40) / 100
    groups = {}
    for j, row in enumerate(rows[:40]):
        groups.setdefault(row[-1], []).append(j)
    previous = np.zeros(40)
    assert len(plans) == len(r) - 23
    for t, plan in enumerate(plans, 24):
        w = weights(r[t - 24 : t], list(groups.values()))
        np.testing.assert_allclose(plan["w"][3], w, atol=1e-10)
        if t < len(r):
            cost = 0.001 * abs(w - previous).sum()
            gross = w @ (1 + r[t])
            np.testing.assert_allclose(
                plan["net"][3], 100 * ((1 - cost) * gross - 1), atol=1e-9
            )
            previous = w * (1 + r[t]) / gross
    print(len(plans), "sector plans matched", file=sys.stderr)


def verify():
    check_sectors()
    rows = node("desk_test.cjs")
    extra = node(
        "-e",
        """
    const d=require('./desk.js'), files=JSON.parse(require('fs').readFileSync(0,'utf8'))
    const get=i=>d.parse(files[i],i,'2026-12-26')
    console.log(JSON.stringify([d.risk(get(1),true),d.risk(get(3),false),d.portfolio(d.matrix(get(2))),d.ranges(d.matrix(get(2)))]))
    """,
    )
    firms, oil, panel, btc = [list(csv.reader(x.splitlines()))[1:] for x in inputs()]
    calibration = {}
    for reference, raw, actual in [
        (inventory, oil, extra[0]),
        (options, btc, extra[1]),
    ]:
        expected = reference([(d, float(a), float(b)) for d, a, b in raw])
        match = actual[-len(expected) - 1 : -1]
        assert [r["date"] for r in match] == [r[0] for r in expected]
        np.testing.assert_allclose(
            [[r["y"], *r["p"][:3]] for r in match],
            [r[2:] for r in expected],
            atol=1e-9,
            rtol=1e-9,
        )
        is_oil = reference is inventory
        if not is_oil:
            forecasts = bitcoin(
                [(d, float(a), float(b)) for d, a, b in raw], weekend=True
            )
            assert [r[0] for r in forecasts] == [r["date"] for r in actual[:-1]]
            np.testing.assert_allclose(
                [r[-1] for r in forecasts], [r["p"][3] for r in actual[:-1]], rtol=1e-9
            )
            split = bitcoin([(d, float(a), float(b)) for d, a, b in raw], split=True)
            np.testing.assert_allclose(
                [r[-1] for r in split], [r["p"][4] for r in actual[:-1]], rtol=1e-9
            )
        else:
            new = inventory(
                [(d, float(a), float(b)) for d, a, b in raw], clipped=True, start="1900"
            )
            np.testing.assert_allclose(
                [r[-1] for r in new], [r["p"][3] for r in actual[:-1]], atol=1e-9
            )
        span = 104 if is_oil else 180
        data = np.array([[r["y"], *r["p"]] for r in actual[:-1]])
        z = data if is_oil else np.log(data)
        errors = np.abs(z[:, :1] - z[:, 1:])
        assert all(r["bands"] is None for r in actual[:span])
        hit = []
        for t in range(span, len(actual)):
            width = np.sort(errors[t - span : t], axis=0)[
                int(np.ceil(0.9 * (span + 1))) - 1
            ]
            pred = np.array(actual[t]["p"])
            center = pred if is_oil else np.log(pred)
            pair = np.stack([center - width, center + width], axis=1)
            np.testing.assert_allclose(
                actual[t]["bands"], pair if is_oil else np.exp(pair), atol=1e-9
            )
            if t < len(data):
                hit.append(errors[t] <= width)
        calibration[reference.__name__] = {
            "start": actual[span]["date"],
            "end": actual[-2]["date"],
            "n": len(hit),
            "coverage": np.mean(hit, axis=0).tolist(),
        }
        print(reference.__name__, len(match), "matched", file=sys.stderr)
    for end, name, y, last, blend, _ in rows["factory"]:
        prior = [
            float(v) for d, s, f, v, _ in firms if s == name and d < end and f < end
        ]
        np.testing.assert_allclose(
            [last, blend], np.array(earnings_model(prior))[[0, 2]]
        )
    dates = sorted({r[0] for r in panel})
    names = sorted({r[1] for r in panel})
    n = len(names)
    R, V = (
        np.array([r[2:] for r in sorted(panel)], float)
        .reshape(len(dates), n, 2)
        .transpose(2, 0, 1)
        / 100
    )
    ref = stock_bands(dates, names, R, V)
    assert [list(r[:2]) for r in ref] == [r[:2] for r in rows["paths"]]
    for a, b in zip(ref, rows["paths"], strict=True):
        np.testing.assert_allclose([*a[2:5], *a[-2:]], b[2:7], atol=1e-9)
        np.testing.assert_allclose(
            0.35 * np.array(a[3:5]) + 0.65 * np.array(a[-2:]), b[-2:]
        )
    for index, r in enumerate(ref):
        low, high = r[5:7]
        z = 0.65 * np.array(r[7:9]) + 0.35 * np.array([low, high])
        np.testing.assert_allclose(
            extra[3][index // n]["p"][index % n][3:],
            [z, 0.5 * (z + [low, high]), 0.5 * (np.array(r[7:9]) + [low, high])],
            atol=1e-9,
        )
    # Independently optimize both caps and recompute transaction costs.
    previous = np.zeros((5, n))
    assert len(extra[2]) == len(dates) - 23
    for t, row in enumerate(extra[2], 24):
        cov = np.cov(R[t - 24 : t].T)
        cov = 0.8 * cov + 0.2 * np.diag(np.diag(cov))
        cov /= np.trace(cov)
        w = np.array(row["w"])
        np.testing.assert_allclose(w.sum(axis=1), 1, atol=1e-8)
        np.testing.assert_allclose(w[0], 1 / n)
        expected_recent = minimum_variance(
            R[t - 24 : t], 0.2, weights=2.0 ** (-np.arange(23, -1, -1) / 12)
        )
        np.testing.assert_allclose(w[3], expected_recent, atol=2e-4)
        np.testing.assert_allclose(
            w[4], w[1] if t == 24 else 0.75 * w[1] + 0.25 * previous[4], atol=1e-9
        )
        for v, cap in zip(w[1:3], [0.30, 0.15], strict=True):
            assert v.min() >= -1e-9 and v.max() <= cap + 1e-9
            fit = minimize(
                lambda x, cov=cov: x @ cov @ x,
                w[0],
                jac=lambda x, cov=cov: 2 * cov @ x,
                method="SLSQP",
                bounds=[(0, cap)] * n,
                constraints=[{"type": "eq", "fun": lambda x: x.sum() - 1}],
                options={"ftol": 1e-13},
            )
            assert fit.success
            np.testing.assert_allclose(v, fit.x, atol=1e-5)
        if t < len(dates):
            gross = 1 + w @ R[t]
            cost = 0.001 * np.abs(w - previous).sum(axis=1)
            np.testing.assert_allclose(
                100 * (gross * (1 - cost) - 1), row["net"], atol=1e-9
            )
            previous = w * (1 + R[t]) / gross[:, None]
    result = {"rolling_ranges": calibration}
    for k, models in {
        "factory": ["Last", "70/30 blend", "Adaptive blend"],
        "paths": ["Gaussian", "Adaptive", "35/65 blend"],
        "clusters": ["Equal", "30% cap", "15% cap"],
    }.items():
        record = summarize(k, rows[k])
        result[k] = {
            **{
                key: v
                for key, v in record.items()
                if key not in ("note", "models", "title", "unit")
            },
            "models": models,
        }
    return result


if __name__ == "__main__":
    results = verify()
    if sys.argv[1:] == ["--write"]:
        (BASE / "desk_scores.json").write_text(
            json.dumps(results, indent=2, allow_nan=False) + "\n"
        )
    else:
        equivalent(json.loads((BASE / "desk_scores.json").read_text()), results)
        print("Browser calculations and saved scores verified.")
