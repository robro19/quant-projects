import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from daily_panel import aggregate, read_prices


class DailyTest(unittest.TestCase):
    def test_price_validation(self):
        with TemporaryDirectory() as temp:
            p = Path(temp) / "ABC.csv"
            for text in [
                "timestamp,close\n2024-01-03,4",
                "timestamp,adjusted_close\n2024-01-03,nan",
                "timestamp,adjusted_close\n2024-01-03,5\n2024-01-03,4",
            ]:
                p.write_text(text)
                with self.assertRaises(ValueError):
                    read_prices(p)

    def test_boundaries(self):
        days = [
            d
            for i in range(960)
            if (d := date(2022, 1, 1) + timedelta(days=i)).weekday() < 5
        ]
        prices = np.arange(1, len(days) + 1, dtype=float)[:, None]
        months, r, _v = aggregate(days, prices)
        self.assertEqual(months[0], "2022-02")
        self.assertLess(months[-1], str(days[-1])[:7])
        self.assertAlmostEqual(r[0, 0], 41 / 21 - 1)
        with self.assertRaises(ValueError):
            aggregate(days[:20] + days[30:], np.delete(prices, slice(20, 30), axis=0))
