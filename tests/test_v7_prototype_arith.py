"""V7 原型算术的检查：独立押注数和命中率换算。只用构造数据。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import prototype_arith as pa  # noqa: E402


class PoolStats(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(3)
        self.months = pd.date_range("2000-01-31", periods=240, freq="ME")

    def test_independent_candidates_count_as_many_bets_and_blocks_as_few(self):
        free = pd.DataFrame(self.rng.normal(0, 0.04, (240, 12)), self.months)
        blocks = np.repeat(self.rng.normal(0, 0.04, (240, 3)), 4, axis=1) + self.rng.normal(0, 0.002, (240, 12))
        wide, narrow = pa.pool_stats(free), pa.pool_stats(pd.DataFrame(blocks, self.months))
        self.assertGreater(wide["相互独立的押注（约）"], 8)
        self.assertLess(narrow["相互独立的押注（约）"], 3.5)
        self.assertAlmostEqual(wide["每月离散度%（中位）"], 4.0, delta=0.5)

    def test_too_little_data_gives_nothing(self):
        self.assertEqual(pa.pool_stats(pd.DataFrame(self.rng.normal(0, 0.04, (10, 12)), self.months[:10])), {})


class HitTable(unittest.TestCase):
    def test_no_skill_is_random_and_more_skill_hits_more(self):
        table = pd.DataFrame(pa.hit_table(np.random.default_rng(1)))
        zero = table[table["准确度"] == 0.0]
        self.assertTrue(((zero["挑中的落在赢家里%"] - zero["随机时%"]).abs() < 1.5).all())
        self.assertTrue((zero["领先倍数"].abs() < 0.03).all())
        for _, group in table.groupby(["候选", "挑几个"]):
            hits = group.sort_values("准确度")["挑中的落在赢家里%"].values
            self.assertGreater(hits[-1], hits[0] + 5)                     # 准确度 0.2 比随机高 5 个百分点以上
            self.assertGreater(group["领先倍数"].iloc[-1], 0.15)


if __name__ == "__main__":
    unittest.main()
