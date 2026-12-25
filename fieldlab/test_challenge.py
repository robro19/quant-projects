"""Temporal integrity and reproducibility for all five model comparisons."""

import csv
import json
import unittest
from copy import deepcopy

import numpy as np

from challenge import ROOT, inventory, markets, options, sales
from replication import load


class ChallengeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads((ROOT / "data/challenge.json").read_text())

    def test_published_scores(self):
        results = json.loads((ROOT / "challenge.json").read_text())
        self.assertEqual(
            {k: v["n"] for k, v in results.items()},
            dict(factory=47, oil=625, btc=54, paths=10770, clusters=359),
        )
        for key, r in results.items():
            self.assertTrue(np.isfinite(r["scores"]).all())
            self.assertEqual(
                len(r["series"]), r["n"] if key == "factory" else r["periods"]
            )

    def test_storage_nowcast_before_outcome(self):
        rows = self.source["oil"]
        expected = inventory(rows[:-1], True)
        last = inventory(rows)[-1]
        self.assertEqual(last[0], expected["target"])
        self.assertAlmostEqual(last[-1], expected["change"])
        with self.assertRaises(ValueError):
            inventory(rows[:-2] + rows[-1:])

    def test_future_sales_excluded(self):
        raw = deepcopy(self.source["sales"])
        rows = load("mills.csv")
        before = sales(raw, rows)
        key = next(
            r["accession"] for r in rows if (r["end"], r["symbol"]) == before[-1][:2]
        )
        next(r for r in raw if r[0] == key)[2] *= 4
        after = sales(raw, rows)
        self.assertNotEqual(before[-1][2], after[-1][2])
        self.assertEqual(before[-1][3:], after[-1][3:])

    def test_missing_iv_fails_closed(self):
        with (ROOT / "data/validation/btc.csv").open() as f:
            rows = [
                [r["date"], float(r["rv"]), float(r["dvol"])] for r in csv.DictReader(f)
            ]
        rows += deepcopy(self.source["btc"])
        before = options(rows)[-1]
        rows[-1][1] *= 4
        rows[-1][2] *= 2
        self.assertEqual(before[3:], options(rows)[-1][3:])
        with self.assertRaises(ValueError):
            options(rows[:-3] + rows[-2:])

    def test_equity_gap_and_cost(self):
        x = deepcopy(self.source["industry"])
        x["months"] = x["months"][:62]
        before, _ = markets(x)
        x["months"][-2][1] = [0.15] * 30
        x["months"][-2][2] = [0.2] * 30
        x["months"][-1][1] = [0.03] * 30
        after, port = markets(x)
        np.testing.assert_allclose([r[3:] for r in before], [r[3:] for r in after])
        np.testing.assert_allclose(port[0][3:], [2.897] * 3)

    def test_filings_and_hourly_closing_data(self):
        ids = [r[0] for r in self.source["sales"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {r["accession"] for r in load("mills.csv")})
        self.assertTrue(all(rv > 0 and iv > 0 for _, rv, iv in self.source["btc"]))
