import unittest
from math import exp

from backtest import Bar, simulate
from demo import demo_bars
from options import black_scholes, monte_carlo
from risk import risk_model
from strategy import study, walk_forward

class QuantTests(unittest.TestCase):
    def test_close_signal_executes_at_following_open(self):
        bars = [Bar("2024-01-02", 10, 100), Bar("2024-01-03", 20, 30)]
        equity, fills = simulate(bars, lambda _: 1, fee_bps=0, slippage_bps=0)
        self.assertEqual(equity, [10000, 15000])
        self.assertEqual((fills[0].date, fills[0].price), ("2024-01-03", 20))

    def test_costs_are_included_in_target_weight(self):
        bars = [Bar("2024-01-02", 100, 100), Bar("2024-01-03", 100, 100)]
        equity, fills = simulate(bars, lambda _: 0, fee_bps=50, slippage_bps=100,
                                 initial_target=0.6)
        self.assertAlmostEqual(fills[0].shares * 100 / equity[0], 0.6)
        self.assertLess(sum(equity), 20_000)
        self.assertAlmostEqual(fills[1].shares, -fills[0].shares)

    def test_option_expiration_is_deterministic(self):
        args = (100, 90, 0.05, 0.2, 0)
        self.assertEqual(black_scholes(*args), 10)
        self.assertEqual(monte_carlo(*args)["ci95"], [10, 10])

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

    def test_walk_forward_has_consecutive_unseen_test_windows(self):
        bars = demo_bars()[:190]
        result = walk_forward(bars, train_bars=100, test_bars=30)
        expected = [(bars[start - 1].date, bars[start].date, bars[start + 29].date)
                    for start in (100, 130, 160)]
        actual = [(row["training_end"], row["test_start"], row["test_end"])
                  for row in result["folds"]]
        self.assertEqual(actual, expected)
        self.assertEqual(result["test_bars"], 90)
        self.assertEqual(result["unused_trailing_bars"], 0)

    def test_portfolio_variance_contributions_add_up(self):
        returns = {"A": [0.1, 0.02, 0.05, -0.03], "B": [-0.03, 0.02, 0.04, 0.06]}
        result = risk_model(returns)
        self.assertAlmostEqual(sum(result["weights"].values()), 1)
        self.assertAlmostEqual(sum(result["variance_contribution_share"].values()), 1)

    def test_risk_tail(self):
        result = risk_model({"asset": [-0.1, -0.05, 0, 0.02]}, confidence=0.5)
        self.assertAlmostEqual(result["historical_var_dollars"], 500)
        self.assertAlmostEqual(result["historical_expected_shortfall_dollars"], 750)

if __name__ == "__main__":
    unittest.main()
