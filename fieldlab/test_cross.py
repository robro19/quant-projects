"""Check separation of training sites, history and market lookbacks."""

import unittest
from copy import deepcopy
import numpy as np

from cross import (
    bitcoin,
    contrast,
    intervals,
    markets,
    operating,
    read,
    seasonal,
    transfer,
)


class CrossTests(unittest.TestCase):
    def test_location_and_background_invariance(self):
        x = np.arange(441, dtype=float)
        x[80] = np.nan
        v, ids = contrast(x)
        self.assertEqual(ids, list(range(440, 431, -1)))
        self.assertAlmostEqual(v, contrast(x[::-1] + 13)[0])
        with self.assertRaises(ValueError):
            contrast([None] * 441)

    def test_transition_and_repetition(self):
        for day in ("2019-07", "2020-08", "2022-12"):
            with self.assertRaises(ValueError):
                operating(day)
        r = read("zug.json")
        with self.assertRaises(ValueError):
            transfer(read("granite.json"), r + r[-1:])

    def test_no_future_pixel_leakage(self):
        train = read("granite.json")
        new = read("zug.json")
        result = transfer(train, new)
        self.assertEqual(result["train"], 59)
        final = result["series"][-1]["day"]
        for r in new:
            if r[1] == final:
                r[3] = [0] * 441
        changed = transfer([r for r in train if r[1] < "2020"], new)
        self.assertEqual(changed["series"][:-1], result["series"][:-1])
        self.assertNotEqual(
            changed["series"][-1]["signal"], result["series"][-1]["signal"]
        )

    def test_lag_alignment(self):
        rows = [(i, "", i + 1, 0, 1, 0) for i in range(157)]
        out = list(seasonal(rows))
        self.assertEqual(out[155][-1], 1)
        self.assertEqual(out[156][-1], 27)

    def test_weekend_features_precede_target(self):
        rows = read("cross.json")["btc"]["EUR"]
        pred = bitcoin(rows, weekend=True)
        altered = deepcopy(rows)
        for row in altered:
            if row[0] == pred[-1][0]:
                row[1] *= 2
        changed = bitcoin(altered, weekend=True)
        self.assertNotEqual(changed[-1][2], pred[-1][2])
        np.testing.assert_allclose(changed[-1][3:], pred[-1][3:])

    def test_weighted_portfolio_and_interval_timing(self):
        data = read("cross.json")["equity"]["Japan"][: 25 * 25]
        a, b, c = markets(data, half_life=12)
        self.assertLessEqual(c[0]["largest"][2], 30.00001)
        for row in data[-25:]:
            row[2] += 10
        x, y, z = markets(data, half_life=12)
        self.assertEqual(c, z)
        self.assertNotEqual(b, y)
        self.assertEqual([r[3:] for r in intervals(a)], [r[3:] for r in intervals(x)])
