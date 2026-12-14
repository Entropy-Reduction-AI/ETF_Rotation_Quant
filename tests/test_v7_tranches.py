"""D64 三份钱引擎的检查。只用构造数据，不读行情库，也不用登记的八种行情。
主要查三件事：主仓和已有的卫星逐日一致；把某一天之后的数据砍掉，这一天及以前的结果一模一样；
“占多大”的读数隔两天才生效。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402
import sixth as sx  # noqa: E402
import sixth_sim as sim  # noqa: E402
import tranches as tr  # noqa: E402
import tranches_sim as ts  # noqa: E402

N = 900
START = 300


def levels(seed: int = 11, n: int = N, a_drift: float = 0.0006) -> tuple[pd.DataFrame, pd.DataFrame]:
    """美股慢涨；A 股 18 个主题跟着一条有涨有跌的大盘走，前一半跌、后一半涨。"""
    rng = np.random.default_rng(seed)
    us_market = rng.normal(0.0004, 0.009, n)
    us = np.exp(pd.DataFrame({c: sim.BETA[c] * us_market + rng.normal(0, 0.004, n) for c in sim.US}).cumsum())
    a_market = rng.normal(0.0, 0.015, n) + np.r_[np.full(n // 2, -a_drift), np.full(n - n // 2, 3 * a_drift)]
    a = np.exp(pd.DataFrame({c: ts.BETAS[c] * a_market + rng.normal(0, 0.015, n) for c in sim.THEMES}).cumsum())
    return us, a


def market(seed: int = 11, upto: int | None = None) -> an.Market:
    us, a = levels(seed)
    if upto is not None:
        us, a = us.iloc[: upto + 1], a.iloc[: upto + 1]
    return ts.make_market(us, a)


def start_of(m: an.Market) -> str:
    return str(m.dates[START].date())


class CoreIsTheExistingSatellite(unittest.TestCase):
    def test_slow_rule_reproduces_the_registered_satellite_day_by_day(self):
        m = market()
        for offset in (0, 3):
            old_nav, old_trades = sx.run_satellite(m, start_of(m), universe=sx.a_cols(m), offset=offset)
            nav, trades, held = tr.run_book(m, start_of(m), tr.slow_rule(m.signal, sx.a_cols(m)), offset=offset)
            self.assertGreater(len(trades), 10)
            pd.testing.assert_series_equal(nav, old_nav)
            pd.testing.assert_frame_equal(trades, old_trades)
            self.assertTrue(((held >= 0) & (held <= 1 + 1e-9)).all())

    def test_tranche_is_the_pool_of_five_weekly_accounts(self):
        m = market()
        rule = tr.slow_rule(m.signal, sx.a_cols(m))
        t = tr.run_tranche(m, start_of(m), rule)
        old, _ = sx.run_a_share_satellite(m, start_of(m))
        pd.testing.assert_series_equal(t.nav, old)
        self.assertEqual(sorted(t.trades.offset.unique()), [0, 1, 2, 3, 4])


class FastRule(unittest.TestCase):
    def setUp(self):
        self.m = market()
        self.u = sx.a_cols(self.m)
        self.fast = tr.fast_rule(self.m.signal, self.u)
        lg = np.log(self.m.signal)
        self.r20 = lg - lg.shift(an.FAST)

    def test_strong_is_the_top_third_by_twenty_day_return_only(self):
        day = self.m.dates[600]
        top = self.r20.loc[day, self.u].nlargest(len(self.u) // 3).index
        self.assertEqual(set(self.fast.strong.columns[self.fast.strong.loc[day]]), set(top))

    def test_must_beat_the_anchor_over_the_same_twenty_days(self):
        day = self.m.dates[600]
        hurdle = self.r20.loc[day, list(an.ANCHOR)].mean()
        expected = self.r20.loc[day, self.u] > hurdle
        pd.testing.assert_series_equal(self.fast.passes.loc[day], expected, check_names=False)

    def test_it_does_not_need_a_year_of_history(self):
        day = self.m.dates[an.FAST + 5]
        self.assertTrue(self.fast.strong.loc[day].any())
        self.assertFalse(tr.slow_rule(self.m.signal, self.u).strong.loc[day].any())

    def test_pilot_enters_a_rebound_before_the_core_does(self):
        """构造的大盘前一半跌、后一半涨：试探仓的第一笔应当早于主仓的第一笔。"""
        start = str(self.m.dates[N // 2].date())
        pilot = tr.run_tranche(self.m, start, self.fast)
        core = tr.run_tranche(self.m, start, tr.slow_rule(self.m.signal, self.u))
        self.assertGreater(len(pilot.trades), 20)
        self.assertGreater(len(core.trades), 0)
        self.assertLess(pilot.trades.entry.min(), core.trades.entry.min())

    def test_only_a_share_candidates_are_traded(self):
        pilot = tr.run_tranche(self.m, start_of(self.m), self.fast)
        self.assertTrue(set(pilot.trades.cand) <= set(self.u))


class SizesTakeEffectTwoDaysLater(unittest.TestCase):
    def test_month_end_reading_starts_on_the_second_session_of_next_month(self):
        dates = pd.bdate_range("2020-01-01", periods=70)
        ends = tr.month_ends(dates)
        state = pd.Series(False, dates)
        state.iloc[ends[0]:] = True                      # 1 月最后一个交易日变成确认
        eff = tr.effective(state, ends, False)
        first_feb = ends[0] + 1
        self.assertFalse(eff.iloc[first_feb])
        self.assertTrue(eff.iloc[first_feb + 1])
        self.assertFalse(eff.iloc[: first_feb + 1].any())

    def test_a_change_in_the_middle_of_a_month_waits_for_the_month_end(self):
        dates = pd.bdate_range("2020-01-01", periods=70)
        ends = tr.month_ends(dates)
        state = pd.Series(False, dates)
        state.iloc[ends[0] + 3: ends[1]] = True          # 月中确认，月末前又消失
        self.assertFalse(tr.effective(state, ends, False).any())

    def test_last_day_of_the_data_is_not_a_month_end(self):
        dates = pd.bdate_range("2020-01-01", "2020-02-28")
        self.assertEqual(len(tr.month_ends(dates)), 1)

    def test_weekly_reading_takes_two_days(self):
        state = pd.Series(np.arange(20, dtype=float))
        eff = tr.effective(state, np.arange(0, 20, 5), -1.0)
        self.assertEqual(list(eff.iloc[:8]), [-1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 5.0])


class Confirmation(unittest.TestCase):
    def test_breadth_counts_candidates_whose_year_beats_the_anchor(self):
        m = market()
        u = sx.a_cols(m)
        day = m.dates[700]
        lg = np.log(m.signal)
        slow = (lg - lg.shift(an.SLOW)).loc[day]
        expected = (slow[u] > slow[list(an.ANCHOR)].mean()).mean()
        self.assertAlmostEqual(tr.breadth(m.signal, u).loc[day], expected)

    def test_too_few_readings_is_not_a_confirmation(self):
        m = market()
        few = sx.a_cols(m)[: tr.MIN_READ - 1]
        self.assertFalse(tr.confirmed_by_market(m.signal, few).any())

    def test_profit_needs_a_full_year_and_a_higher_ratio(self):
        idx = pd.bdate_range("2020-01-01", periods=600)
        base = pd.Series(np.linspace(1, 2, 600), idx)
        core = base * np.r_[np.ones(300), np.linspace(1, 1.5, 300)]
        on = tr.confirmed_by_profit(core, base)
        self.assertFalse(on.iloc[:300].any())      # 主仓和底座一样的那一段
        self.assertTrue(on.iloc[320:].all())


class VolScale(unittest.TestCase):
    def test_never_above_one_and_silent_before_a_year_of_readings(self):
        m = market()
        s = tr.vol_scale(m.signal, sx.a_cols(m))
        self.assertLessEqual(s.max(), 1.0)
        self.assertTrue((s.iloc[: an.SLOW + an.FAST] == 1.0).all())

    def test_doubling_the_volatility_halves_the_size(self):
        rng = np.random.default_rng(3)
        r = np.r_[rng.normal(0, 0.01, 600), rng.normal(0, 0.02, 60)]
        signal = pd.DataFrame({"A0": np.exp(np.cumsum(r))})
        s = tr.vol_scale(signal, ["A0"])
        self.assertAlmostEqual(float(s.iloc[-1]), 0.5, delta=0.12)
        self.assertGreater(float(s.iloc[590]), 0.8)


class Assemble(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(5)
        self.idx = pd.bdate_range("2020-01-01", periods=300)
        self.base = pd.Series(rng.normal(0.0004, 0.01, 300), self.idx)
        self.leg = pd.Series(rng.normal(0.0006, 0.015, 300), self.idx)
        self.held = pd.Series(0.5, self.idx)

    def test_constant_sizes_are_the_monthly_rebalanced_mix(self):
        w = pd.DataFrame({"主仓": 0.3}, self.idx)
        frame = tr.assemble(self.base, {"主仓": (self.leg, self.held)}, w)
        pd.testing.assert_series_equal(frame["组合"], cm.mix([self.base, self.leg], [0.7, 0.3]), check_names=False)
        self.assertEqual(frame["改大小的成本"].sum(), 0.0)

    def test_resizing_is_charged_on_the_part_that_sits_in_candidates(self):
        w = pd.DataFrame({"主仓": np.r_[np.full(10, 0.2), np.full(290, 0.4)]}, self.idx)
        flat = pd.Series(0.0, self.idx)
        frame = tr.assemble(flat, {"主仓": (flat, self.held)}, w, cost=0.001)
        self.assertAlmostEqual(frame["改大小的成本"].iloc[10], 0.2 * 0.5 * 2 * 0.001)
        self.assertAlmostEqual(frame["改大小的成本"].sum(), 0.2 * 0.5 * 2 * 0.001)

    def test_leg_columns_add_up_to_the_excess(self):
        w = pd.DataFrame({"试探仓": 0.1, "主仓": 0.2}, self.idx)
        frame = tr.assemble(self.base, {"试探仓": (self.leg, self.held), "主仓": (self.leg * 0.5, self.held)}, w)
        daily = frame["组合"] - frame["底座"]
        np.testing.assert_allclose(frame[["试探仓", "主仓"]].sum(axis=1), daily, atol=1e-12)


class Structure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = market()
        cls.parts = tr.build(cls.m, start_of(cls.m))

    def test_control_is_the_registered_thirty_percent_satellite(self):
        frame = tr.structure(self.parts, confirm=None)
        old, _ = sx.run_a_share_satellite(self.m, start_of(self.m))
        base = self.m.close[an.BASE].loc[old.index].pct_change().fillna(0.0)      # 净值从起始日收盘算起
        expected = cm.mix([base, old.pct_change().fillna(0.0)], [0.7, 0.3]).iloc[1:]
        pd.testing.assert_series_equal(frame["组合"], expected, check_names=False)

    def test_add_on_is_only_on_after_confirmation(self):
        for kind in ("看市场", "看盈利"):
            frame = tr.structure(self.parts, confirm=kind)
            on = self.parts.confirm[kind].reindex(frame.index)
            self.assertTrue((frame.loc[~on, "加码"] == 0).all())
            self.assertGreater(on.mean(), 0.02, kind)                       # 构造的后一半大涨，应当出现过确认
            self.assertLess(on.mean(), 0.98, kind)

    def test_sizes_never_exceed_half_of_the_portfolio(self):
        for kind in ("看市场", "看盈利"):
            frame = tr.structure(self.parts, confirm=kind, trim=True)
            self.assertLessEqual(frame["在候选上的仓位"].max(), tr.W_PILOT + tr.W_CORE + tr.W_ADD + 1e-9)
            self.assertGreater(frame["在候选上的仓位"].max(), 0.02)

    def test_trimming_only_ever_shrinks(self):
        plain = tr.structure(self.parts, confirm="看市场")
        trimmed = tr.structure(self.parts, confirm="看市场", trim=True)
        self.assertTrue((trimmed["在候选上的仓位"] <= plain["在候选上的仓位"] + 1e-12).all())
        self.assertLess(self.parts.scale.min(), 1.0)


class NoLookahead(unittest.TestCase):
    def test_everything_is_identical_up_to_the_cut(self):
        cut = 760
        full, short = market(), market(upto=cut)
        a, b = tr.build(full, start_of(full)), tr.build(short, start_of(short))
        keep = b.base.index
        pd.testing.assert_series_equal(a.pilot.nav.loc[keep], b.pilot.nav)
        pd.testing.assert_series_equal(a.core.nav.loc[keep], b.core.nav)
        pd.testing.assert_series_equal(a.scale.loc[keep], b.scale)
        # 月末的读数要等下一个交易日出现才知道这天是月末，所以砍尾以后最后一个月末可能还没生效；生效过的必须一样
        for kind in ("看市场", "看盈利"):
            settled = keep[: -tr.EFFECT_LAG - 25]
            pd.testing.assert_series_equal(a.confirm[kind].loc[settled], b.confirm[kind].loc[settled])
        for kw in tr.VARIANTS.values():
            x, y = tr.structure(a, **kw), tr.structure(b, **kw)
            settled = y.index[: -tr.EFFECT_LAG - 25]
            pd.testing.assert_series_equal(x["组合"].loc[settled], y["组合"].loc[settled])

    def test_changing_future_prices_does_not_change_todays_sizes(self):
        us, a = levels()
        cut = 700
        bumped = a.copy()
        bumped.iloc[cut + 1:] *= 3.0
        m1, m2 = ts.make_market(us, a), ts.make_market(us, bumped)
        p1, p2 = tr.build(m1, start_of(m1)), tr.build(m2, start_of(m2))
        day = m1.dates[cut]
        for kind in ("看市场", "看盈利"):
            pd.testing.assert_series_equal(p1.confirm[kind].loc[:day], p2.confirm[kind].loc[:day])
        pd.testing.assert_series_equal(p1.scale.loc[:day], p2.scale.loc[:day])
        pd.testing.assert_series_equal(p1.pilot.nav.loc[:day], p2.pilot.nav.loc[:day])


class SyntheticPaths(unittest.TestCase):
    def test_each_segment_moves_exactly_as_written(self):
        rng = np.random.default_rng(1)
        spec = [(250, -0.65, 0.40), (180, 1.00, 0.35)]
        lr = sim.path(spec, rng)
        self.assertAlmostEqual(float(np.expm1(lr[:250].sum())), -0.65)
        self.assertAlmostEqual(float(np.expm1(lr[250:].sum())), 1.00)

    def test_betas_spread_from_low_to_high_and_atr_is_doubled(self):
        self.assertAlmostEqual(min(ts.BETAS.values()), 0.7)
        self.assertAlmostEqual(max(ts.BETAS.values()), 1.3)
        us, a = levels()
        m, plain = ts.make_market(us, a), sim.make_market(us, a)
        pd.testing.assert_frame_equal(m.atr, plain.atr * 2.0)

    def test_relay_rotates_three_leaders_every_block(self):
        rng = np.random.default_rng(2)
        a = ts.a_levels(np.zeros(360), rng, relay=(120, 3, 5.0))
        first = np.log(a.iloc[119] / a.iloc[0]).nlargest(3).index
        second = np.log(a.iloc[239] / a.iloc[120]).nlargest(3).index
        self.assertEqual(set(first), {"A0", "A1", "A2"})
        self.assertEqual(set(second), {"A3", "A4", "A5"})

    def test_marks_point_at_the_written_days(self):
        _, marks = ts.scenario("1 深跌后尖底", 1)
        self.assertEqual(marks["bottom"], 2 * ts.YEAR + 250)
        self.assertEqual(marks["spans"]["反弹段"], (2 * ts.YEAR + 250, 2 * ts.YEAR + 430))


if __name__ == "__main__":
    unittest.main()
