"""D55 的检查：强弱只用到上上个月为止的收益；砍掉后面的月份，前面的结果不变；门槛和留在大盘的部分算得对。只用构造数据。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import industry as ind  # noqa: E402


def build(n: int = 240, k: int = 6, seed: int = 3):
    rng = np.random.default_rng(seed)
    months = pd.date_range("1950-01-31", periods=n, freq="ME")
    market = pd.Series(rng.normal(0.008, 0.04, n), months)
    industries = pd.DataFrame(market.values[:, None] + rng.normal(0, 0.03, (n, k)), months, [f"i{j}" for j in range(k)])
    return industries, market


class Industry(unittest.TestCase):
    def test_strength_skips_the_latest_month_and_uses_eleven(self):
        r = pd.Series([0.10] * 12 + [5.0], pd.date_range("2000-01-31", periods=13, freq="ME"))
        s = ind.strength(r)
        self.assertTrue(s.iloc[:11].isna().all())
        self.assertAlmostEqual(s.iloc[11], 1.1 ** 11 - 1)
        self.assertAlmostEqual(s.iloc[12], 1.1 ** 11 - 1)       # 第 13 个月的 +500% 不进第 13 个月月末的强弱

    def test_changing_a_later_month_does_not_change_earlier_results(self):
        industries, market = build()
        full = ind.run(industries, market)
        short = ind.run(industries.iloc[:150], market.iloc[:150])
        pd.testing.assert_frame_equal(full.iloc[: len(short)], short)
        shocked = industries.copy()
        shocked.iloc[150:] += 0.5
        again = ind.run(shocked, market)
        pd.testing.assert_frame_equal(again.loc[: industries.index[149]], full.loc[: industries.index[149]])

    def test_nothing_stronger_than_the_market_means_holding_the_market(self):
        industries, market = build()
        weak = industries - 0.05                                  # 每个行业每个月都比大盘差
        frame = ind.run(weak, market)
        self.assertTrue((frame["挑中"] == "").all())
        np.testing.assert_allclose(frame["策略"].values, frame["大盘"].values)
        self.assertEqual(frame["换手"].sum(), 0.0)

    def test_weights_cost_and_the_part_left_in_the_market(self):
        months = pd.date_range("2000-01-31", periods=14, freq="ME")
        market = pd.Series(0.0, months)
        industries = pd.DataFrame({"a": 0.02, "b": -0.01, "c": -0.01}, months)
        frame = ind.run(industries, market, top=3, active=0.6, cost=0.001)
        first = frame.iloc[0]
        self.assertEqual(first["挑中"], "a")                       # 只有 a 强于大盘，另外两份留在大盘
        self.assertAlmostEqual(first["换手"], 0.4)                 # 卖 0.2 的大盘，买 0.2 的 a
        self.assertAlmostEqual(first["在大盘"], 0.8)
        self.assertAlmostEqual(first["策略"], 0.2 * 0.02 - 0.001 * 0.4)
        self.assertAlmostEqual(frame.iloc[1]["换手"], 2 * abs(0.2 - 0.2 * 1.02 / (1 + 0.2 * 0.02)))

    def test_switching_between_two_industries_is_charged_once_per_side(self):
        months = pd.date_range("2000-01-31", periods=15, freq="ME")
        market = pd.Series(0.0, months)
        industries = pd.DataFrame({"a": [0.02] * 12 + [-0.9, 0.0, 0.0], "b": [0.01] * 12 + [0.0, 0.0, 0.0]}, months)
        frame = ind.run(industries, market, top=1, active=1.0, cost=0.001)
        self.assertEqual(frame["挑中"].tolist()[:2], ["a", "a"])
        self.assertEqual(frame["挑中"].iloc[2], "b")                # a 跌掉九成之后换到 b
        self.assertAlmostEqual(frame["换手"].iloc[2], 2.0)          # 卖出全部 a，买入全部 b
        self.assertAlmostEqual(frame["策略"].iloc[2], 0.0 - 0.001 * 2.0)


class MarketState(unittest.TestCase):
    def test_state_uses_last_month_end_and_down_months_hold_the_market(self):
        import industry_state as state
        months = pd.date_range("2000-01-31", periods=36, freq="ME")
        market = pd.Series([0.02] * 14 + [-0.10] * 6 + [0.03] * 16, months)
        up = state.market_state(market)
        strength = ind.strength(market)
        self.assertTrue(up.iloc[12])                                   # 第 13 个月用的是第 12 个月月末的读数
        self.assertEqual(bool(up.iloc[20]), bool(strength.iloc[19] >= 0))
        self.assertFalse(up.iloc[21])                                  # 连跌 6 个月以后，12−1 是负的
        frame = pd.DataFrame({"策略": 0.05, "大盘": market}, index=months).iloc[12:]
        held = state.stay_in_market(frame, up, cost=0.001)
        down = ~up.reindex(frame.index).astype(bool)
        flips = down.ne(down.shift(1)) & (np.arange(len(down)) > 0)
        expected = frame["策略"].where(~down, frame["大盘"]) - flips * 0.002
        np.testing.assert_allclose(held.values, expected.values)
        self.assertGreaterEqual(int(flips.sum()), 2)


if __name__ == "__main__":
    unittest.main()
