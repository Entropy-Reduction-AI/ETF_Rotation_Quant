"""D64 第 5.1 节“数回合”的检查。只用构造数据。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import country_legs as cl  # noqa: E402


def line(points: list[tuple[int, float]]) -> pd.Series:
    """按（第几天，水平）在对数上直线连起来。"""
    days = np.arange(points[-1][0] + 1)
    lv = np.exp(np.interp(days, [d for d, _ in points], [np.log(v) for _, v in points]))
    return pd.Series(lv, pd.bdate_range("2010-01-01", periods=len(days)))


class Zigzag(unittest.TestCase):
    def test_turning_points_are_the_extremes_and_small_moves_are_ignored(self):
        s = line([(0, 1.0), (100, 2.0), (130, 1.6), (200, 2.5), (260, 1.0), (300, 1.35), (400, 3.0)])
        piv = cl.zigzag(s)
        self.assertEqual([k for _, k in piv], ["底", "顶", "底", "顶"])
        self.assertEqual([s.index.get_loc(d) for d, _ in piv], [0, 200, 260, 400])     # 2.0 → 1.6 只跌了 20%，不算转折

    def test_a_rise_of_less_than_forty_three_percent_is_not_a_leg(self):
        self.assertEqual(cl.zigzag(line([(0, 1.0), (100, 1.4), (200, 1.0), (300, 1.4)])), [])


class Legs(unittest.TestCase):
    def setUp(self):
        self.base = line([(0, 1.0), (400, 1.5)])
        ratio = line([(0, 1.0), (240, 3.0), (300, 1.5), (400, 2.4)])
        self.legs = cl.legs_of("X", ratio * self.base, self.base)

    def test_a_leg_is_measured_against_the_base(self):
        up = self.legs[0]
        self.assertEqual((up["方向"], up["交易日"]), ("涨", 240))
        self.assertAlmostEqual(up["相对美股%"], 200.0, places=6)
        self.assertAlmostEqual((1 + up["自己%"] / 100) / (1 + up["美股%"] / 100), 3.0, places=6)

    def test_a_steady_leg_has_used_half_of_itself_at_the_halfway_day(self):
        up = self.legs[0]
        self.assertAlmostEqual(up["满 120 天时已走完%"], 50.0, places=6)
        self.assertAlmostEqual(up["120 天以后还剩（相对美股）%"], (3 ** 0.5 - 1) * 100, places=6)
        self.assertAlmostEqual(up["头 20 天占比%"], 100 * 20 / 240, places=6)

    def test_what_came_after_the_top(self):
        up = self.legs[0]
        self.assertAlmostEqual(up["之后那段跌回%"], -50.0, places=6)
        self.assertEqual(up["之后那段交易日"], 60)
        self.assertAlmostEqual(up["见顶后 40 天跌回%"], (0.5 ** (40 / 60) - 1) * 100, places=6)
        self.assertTrue(up["已确认"])
        self.assertFalse(self.legs[-1]["已确认"])


if __name__ == "__main__":
    unittest.main()
