"""D63 菜单的检查。只用构造数据。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import menu  # noqa: E402


class Hold(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(8)
        self.months = pd.date_range("1990-01-31", periods=120, freq="ME")
        cols = [f"i{k}" for k in range(25)]
        self.r = pd.DataFrame(rng.normal(0.01, 0.05, (120, 25)), self.months, cols)
        self.score = pd.DataFrame(rng.standard_normal((120, 25)), self.months, cols)

    def test_picks_use_this_months_score_and_earn_next_months_return(self):
        net = menu.hold(self.score, self.r, 3, cost=0.0)
        i = 40
        top = self.score.iloc[i].nlargest(3).index
        self.assertAlmostEqual(net.loc[self.months[i + 1]], self.r.iloc[i + 1][top].mean())
        self.assertEqual(net.index[0], self.months[1])

    def test_future_changes_do_not_move_the_past(self):
        base = menu.hold(self.score, self.r, 5)
        r2, s2 = self.r.copy(), self.score.copy()
        r2.iloc[81:] += 0.3
        s2.iloc[80:] = -s2.iloc[80:]
        again = menu.hold(s2, r2, 5)
        np.testing.assert_array_equal(base.loc[:self.months[80]].values, again.loc[:self.months[80]].values)
        self.assertFalse(np.allclose(base.loc[self.months[82]:].values, again.loc[self.months[82]:].values))

    def test_cost_is_charged_on_what_is_replaced(self):
        score = pd.DataFrame(0.0, self.months, self.r.columns)
        score.iloc[:, 0] = 1.0
        score.iloc[60:, 0], score.iloc[60:, 1] = -1.0, 1.0                    # 第 61 个月起最强的从 i0 换成 i1
        free, paid = menu.hold(score, self.r, 1, cost=0.0), menu.hold(score, self.r, 1, cost=0.001)
        diff = (free - paid).round(12)
        self.assertEqual(diff.loc[self.months[1]], 0.002)                     # 第一次建仓算全换
        self.assertEqual(diff.loc[self.months[61]], 0.002)                    # 卖一个、买一个
        self.assertEqual(diff.loc[self.months[30]], 0.0)

    def test_scaling_moves_the_rest_to_the_market_and_measure_reads_the_gap(self):
        active = pd.Series(0.02, self.months[1:])
        market = pd.Series(0.01, self.months)
        weight = pd.Series(0.5, self.months)
        out = menu.scaled(active, market, weight, cost=0.0)
        np.testing.assert_allclose(out.values, 0.015)
        m = menu.measure(active + np.random.default_rng(1).normal(0, 0.01, len(active)), market, ("1990-01", "1999-12"))
        self.assertAlmostEqual(m["每年多（点）"], 12.6, delta=4)
        self.assertGreater(m["每担 1 点偏离多赚"], 1.0)
        self.assertEqual(menu.measure(active.iloc[:10], market, ("1990-01", "1999-12")), {})


if __name__ == "__main__":
    unittest.main()
