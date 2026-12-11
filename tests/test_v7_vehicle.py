"""D54 的检查：净值要晚两天才看得到；砍掉某一天之后的数据，之前的换仓和净值不变。只用构造数据。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import vehicle as vh  # noqa: E402


def build(n: int = 400, seed: int = 5, cheap_from: int = 120) -> dict:
    """三只跟踪同一个指数的基金。b 从第 cheap_from 天起比 a 便宜 2%，c 一直成交很少。"""
    rng = np.random.default_rng(seed)
    cal = pd.bdate_range("2020-01-01", periods=n)
    index = np.exp(np.cumsum(rng.normal(0.0004, 0.012, n)))
    nav = pd.DataFrame({k: index * s for k, s in (("a", 1.0), ("b", 2.0), ("c", 0.5))}, index=cal)
    premium = pd.DataFrame({"a": 0.03, "b": 0.03, "c": 0.0}, index=cal)
    premium.iloc[cheap_from:, 1] = 0.01
    # 第 t 天的价格反映第 t−1 天的净值，再加溢价
    close = nav.shift(1).bfill() * (1 + premium)
    open_ = close.shift(1).bfill() * np.exp(rng.normal(0, 0.002, (n, 3)))
    eligible = pd.DataFrame({"a": True, "b": True, "c": False}, index=cal)
    return {"cal": cal, "open": open_, "close": close, "raw": close.copy(), "nav": nav, "eligible": eligible}


def cut(data: dict, upto: int) -> dict:
    return {k: (v[: upto + 1] if k == "cal" else v.iloc[: upto + 1]) for k, v in data.items()}


class Vehicle(unittest.TestCase):
    def test_nav_is_visible_two_sessions_late(self):
        cal = pd.bdate_range("2020-01-01", periods=6)
        nav = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]}, index=cal)
        value, stamp = vh.known_nav(nav, cal)
        self.assertTrue(value["a"].iloc[:2].isna().all())
        self.assertEqual(value["a"].iloc[2:].tolist(), [1.0, 2.0, 3.0, 4.0])
        self.assertEqual(stamp["a"].iloc[4], cal[2])

    def test_switches_to_the_cheaper_twin_only_after_it_is_visible_and_never_to_an_illiquid_one(self):
        data = build()
        eq, log = vh.run_leg(data, ["a", "b", "c"], "a", str(data["cal"][10].date()))
        self.assertEqual(log[["from", "to"]].values.tolist(), [["a", "b"]])
        self.assertGreater(log.date.iloc[0], data["cal"][120])
        fixed, none = vh.run_leg(data, ["a", "b", "c"], "a", str(data["cal"][10].date()), threshold=np.inf)
        self.assertEqual(len(none), 0)
        # 换过去以后溢价差不再变，两条线只差一次来回成本
        self.assertAlmostEqual(eq.iloc[-1] / fixed.iloc[-1], (1 - 0.0005) ** 2, places=2)

    def test_a_share_split_is_not_read_as_a_premium(self):
        data = build()
        # 第 200 天净值先拆成 1/4，第 201 天价格才跟着拆；后复权价格不变
        data["nav"].iloc[200:, 0] /= 4
        data["raw"].iloc[201:, 0] /= 4
        prem, _ = vh.premiums(data)
        self.assertLess(prem["a"].iloc[195:210].sub(0.03).abs().max(), 0.06)
        _, log = vh.run_leg(data, ["a", "b", "c"], "a", str(data["cal"][10].date()))
        self.assertEqual(log[["from", "to"]].values.tolist(), [["a", "b"]])

    def test_gap_below_the_threshold_does_not_trade(self):
        data = build()
        _, log = vh.run_leg(data, ["a", "b", "c"], "a", str(data["cal"][10].date()), threshold=0.03)
        self.assertEqual(len(log), 0)

    def test_removing_the_future_does_not_change_the_past(self):
        data = build(seed=9)
        rng = np.random.default_rng(1)
        data["raw"] = data["raw"] * np.exp(rng.normal(0, 0.01, data["raw"].shape))      # 让溢价来回变，多换几次
        data["close"] = data["raw"].copy()
        start = str(data["cal"][10].date())
        full, log_full = vh.run_leg(data, ["a", "b", "c"], "a", start, threshold=0.002)
        short, log_short = vh.run_leg(cut(data, 250), ["a", "b", "c"], "a", start, threshold=0.002)
        np.testing.assert_array_equal(full.iloc[: len(short)].values, short.values)
        self.assertEqual(log_full[log_full.date <= short.index[-1]].to_dict("records"), log_short.to_dict("records"))
        self.assertGreater(len(log_short), 3)


if __name__ == "__main__":
    unittest.main()
