import unittest
from copy import deepcopy

import numpy as np

from field_models import heat, markets
from revisit import corrected, filtered, read, scaled, scenes


class RevisitTests(unittest.TestCase):
    def test_history_decays_and_resets(self):
        rows = [
            {"day": d, "p": [0.5, 0.1, p]}
            for d, p in [("2024-01-01", 0.9), ("2024-01-31", 0.5), ("2024-04-01", 0.2)]
        ]
        np.testing.assert_allclose(list(filtered(rows)), [0.9, 0.7, 0.2])
        with self.assertRaises(ValueError):
            list(filtered(rows[::-1]))

    def test_frozen_and_causal(self):
        original, new = read("granite.json"), read("revisit.json")
        result = scenes(original, new)
        self.assertEqual(heat(original)["selected"], result["selected"])
        self.assertEqual(result["n"], sum(r[2] >= 0.7 * 105**2 for r in new))
        altered = deepcopy(new)
        altered[-1][3] = [100] * 441
        np.testing.assert_allclose(
            [r["p"] for r in scenes(original, altered)["series"][:-1]],
            [r["p"] for r in result["series"][:-1]],
        )

    def test_exclude_original_and_duplicates(self):
        original, new = read("granite.json"), read("revisit.json")
        for row in [original[-1], new[-1]]:
            with self.assertRaises(ValueError):
                scenes(original, new + [row])

    def test_correct_only_after_warmup(self):
        for log, window, target in [(True, 60, 2), (False, 52, 2.5)]:
            rows = [(str(i), "x", 4, 0, 1, 99) for i in range(window + 1)]
            out = list(corrected(rows, log))
            self.assertEqual(out[-2][-1], 1)
            self.assertAlmostEqual(out[-1][-1], target)

    def test_month_held_together(self):
        rows = [(str(i), n, 2, -1, 1, -1, 1, -1, 1) for i in range(13) for n in "AB"]
        out = list(scaled(rows))
        self.assertEqual(out[-3][-1], 1)
        self.assertEqual(out[-2][-1], 1.25)
        self.assertEqual(out[-1][-1], 1.25)

    def test_cap_and_costs(self):
        data = read("markets2.json")["funds"]
        _, portfolio, details = markets(data, risk_cap=0.15)
        self.assertLessEqual(max(r["largest"][2] for r in details), 15.000001)
        np.testing.assert_allclose(details[0]["turnover"], 100)
        first = np.mean([r[2] for r in data if r[0] == portfolio[0][0]])
        self.assertAlmostEqual(portfolio[0][3], 0.999 * (100 + first) - 100)
