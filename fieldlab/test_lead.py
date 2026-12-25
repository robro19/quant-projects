import json
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from lead import adjust, markets, mills, weights


class LeadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((Path(__file__).parent / "data/lead.json").read_text())

    def test_no_late_images(self):
        x = deepcopy(self.data)
        x["scenes"][0][1] = "2025-03-12"
        with self.assertRaises(ValueError):
            mills(x, False)

    def test_cutoff(self):
        for mode in (True, False):
            base = mills(self.data, mode)
            d = base[10][0]
            x = deepcopy(self.data)
            x["scenes"] = [s for s in x["scenes"] if s[1] < d[:7] + "-01"]
            x["reports"] = [s for s in x["reports"] if s[0] <= d]
            x["reports"][-1][3] *= 1.2
            x["reports"][-1][4] *= 1.8
            new = mills(x, mode)
            self.assertEqual(new[:-1], base[:10])
            self.assertNotEqual(new[-1][2], base[10][2])
            self.assertEqual(new[-1][3:], base[10][3:])

    def test_sector_limits(self):
        x = np.array([r[2] for r in self.data["stocks"][:960]]).reshape(24, 40)
        g = [list(range(t, t + 8)) for t in range(0, 40, 8)]
        w = weights(x, g)
        np.testing.assert_allclose(w.reshape(5, 8).sum(axis=1), 0.2)
        self.assertTrue(np.all((w >= 0.0125 - 1e-9) & (w <= 0.0375 + 1e-9)))
        with self.assertRaises(ValueError):
            weights(x, g[:-1])

    def test_same_month_cannot_affect_bands(self):
        x = deepcopy(self.data)
        x["stocks"] = x["stocks"][: 31 * 40]
        b, p, t = markets(x)
        x["stocks"][-40][2] += 8
        b2, p2, t2 = markets(x)
        self.assertEqual([r[3:] for r in b], [r[3:] for r in b2])
        self.assertEqual(t, t2)
        self.assertEqual(p[:-1], p2[:-1])
        self.assertNotEqual(p[-1], p2[-1])

    def test_error_correction(self):
        sample = [("2024", "", 4, 2, 2, 2)] * 3 + [("2025", "", 200, 2, 2, 2)]
        self.assertEqual(adjust(sample, 3, False)[0][-1], 3)
        self.assertAlmostEqual(adjust(sample, 3, True)[0][-1], 2 * np.sqrt(2))

    def test_before_reporting_matches_scored_rows(self):
        for mode in (False, True):
            for d, _, _, *forecasts in mills(self.data, mode):
                truncated = {
                    **self.data,
                    "reports": [
                        r for r in self.data["reports"] if r[1] < d[:7] + "-01"
                    ],
                    "scenes": [r for r in self.data["scenes"] if r[1] < d[:7] + "-01"],
                }
                np.testing.assert_allclose(mills(truncated, mode, d), forecasts)

    def test_frozen_forecast(self):
        import quarter
        from check_release import equivalent

        equivalent(
            quarter.issue(), json.loads((quarter.ROOT / "quarter.json").read_text())
        )

    def test_settlement_timing_and_units(self):
        # Artificial unit-test fixture, never included in performance estimates.
        import quarter

        nine = self.data["reports"][-1][2]

        def fact(tag, a, b):
            return {
                tag: {
                    "units": {
                        "USD": [
                            {
                                "form": form,
                                "start": "2026-01-01",
                                "end": end,
                                "accn": accession,
                                "filed": filed,
                                "val": v,
                            }
                            for form, end, accession, filed, v in [
                                ("10-Q", "2026-09-30", nine, "2026-11-03", a),
                                ("10-K", "2026-12-31", "test-annual", "2027-02-10", b),
                            ]
                        ]
                    }
                }
            }

        raw = {
            "cik": 1598428,
            "facts": {
                "us-gaap": {
                    **fact("SalesRevenueGoodsNet", 900e6, 1200e6),
                    **fact(
                        "RevenueFromContractWithCustomerExcludingAssessedTax",
                        900e6,
                        1200e6,
                    ),
                    **fact("GrossProfit", 90e6, 120e6),
                }
            },
        }
        self.assertEqual(quarter.score_filing(raw, "2027-02-09")["status"], "pending")
        result = quarter.score_filing(raw, "2027-02-10")
        self.assertEqual(
            result["actual"], {"sales_millions": 300, "gross_margin_pct": 10}
        )
        self.assertAlmostEqual(result["absolute_errors"]["sales_millions"][0], 37.2)
