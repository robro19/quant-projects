import json
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from diagnostics import band, context
from mill_test import assessment, run

ROOT = Path(__file__).resolve().parent


class MillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/gary.json").read_text())

    def test_matched(self):
        r = assessment(self.data)
        self.assertEqual([r[k] for k in ("scenes", "clear", "quarters")], [62, 52, 29])
        self.assertEqual(r["eps"]["n"], 15)
        self.assertEqual(
            [a[0] for a in r["eps"]["series"]], [a[0] for a in r["margin"]["series"]]
        )

    def test_unpublished(self):
        original = run(self.data, False)[0]
        data = deepcopy(self.data)
        data["reports"][-1][-1] += 100
        alt = run(data, False)[0]
        self.assertNotEqual(original[-1][2], alt[-1][2])
        self.assertEqual(original[-1][3:], alt[-1][3:])

    def test_heat_only_changes_third(self):
        data = deepcopy(self.data)
        for _, day, site, _ in data["scenes"]:
            if day.startswith("2025"):
                site[1] += 1500
        original = run(self.data, False)[0]
        alt = run(data, False)[0]
        self.assertEqual(original[:-1], alt[:-1])
        self.assertEqual(original[-1][:-1], alt[-1][:-1])
        self.assertNotEqual(original[-1][-1], alt[-1][-1])

    def test_duplicates(self):
        data = deepcopy(self.data)
        data["scenes"].append(data["scenes"][0])
        with self.assertRaises(ValueError):
            assessment(data)

    def test_width(self):
        prior = [(n, np.array([n])) for n in range(1, 11)]
        np.testing.assert_allclose(band(prior, np.array([2]), False), [[-7], [11]])
        with self.assertRaises(ValueError):
            band(prior[:-1], np.array([2]), True)

    def test_embargo(self):
        rows = [(n - 2, n, 2, np.array([2.0])) for n in range(13)]
        r = context(rows, [2], True)
        self.assertEqual(r["tested"], 2)
        self.assertEqual(r["coverage"], [1.0])

    def test_weight_risk(self):
        r = json.loads((ROOT / "diagnostics.json").read_text())
        self.assertAlmostEqual(r["clusters"][0]["effective"], 24)
        self.assertAlmostEqual(r["clusters"][0]["top"], 5 / 24)
        self.assertEqual(len(r["paths"]), 24)
        for key in ("btc", "oil", "factory"):
            for stats in r[key].values():
                self.assertTrue(all(0 <= p <= 1 for p in stats["coverage"]))
