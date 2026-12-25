import json
import unittest
from datetime import date, timedelta

import numpy as np

from transfer import BASE, earnings, equities, risk


class TransferTests(unittest.TestCase):
    def test_late_filing(self):
        rows = [(f"{y}-03-31", "A", f"{y}-05-01", 1, "") for y in range(2011, 2017)]
        rows.extend(
            [
                ("2017-12-31", "A", "2018-03-31", 100, ""),
                ("2018-03-31", "A", "2018-05-01", 7, ""),
            ]
        )
        self.assertEqual(earnings(rows)[0][3:], (1, 1, 1))

    def test_horizon(self):
        rows = [
            [str(date(2010, 1, 3) + timedelta(weeks=i)), 10 + i % 8] for i in range(120)
        ]
        before = risk(rows, "2010", 1)
        rows[-2][1] = 1000
        self.assertEqual(before[-1], risk(rows, "2010", 1)[-1])
        del rows[-6]
        self.assertLess(risk(rows, "2010", 1)[-1][0], rows[-1][0])

    def test_portfolio_and_bands_use_past(self):
        x = json.loads((BASE / "data/transfer.json").read_text())["industries"]
        x["months"] = x["months"][:61]
        a, b = equities(x)
        x["months"][-1][1] = [0.1] * 30
        c, d = equities(x)
        np.testing.assert_allclose([r[3:] for r in a], [r[3:] for r in c])
        self.assertEqual(len(b), 1)
        np.testing.assert_allclose(d[0][3:], [9.89] * 3, atol=1e-7)

    def test_reports(self):
        results = json.loads((BASE / "transfer.json").read_text())
        self.assertEqual(set(results), {"factory", "oil", "paths", "clusters", "btc"})
        for study in results.values():
            self.assertEqual(len(study["scores"]), 3)
            self.assertTrue(np.isfinite(study["scores"]).all())
            self.assertTrue(all(a <= b for a, b in study["ci"]))

    def test_frozen_sources(self):
        from hashlib import sha256

        payload = (BASE / "data/transfer.json").read_bytes()
        self.assertEqual(
            sha256(payload).hexdigest(),
            "bea5cf9db7a72f7daf134f597564b6e206cf7c5909510cbaf098a33d3a8238a1",
        )
        source = json.loads(payload)
        self.assertEqual(len(source["industries"]["names"]), 30)
        self.assertEqual(len({r[1] for r in source["eps"]}), 8)
        for key in ("bitcoin", "brent"):
            dates = [r[0] for r in source[key]]
            self.assertEqual(dates, sorted(set(dates)))
