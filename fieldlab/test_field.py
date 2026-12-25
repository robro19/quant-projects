"""Acceptance tests for held-out data, calibration and time ordering."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from field_models import active, bitcoin, crude, heat, markets


class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent / "data"
        cls.data = json.loads((root / "field.json").read_text())
        cls.scenes = json.loads((root / "granite.json").read_text())

    def test_unknown_period(self):
        for day in ["2018-05-01", "2020-05-04", "2023-09-24", "2026-03-30"]:
            with self.assertRaises(ValueError):
                active(day)

    def test_grid_learning_is_frozen(self):
        original = heat(self.scenes)
        x = deepcopy(self.scenes)
        last = original["series"][-1]["day"]
        for scene in x:
            if scene[1] == last:
                scene[3] = [0.0] * 441
        newer = heat(x)
        self.assertEqual(newer["selected"], original["selected"])
        self.assertEqual(newer["series"][:-1], original["series"][:-1])

    def test_grid_scores(self):
        s = heat(self.scenes)
        self.assertEqual(len(set(s["selected"])), 9)
        predictions = np.array([r["p"] for r in s["series"]])
        actual = np.array([r["active"] for r in s["series"]])
        self.assertTrue(np.all((predictions >= 0) & (predictions <= 1)))
        np.testing.assert_allclose(
            ((predictions - actual[:, None]) ** 2).mean(0), s["scores"]
        )
        with self.assertRaises(ValueError):
            heat(self.scenes + self.scenes[-1:])

    def test_regional_timing(self):
        for rows in self.data["oil"].values():
            base = crude(rows)[-1]
            edited = deepcopy(rows)
            edited[-1][1] += 100
            self.assertEqual(crude(edited)[-1][3:], base[3:])

    def test_bitcoin_gaps(self):
        rows = self.data["btc"]["Bitfinex_BTCUSD"]
        d = bitcoin(rows)[-1][0]
        j = next(i for i, row in enumerate(rows) if row[0] == d)
        prefix = deepcopy(rows[: j + 1])
        before = bitcoin(prefix)[-1]
        prefix[-1][1] *= 3
        self.assertEqual(bitcoin(prefix)[-1][3:], before[3:])
        prefix.pop(-2)
        self.assertNotEqual(bitcoin(prefix)[-1][0], d)

    def test_funds(self):
        rows = self.data["funds"]
        bands, p, details = markets(rows)
        self.assertEqual(len(bands), 24 * len(p))
        self.assertTrue(all(r["largest"][-1] <= 200 / 24 + 1e-7 for r in details))
        self.assertAlmostEqual(
            p[0][3],
            100 * ((1 + np.mean([r[2] for r in rows[576:600]]) / 100) * 0.999 - 1),
        )
        with self.assertRaises(ValueError):
            markets(rows[1:])
