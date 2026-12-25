"""Timing, measurement and accounting checks for the additional studies."""

import copy
import json
import unittest
from pathlib import Path

import numpy as np

from challenge import inventory, options
from external import health, mill, thermal


class ExternalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(
            Path(__file__).with_name("data").joinpath("external.json").read_text()
        )

    def test_both_sites_and_controls_required(self):
        good = [426, 40000.0]
        bad = [425, 40000.0]
        for i in range(4):
            zones = [good] * 4
            zones[i] = bad
            self.assertEqual(
                thermal(
                    {
                        "scenes": [
                            ["LC08_L2SP_019032_20250310_02_T1", "2025-03-10", *zones]
                        ]
                    }
                ),
                {},
            )

    def test_no_duplicate_scene(self):
        with self.assertRaises(ValueError):
            thermal({"scenes": self.data["scenes"][:1] * 2})

    def test_no_lookahead_in_heat(self):
        for margin in [True, False]:
            original = mill(self.data, margin)
            d = original[len(original) // 2][0]
            partial = copy.deepcopy(self.data)
            partial["scenes"] = [s for s in partial["scenes"] if s[1] <= d]
            partial["reports"] = [r for r in partial["reports"] if r[0] <= d]
            partial["reports"][-1][-2] *= 2
            partial["reports"][-1][-1] += 8
            replay = mill(partial, margin)
            self.assertEqual(replay[-1][0], d)
            self.assertEqual(replay[-1][3:], original[len(original) // 2][3:])
            self.assertEqual(replay[:-1], original[: len(original) // 2])

    def test_neutral_heat_reproduces_price_model(self):
        data = copy.deepcopy(self.data)
        for _, _, a, b, c, d in data["scenes"]:
            if min(z[0] for z in (a, b, c, d)) < 426:
                continue
            a[1] = b[1]
            c[1] = d[1]
        for row in mill(data, False):
            self.assertAlmostEqual(row[-1], row[-2], places=9)

    def test_asset_alignment(self):
        for k in ("health", "utilities"):
            with self.assertRaises(ValueError):
                health(self.data[k][1:])

    def test_utility_fees_and_timing(self):
        rows = self.data["utilities"][:500]
        bands, portfolio = health(rows, True)
        net = np.array(portfolio[0][3:])
        self.assertAlmostEqual(
            net[0], 100 * ((1 + np.mean([r[2] for r in rows[-20:]]) / 100) * 0.999 - 1)
        )
        self.assertAlmostEqual(net[2], net[:2].mean())
        revised = copy.deepcopy(rows)
        revised[-1][2] += 5
        revised[-1][3] *= 2
        second = health(revised, True)[0]
        self.assertEqual([r[3:] for r in bands], [r[3:] for r in second])

    def test_risk_features_are_lagged(self):
        for key, model in [
            ("gulf", inventory),
            ("gemini", lambda x: options(x, "2024-03-01")),
        ]:
            rows = copy.deepcopy(self.data[key])
            old = model(rows)[-1]
            rows[-1][1] *= 1.02
            rows[-1][2] *= 1.03
            changed = model(rows)[-1]
            self.assertNotEqual(old[2], changed[2])
            self.assertEqual(old[3:], changed[3:])
