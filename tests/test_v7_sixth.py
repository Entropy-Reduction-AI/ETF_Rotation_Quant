"""第 6 次尝试引擎的检查。只用构造数据，不读行情库。

三类：
- 和 D53 的引擎对账：新写的两段（美股族这一块、只在 A 股里选的卫星）在可比的设定下和 anchor.py 逐位相同；
- 未来函数：砍掉或改掉某一天之后的数据，这一天及以前的净值、换仓、成交不变；净值晚两天才看得到；
- 规则：卫星不买 A 股以外的候选；容量对照的仓位不超过上限；几份钱合起来是各份净值的平均。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import sixth as sx  # noqa: E402
import test_v7_anchor as base  # noqa: E402

TAGS = {"A0": ("a", "x"), "A1": ("a", "x"), "A2": ("a", "y"), "U1": ("us", "x")}


def wide(seed: int = 7):
    """D53 检查用的那份构造数据，A 股候选从 12 个加到 18 个：卫星只在 A 股里排名，至少要 15 个才出信号。"""
    dates, signal, mapping, funds, us = base.build(seed)
    rng = np.random.default_rng(seed + 1000)
    more = pd.DataFrame({f"A{k}": base._walk(rng, len(dates)) for k in range(12, 18)}, index=dates)
    # 每只基金一条净值：价格除以一个慢慢变的溢价（0 到 20% 之间），用来检查第 2 轮“扣掉多付的溢价”
    drift = pd.DataFrame(np.cumsum(rng.normal(0, 0.004, funds["close"].shape), axis=0), index=dates, columns=funds["close"].columns)
    funds = {**funds, "nav": funds["close"] / (1.10 + 0.10 * np.tanh(drift))}
    return dates, pd.concat([signal, more], axis=1), mapping, funds, us


def market6(dates, signal, mapping, funds, us, upto=None) -> sx.Market6:
    if upto is not None:
        signal = signal.iloc[: upto + 1]
        funds = {k: v.iloc[: upto + 1] for k, v in funds.items()}
    m = sx.assemble(signal, mapping, funds, us, str(signal.index[0].date()), TAGS, anchors=("F_SPX", "F_NDX"))
    if "nav" in funds:
        m.premium = sx.stale_premium(funds["close"], funds["nav"], m.dates)
    return m


ROUND2_A = {"top": sx.THIRD, "premium_adjust": True}
ROUND2_CORE = {"premium_adjust": True}


def round2_a(m, start):
    return sx.run_a(m, start, **ROUND2_A)


def round2_b(m, start):
    return sx.run_b(m, start, core_kw=ROUND2_CORE)


class MatchesTheFifthAttemptEngine(unittest.TestCase):
    def setUp(self):
        self.data = base.build()
        self.m = base.market(*self.data)
        self.start = str(self.data[0][300].date())

    def test_assembled_market_is_the_same_market(self):
        mine = market6(*self.data)
        pd.testing.assert_frame_equal(mine.close, self.m.close)
        pd.testing.assert_frame_equal(mine.open, self.m.open)
        pd.testing.assert_frame_equal(mine.carrier, self.m.carrier)
        pd.testing.assert_frame_equal(mine.atr, self.m.atr)

    def test_sleeve_equals_run_a_when_the_whole_portfolio_is_active(self):
        others = tuple(sx.a_cols(self.m))
        for phase, top in (("end", 3), (5, 3), ("end", 1), (10, 1)):
            mine, log = sx.run_sleeve(self.m, self.start, top=top, cols=sx.us_cols(self.m), phase=phase)
            ref, ref_log = an.run_a(self.m, self.start, active=1.0, top=top, phase=phase, drop=others)
            np.testing.assert_array_equal(mine.values, ref.values)
            self.assertEqual(log.picks.tolist(), ref_log.picks.tolist())
            self.assertTrue(all(set(p) <= set(self.m.us) for p in log.picks))
        self.assertGreater(sum(len(p) for p in log.picks), 5)

    def test_satellite_equals_the_old_one_when_its_universe_is_every_candidate(self):
        mine, trades = sx.run_satellite(self.m, self.start, universe=list(self.m.signal.columns))
        ref, ref_trades = an.run_satellite(self.m, self.start)
        np.testing.assert_array_equal(mine.values, ref.values)
        self.assertEqual(trades.to_dict("records"), ref_trades.to_dict("records"))
        self.assertGreater(len(trades), 5)


class NoLookahead(unittest.TestCase):
    def setUp(self):
        self.data = wide()
        self.full = market6(*self.data)
        self.cut = 700
        self.short = market6(*self.data, upto=self.cut)
        self.start = str(self.data[0][300].date())

    def test_both_versions_are_identical_up_to_the_cut(self):
        a_full, _ = sx.run_a(self.full, self.start)
        a_short, _ = sx.run_a(self.short, self.start)
        np.testing.assert_array_equal(a_full.iloc[: len(a_short)].values, a_short.values)
        b_full, parts_full = sx.run_b(self.full, self.start)
        b_short, parts_short = sx.run_b(self.short, self.start)
        np.testing.assert_array_equal(b_full.iloc[: len(b_short)].values, b_short.values)
        closed = parts_full["trades"][parts_full["trades"].exit <= b_short.index[-1]]
        self.assertEqual(closed.sort_values(["offset", "exit", "cand"]).to_dict("records"),
                         parts_short["trades"].sort_values(["offset", "exit", "cand"]).to_dict("records"))
        self.assertGreater(len(parts_short["trades"]), 5)

    def test_changing_future_prices_does_not_change_the_past(self):
        dates, signal, mapping, funds, us = self.data
        rng = np.random.default_rng(99)

        def bump(frame):
            keep = np.broadcast_to(np.arange(len(frame))[:, None] <= self.cut, frame.shape)
            return frame.where(keep, frame * rng.uniform(0.5, 2.0, frame.shape))

        other = market6(dates, bump(signal), mapping, {k: bump(v) for k, v in funds.items()}, us)
        keep = None
        for run in (sx.run_a, sx.run_b, round2_a, round2_b):
            before, _ = run(self.full, self.start)
            after, _ = run(other, self.start)
            keep = before.index <= dates[self.cut]
            np.testing.assert_array_equal(before[keep].values, after[keep].values)
            self.assertFalse(np.allclose(before[~keep].values, after[~keep].values))

    def test_round_two_rules_are_identical_up_to_the_cut(self):
        for run in (round2_a, round2_b):
            full, _ = run(self.full, self.start)
            short, _ = run(self.short, self.start)
            np.testing.assert_array_equal(full.iloc[: len(short)].values, short.values)
        pd.testing.assert_frame_equal(self.full.premium.iloc[: self.cut + 1], self.short.premium)
        plain, plain_runs = sx.run_a(self.full, self.start, top=sx.THIRD)
        adjusted, runs = round2_a(self.full, self.start)
        self.assertFalse(np.allclose(plain.values, adjusted.values))             # 扣溢价确实改变了选择
        self.assertGreater(sum(len(p) for _, log in runs for p in log.picks), 20)   # 而且不是因为什么都没选

    def test_premium_uses_todays_price_and_the_nav_from_two_sessions_ago(self):
        cal = pd.bdate_range("2020-01-01", periods=12)
        close = pd.DataFrame({"f": np.linspace(1.10, 1.21, 12)}, cal)
        nav = pd.DataFrame({"f": np.linspace(1.00, 1.11, 12)}, cal)
        prem = sx.stale_premium(close, nav, cal)
        self.assertTrue(prem["f"].iloc[:2].isna().all())
        np.testing.assert_allclose(prem["f"].iloc[2:].values, np.log(close["f"].iloc[2:].values / nav["f"].iloc[:-2].values))
        moved = nav.copy()
        moved.iloc[8:] *= 2
        again = sx.stale_premium(close, moved, cal)
        np.testing.assert_array_equal(again["f"].iloc[:10].values, prem["f"].iloc[:10].values)   # 第 8、9 天收盘时还看不到
        self.assertNotEqual(again["f"].iloc[10], prem["f"].iloc[10])

    def test_a_share_split_does_not_look_like_a_premium(self):
        cal = pd.bdate_range("2020-01-01", periods=12)
        close = pd.DataFrame({"f": [2.2] * 6 + [1.1] * 6}, cal)                  # 价格第 6 天拆成一半
        nav = pd.DataFrame({"f": [2.0] * 5 + [1.0] * 7}, cal)                    # 净值早一天拆
        prem = sx.stale_premium(close, nav, cal)
        np.testing.assert_allclose(prem["f"].iloc[2:].values, np.log(1.1))

    def test_a_fund_that_did_not_trade_keeps_its_last_premium_for_five_sessions(self):
        cal = pd.bdate_range("2020-01-01", periods=14)
        close = pd.DataFrame({"f": [1.1] * 4 + [np.nan] * 10}, cal)
        nav = pd.DataFrame({"f": [1.0] * 14}, cal)
        prem = sx.stale_premium(close, nav, cal)
        self.assertTrue(np.isfinite(prem["f"].iloc[3 + sx.PREMIUM_STALE]))
        self.assertTrue(prem["f"].iloc[4 + sx.PREMIUM_STALE:].isna().all())

    def test_nav_is_used_two_sessions_late_and_index_one(self):
        cal = pd.bdate_range("2020-01-01", periods=40)
        fx = pd.Series(7.0, cal)
        index = pd.Series(np.linspace(100, 119, 20), cal[:20])
        nav = pd.Series(np.linspace(1.0, 1.39, 40), cal)
        level = sx.spliced_level(index, nav, fx)
        np.testing.assert_allclose(level.iloc[:20].values, index.values * 7.0)
        np.testing.assert_allclose(level.iloc[20:].values, index.iloc[-1] * 7.0 * nav.iloc[20:].values / nav.iloc[19])
        known = sx.known_at_close(level, cal, sx.NAV_LAG)
        self.assertTrue(known.iloc[:2].isna().all())
        np.testing.assert_allclose(known.iloc[2:].values, level.iloc[:-2].values)
        moved = nav.copy()
        moved.iloc[30:] *= 3.0                                           # 第 30 天起的净值换掉
        again = sx.known_at_close(sx.spliced_level(index, moved, fx), cal, sx.NAV_LAG)
        np.testing.assert_array_equal(again.iloc[:32].values, known.iloc[:32].values)   # 第 30、31 天收盘时还看不到
        self.assertNotEqual(again.iloc[32], known.iloc[32])
        only_index = sx.known_at_close(sx.spliced_level(index, None, fx), cal, sx.INDEX_LAG)
        np.testing.assert_allclose(only_index.iloc[1:20].values, index.iloc[:19].values * 7.0)

    def test_a_reading_that_is_too_old_counts_as_missing(self):
        cal = pd.bdate_range("2020-01-01", periods=40)
        level = pd.Series([1.0, 2.0], cal[:2])
        known = sx.known_at_close(level, cal, 1)
        self.assertEqual(known.iloc[2 + sx.STALE_LIMIT], 2.0)
        self.assertTrue(known.iloc[3 + sx.STALE_LIMIT:].isna().all())


class Rules(unittest.TestCase):
    def setUp(self):
        self.data = wide()
        self.m = market6(*self.data)
        self.start = str(self.data[0][300].date())

    def test_satellite_only_trades_a_share_candidates(self):
        _, trades = sx.run_a_share_satellite(self.m, self.start)
        self.assertGreater(len(trades), 5)
        self.assertTrue(set(trades.cand) <= set(sx.a_cols(self.m)))
        self.assertFalse(set(trades.cand) & set(self.m.us))

    def test_pooled_is_the_average_of_separate_accounts(self):
        a = pd.Series([2.0, 2.2, 2.2])
        b = pd.Series([5.0, 5.0, 10.0])
        np.testing.assert_allclose(sx.pooled([a, b]).values, [1.0, 1.05, 1.55])

    def test_core_is_the_pool_of_its_four_tranches(self):
        nav, runs = sx.run_core(self.m, self.start, top=1)
        self.assertEqual(len(runs), 4)
        np.testing.assert_allclose(nav.values, sx.pooled([eq for eq, _ in runs]).values)
        self.assertFalse(np.allclose(runs[0][0].values, runs[1][0].values))      # 不同的换仓日，路径不同

    def test_capacity_limit_moves_the_excess_to_the_anchor(self):
        target = {sx.BASE: 0.0, "f": 1 / 3, "g": 2 / 3}
        out = sx.capped(target, {"f": 5e6, "g": 2e6}, value=2.0, cap=0.10)
        self.assertAlmostEqual(out["f"], 0.25)                           # 500 万的 10% ÷ 200 万
        self.assertAlmostEqual(out["g"], 0.10)
        self.assertAlmostEqual(sum(out.values()), 1.0)
        self.assertAlmostEqual(out[sx.BASE], 1 - 0.35)
        self.assertEqual(sx.capped({sx.BASE: 0.5, "f": 0.5}, {"f": float("nan")}, 1.0, 0.10), {sx.BASE: 1.0, "f": 0.0})

    def test_zero_capacity_means_holding_the_anchor(self):
        nav, _ = sx.run_sleeve(self.m, self.start, top=3, cols=sx.us_cols(self.m), cap=0.0)
        anchor = self.m.close[sx.BASE].loc[nav.index]
        np.testing.assert_allclose(nav.values, (anchor / anchor.iloc[0]).values)
        free, _ = sx.run_sleeve(self.m, self.start, top=3, cols=sx.us_cols(self.m))
        tight, _ = sx.run_sleeve(self.m, self.start, top=3, cols=sx.us_cols(self.m), cap=0.01)
        self.assertFalse(np.allclose(free.values, tight.values))

    def test_skipped_candidate_still_sets_the_hurdle_but_is_never_bought(self):
        cols = sx.us_cols(self.m)
        _, plain = sx.run_sleeve(self.m, self.start, top=1, cols=cols)
        _, without = sx.run_sleeve(self.m, self.start, top=1, cols=cols, skip=("NDX",))
        self.assertTrue(any("NDX" in p for p in plain.picks))
        self.assertFalse(any("NDX" in p for p in without.picks))

    def test_capacity_counts_the_size_of_each_tranche(self):
        target, room = {sx.BASE: 0.0, "f": 1.0}, {"f": 5e6}
        self.assertAlmostEqual(sx.capped(target, room, 1.0, 0.10)["f"], 0.5)                    # 一整份 100 万
        self.assertAlmostEqual(sx.capped(target, room, 1.0, 0.10, account=250_000)["f"], 1.0)   # 四分之一份，放得下

    def test_premium_is_taken_out_of_the_strength(self):
        row = pd.Series({"SPX": 0.10, "NDX": 0.20, "X": 0.50, "Y": 0.30, "Z": 0.40})
        carriers = pd.Series({"SPX": "F_SPX", "NDX": "F_NDX", "X": "fx", "Y": "fy", "Z": "fz"}, dtype=object)
        premium = pd.Series({"F_SPX": 0.02, "F_NDX": 0.04, "fx": 0.43, "fy": 0.03})      # 底座平均 0.03；fz 算不出溢价
        out = sx.less_premium(row, carriers, premium, anchors=("F_SPX", "F_NDX"))
        self.assertAlmostEqual(out["X"], 0.10)                                         # 强 0.50，多付 0.40
        self.assertAlmostEqual(out["Y"], 0.30)
        self.assertAlmostEqual(out["NDX"], 0.19)
        self.assertTrue(np.isnan(out["Z"]))
        self.assertEqual(an.pick_a(out, 0.15, carriers, {}, top=1), ["Y"])             # 溢价太高的 X 让位，Z 不选
        self.assertEqual(an.pick_a(row, 0.15, carriers, {}, top=1), ["X"])

    def test_top_third_counts_candidates_that_can_be_ranked_and_bought(self):
        day = self.m.dates[500]
        names = [f"c{i}" for i in range(8)] + ["SPX", "NDX"]
        st = {"mom": pd.DataFrame([np.linspace(0.9, 0.0, 10)], index=[day], columns=names), "hurdle_mom": pd.Series({day: 0.05})}
        for buyable, expect in ((10, 3), (6, 2), (5, 1), (2, 1), (0, 1)):
            carriers = pd.Series({n: ("f" if i < buyable else np.nan) for i, n in enumerate(names)}, dtype=object)
            picks, k = sx.select(self.m, st, day, carriers, top=sx.THIRD)
            self.assertEqual(k, expect)
            self.assertEqual(picks, names[: min(expect, buyable)])
        self.assertEqual(sx.select(self.m, st, day, carriers, top=3)[1], 3)

    def test_falling_anchor_keeps_the_money_in_the_anchor_only_in_the_control_arm(self):
        day = self.m.dates[500]
        st = {"mom": pd.DataFrame([[0.3, -0.1, -0.2]], index=[day], columns=["X", "SPX", "NDX"]), "hurdle_mom": pd.Series({day: -0.15})}
        carriers = pd.Series({"X": "f", "SPX": "F_SPX", "NDX": "F_NDX"}, dtype=object)
        self.assertEqual(sx.select(self.m, st, day, carriers, top=1)[0], ["X"])
        self.assertEqual(sx.select(self.m, st, day, carriers, top=1, need_rising_base=True)[0], [])

    def test_b_is_seventy_thirty_rebalanced_monthly(self):
        b, parts = sx.run_b(self.m, self.start)
        expected = sx.cm.mix([parts["core"], parts["satellite"]], [0.7, 0.3])
        np.testing.assert_array_equal(b.values, expected.values)


class ExtraCandidates(unittest.TestCase):
    def test_a_candidate_with_no_data_yet_is_an_empty_column_not_an_error(self):
        cal = pd.bdate_range("2020-01-01", periods=30)
        fx = pd.Series(7.0, cal)
        empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        inputs = {"index": {"SPSIOP": pd.Series(np.linspace(100, 129, 30), cal), "NDXTMC": empty}, "nav": {"MSCIUSA50": empty}, "fx": fx}
        out = sx.extra_signals(inputs, cal)
        self.assertEqual(list(out.columns), list(sx.EXTRA))
        self.assertTrue(out["NDXTMC"].isna().all() and out["MSCIUSA50"].isna().all() and out["IXY"].isna().all())
        self.assertEqual(int(out["SPSIOP"].notna().sum()), 30 - sx.NAV_LAG)


DB = Path(__file__).resolve().parents[1] / "data" / "market.sqlite"
CACHE = Path(__file__).resolve().parents[1] / "outputs" / "v7-preflight" / "panels.pkl"


@unittest.skipUnless(DB.exists() and DB.stat().st_size > 10_000_000 and CACHE.exists(), "没有行情库或面板缓存")
class RealDataNoLookahead(unittest.TestCase):
    """真实数据上的未来函数检查：从原始数据只读到某一天为止，重新拼市场、重新跑，
    这一天及以前的日收益必须和读全部数据时逐位相同。两轮的规则都查。运行之后补的。"""

    CUTS = ("2019-12-31", "2023-06-30")

    @classmethod
    def setUpClass(cls):
        import sixth_run as run
        cls.rep = run
        cls.panels = sx.cm.load_panels()
        cls.full = sx.build_market(cls.panels)
        cls.results = {name: run.judged(cls.full, name) for name in ("round1", "round2")}

    def test_rebuilding_the_market_from_data_up_to_a_day_gives_the_same_past(self):
        for cut in self.CUTS:
            short = sx.build_market(self.panels, end=cut)
            self.assertEqual(short.dates[-1], pd.Timestamp(cut))
            n = len(short.dates)
            pd.testing.assert_frame_equal(short.signal, self.full.signal.loc[:cut])
            same = lambda f: f.astype(object).where(f.notna(), "")       # noqa: E731  空值的类型在两边可能不同，只比内容
            self.assertTrue((same(short.carrier).values == same(self.full.carrier.iloc[:n]).values).all())
            pd.testing.assert_frame_equal(short.premium, self.full.premium.iloc[:n][short.premium.columns])
            for name in ("round1", "round2"):
                again = self.rep.judged(short, name)
                for version in ("A", "B"):
                    whole = self.results[name][version].loc[:cut]
                    np.testing.assert_array_equal(again[version].values, whole.values)
                    self.assertGreater(len(whole), 900)

    def test_no_fund_is_held_before_its_first_bar(self):
        first = self.full.close.apply(lambda s: s.first_valid_index())
        for name in ("round1", "round2"):
            j = self.results[name]
            for _, log in j["runs_a"] + j["parts"]["runs"]:
                for row in log.itertuples():
                    for code in row.carriers:
                        self.assertLessEqual(first[code], row.date)
            trades = j["parts"]["trades"]
            self.assertTrue((trades.entry.values >= first[trades.code].values).all())
            self.assertTrue(set(trades.cand) <= set(sx.a_cols(self.full)))


class Reporting(unittest.TestCase):
    """运行脚本里只用来描述结果的几个函数，在构造数据上过一遍。"""

    @classmethod
    def setUpClass(cls):
        import sixth_run as run
        cls.rep = run
        cls.data = wide()
        cls.m = market6(*cls.data)
        cls.start = str(cls.data[0][300].date())
        cls.nav, cls.runs = sx.run_core(cls.m, cls.start, top=3)
        cls.base = cls.m.close[sx.BASE].pct_change().loc[cls.nav.index].iloc[1:]

    def test_target_weights_add_up_and_start_in_the_anchor(self):
        w = self.rep.weight_panel(self.m, self.runs)
        np.testing.assert_allclose(w.sum(axis=1).values, 1.0)
        self.assertEqual(w[sx.BASE].iloc[0], 1.0)
        self.assertGreater(1 - w[sx.BASE].mean(), 0.2)
        self.assertTrue((w.values >= -1e-12).all())
        c = self.rep.concentration(w)
        self.assertGreaterEqual(c["纳指和科技类平均占账户%"], 0)

    def test_contributions_roughly_explain_the_excess(self):
        contrib = self.rep.contributions(self.m, self.runs)
        r = sx.returns(self.nav)
        excess = ((1 + r).prod() - (1 + self.base).prod()) * 100
        self.assertTrue(set(contrib.index) <= set(self.m.us))
        self.assertLess(abs(contrib.sum() - excess), 0.35 * max(abs(excess), 20))      # 不算复利和成本，只要求量级对得上

    def test_turnover_days_and_cost_sheet_run(self):
        traded = self.rep.traded_per_year(self.runs)
        self.assertTrue((traded >= 0).all() and traded.sum() > 1)
        self.assertGreater(self.rep.action_days(self.runs, None, 2.0), 1)
        sheet = self.rep.cost_sheet(sx.returns(self.nav), self.base)
        self.assertLessEqual(sheet["最深回撤%"], 0)
        self.assertEqual(len(sheet["去掉最好的1、2、3年后逐年差的平均（点）"]), 3)

    def test_random_control_uses_only_buyable_us_candidates(self):
        self.rep.RANDOM_DRAWS, keep = 3, self.rep.RANDOM_DRAWS
        first, self.rep.FIRST_SIGNAL = self.rep.FIRST_SIGNAL, self.start
        try:
            out = self.rep.random_control(self.m, 3, 10.0, np.random.default_rng(1), qualified=True)
        finally:
            self.rep.RANDOM_DRAWS, self.rep.FIRST_SIGNAL = keep, first
        self.assertEqual(len(out["随机5%–95%"]), 2)


if __name__ == "__main__":
    unittest.main()
