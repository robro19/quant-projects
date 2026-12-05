import unittest
from math import exp

from backtest import Bar, simulate
from demo import demo_bars
from options import black_scholes, monte_carlo
from risk import risk_model
from strategy import study

class QuantTests(unittest.TestCase):
    def test_close_signal_executes_at_following_open(self):
        bars = [Bar("2024-01-02", 10, 100), Bar("2024-01-03", 20, 30)]
        equity, fills = simulate(bars, lambda _: 1, fee_bps=0, slippage_bps=0)
        self.assertEqual(equity, [10000, 15000])
        self.assertEqual((fills[0].date, fills[0].price), ("2024-01-03", 20))

    def test_options(self):
        args = (100, 100, 0.05, 0.2, 1)
        call = black_scholes(*args)
        self.assertAlmostEqual(call, 10.450583572, places=8)
        self.assertAlmostEqual(call - black_scholes(*args, "put"), 100 - 100 * exp(-0.05))
        low, high = monte_carlo(*args)["ci95"]
        self.assertLess(low, call)
        self.assertGreater(high, call)

    def test_holdout_mutation_cannot_change_training_selection(self):
        bars = demo_bars()[:200]
        baseline = study(bars, trials=3)
        modified = bars[:140] + [Bar(bar.date, bar.open * 2, bar.close * 2) for bar in bars[140:]]
        self.assertEqual(baseline["windows"], study(modified, trials=3)["windows"])
        self.assertEqual(baseline["holdout_start"], bars[140].date)

    def test_risk_tail(self):
        result = risk_model({"asset": [-0.1, -0.05, 0, 0.02]}, confidence=0.5)
        self.assertAlmostEqual(result["historical_var_dollars"], 500)
        self.assertAlmostEqual(result["historical_expected_shortfall_dollars"], 750)

if __name__ == "__main__":
    unittest.main()
