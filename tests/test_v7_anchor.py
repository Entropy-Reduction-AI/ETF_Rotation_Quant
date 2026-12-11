"""D53 引擎的检查：主要查未来函数。办法是把某一天之后的数据全部砍掉（或换掉），
这一天及以前的信号、载体、持仓、净值必须一模一样。只用构造数据，不读行情库。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402


def _walk(rng, n, drift=0.0003, vol=0.02, start=1.0):
    return start * np.exp(np.cumsum(rng.normal(drift, vol, n)))


def build(seed: int = 7, n: int = 900):
    """6 个美股候选、12 个 A 股候选；其中一部分有基金，基金上市日错开。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2014-01-01", periods=n)
    us = ["SPX", "NDX", "U1", "U2", "U3", "U4"]
    a = [f"A{k}" for k in range(12)]
    a_lv = pd.DataFrame({c: _walk(rng, n) for c in a}, index=dates)
    us_lv = pd.DataFrame({c: _walk(rng, n, 0.0005, 0.012) for c in us}, index=dates)
    signal = pd.concat([a_lv, us_lv.shift(1)], axis=1)
    mapping = {"SPX": ["F_SPX"], "NDX": ["F_NDX"], "U1": ["F_U1"], "A0": ["F_A0a", "F_A0b"], "A1": ["F_A1"],
               "A2": ["F_A2"], "A3": ["F_A3"], "A4": ["F_A4"], "A5": ["F_A5"]}
    listed = {"F_SPX": 0, "F_NDX": 0, "F_U1": 400, "F_A0a": 0, "F_A0b": 300, "F_A1": 0, "F_A2": 120, "F_A3": 500,
              "F_A4": 0, "F_A5": 650}
    levels = pd.concat([a_lv, us_lv], axis=1)
    close, open_, high, low, amount = {}, {}, {}, {}, {}
    for cand, funds in mapping.items():
        for f in funds:
            c = levels[cand] * np.exp(rng.normal(0, 0.003, n))
            o = c.shift(1).fillna(c.iloc[0]) * np.exp(rng.normal(0, 0.004, n))
            c[: listed[f]], o[: listed[f]] = np.nan, np.nan
            close[f], open_[f] = c, o
            high[f], low[f] = np.maximum(c, o) * 1.004, np.minimum(c, o) * 0.996
            amt = pd.Series(rng.uniform(1e6, 9e6, n), dates)
            amt[: listed[f]] = np.nan
            amount[f] = amt
    funds = {k: pd.DataFrame(v) for k, v in (("close", close), ("open", open_), ("high", high), ("low", low), ("amount", amount))}
    return dates, signal, mapping, funds, tuple(us)


def market(dates, signal, mapping, funds, us, upto=None) -> an.Market:
    """和 tradable_market 同样的拼法；upto 给出时把这一天之后的数据全部砍掉再拼。"""
    if upto is not None:
        dates = dates[: upto + 1]
        signal = signal.iloc[: upto + 1]
        funds = {k: v.iloc[: upto + 1] for k, v in funds.items()}
    eligible, median = an.eligibility(funds["close"], funds["amount"])
    carrier = an.choose_carriers(eligible, median, mapping, signal.columns)
    close = funds["close"].ffill()
    open_ = funds["open"].copy()
    atr = an.true_range_atr(funds).reindex(dates).ffill()
    base_o, base_c = an.composite(close[["F_SPX", "F_NDX"]], open_[["F_SPX", "F_NDX"]])
    close, open_, atr = close.copy(), open_.copy(), atr.copy()
    close[an.BASE], open_[an.BASE], atr[an.BASE] = base_c, base_o, np.nan
    tags = {"A0": ("a", "x"), "A1": ("a", "x"), "A2": ("a", "y"), "U1": ("us", "x")}
    return an.Market(close=close, open=open_, atr=atr, carrier=carrier, signal=signal, us=us, tags=tags)


class NoLookahead(unittest.TestCase):
    def setUp(self):
        self.data = build()
        self.full = market(*self.data)
        self.cut = 700
        self.short = market(*self.data, upto=self.cut)
        self.start = str(self.data[0][300].date())

    def test_precomputed_tables_do_not_change_when_the_future_is_removed(self):
        n = self.cut + 1
        pd.testing.assert_frame_equal(self.full.carrier.iloc[:n], self.short.carrier)
        pd.testing.assert_frame_equal(self.full.atr.iloc[:n], self.short.atr)
        pd.testing.assert_frame_equal(self.full.close.iloc[:n], self.short.close)
        a, b = an.strength(self.full.signal), an.strength(self.short.signal)
        for key in ("mom", "slow", "score", "strong"):
            pd.testing.assert_frame_equal(a[key].iloc[:n], b[key])

    def test_a_equity_and_picks_are_identical_up_to_the_cut(self):
        eq_full, log_full = an.run_a(self.full, self.start)
        eq_short, log_short = an.run_a(self.short, self.start)
        np.testing.assert_array_equal(eq_full.iloc[: len(eq_short)].values, eq_short.values)
        self.assertEqual(log_full.iloc[: len(log_short)].to_dict("records"), log_short.to_dict("records"))
        self.assertGreater(len(log_short), 10)

    def test_satellite_equity_and_trades_are_identical_up_to_the_cut(self):
        eq_full, tr_full = an.run_satellite(self.full, self.start)
        eq_short, tr_short = an.run_satellite(self.short, self.start)
        np.testing.assert_array_equal(eq_full.iloc[: len(eq_short)].values, eq_short.values)
        closed = tr_full[tr_full.exit <= eq_short.index[-1]]
        self.assertEqual(closed.to_dict("records"), tr_short.to_dict("records"))
        self.assertGreater(len(tr_short), 5)

    def test_changing_future_prices_does_not_change_the_past(self):
        dates, signal, mapping, funds, us = self.data
        rng = np.random.default_rng(99)
        def bump(f):
            keep = np.broadcast_to(np.arange(len(f))[:, None] <= self.cut, f.shape)
            return f.where(keep, f * rng.uniform(0.5, 2.0, f.shape))
        other = market(dates, bump(signal), mapping, {k: bump(v) for k, v in funds.items()}, us)
        for run in (an.run_a, an.run_satellite):
            base, _ = run(self.full, self.start)
            moved, _ = run(other, self.start)
            keep = base.index <= dates[self.cut]
            np.testing.assert_array_equal(base[keep].values, moved[keep].values)
            self.assertFalse(np.allclose(base[~keep].values, moved[~keep].values))


class Rules(unittest.TestCase):
    def test_us_signal_is_one_day_late(self):
        idx = pd.bdate_range("2020-01-01", periods=5)
        panels = {"A": pd.DataFrame({"a": [1, 2, 3, 4, 5.0]}, idx), "US": pd.DataFrame({"SPX": [10, 20, 30, 40, 50.0]}, idx)}
        signal, us = an.signal_panel(panels)
        self.assertEqual(us, ("SPX",))
        self.assertTrue(np.isnan(signal["SPX"].iloc[0]))
        self.assertEqual(signal["SPX"].iloc[1:].tolist(), [10, 20, 30, 40.0])
        self.assertEqual(signal["a"].tolist(), [1, 2, 3, 4, 5.0])

    def test_fund_is_not_buyable_before_listing_or_below_liquidity(self):
        idx = pd.bdate_range("2020-01-01", periods=12)
        close = pd.DataFrame({"f": [np.nan] * 4 + [1.0] * 8, "g": [1.0] * 12}, idx)
        amount = pd.DataFrame({"f": [np.nan] * 4 + [3e6] * 8, "g": [1e6] * 6 + [5e6] * 6}, idx)
        ok, med = an.eligibility(close, amount)
        self.assertFalse(ok["f"].iloc[:4].any())
        self.assertTrue(ok["f"].iloc[4:].all())                       # 上市当天就合格
        self.assertFalse(ok["g"].iloc[:8].any())                      # 5 日中位数还不到 200 万
        self.assertTrue(ok["g"].iloc[8:].all())
        carrier = an.choose_carriers(ok, med, {"x": ["f", "g"]}, ["x", "y"])
        self.assertTrue(carrier["x"].iloc[:4].isna().all())
        self.assertEqual(set(carrier["x"].iloc[4:]), {"f"})           # 选定以后不因为别的基金成交额更高而换
        self.assertTrue(carrier["y"].isna().all())

    def test_pick_a_needs_to_beat_the_anchor_and_keeps_one_per_sector(self):
        row = pd.Series({"SPX": 0.10, "NDX": 0.20, "A0": 0.50, "A1": 0.40, "A2": 0.30, "A3": 0.16, "A4": 0.12, "A9": 0.90})
        carriers = pd.Series({k: "x" for k in row.index if k != "A9"} | {"A9": np.nan}, dtype=object)
        tags = {"A0": ("a", "x"), "A1": ("a", "x")}
        self.assertEqual(an.pick_a(row, 0.15, carriers, tags), ["A0", "A2", "NDX"])       # A1 同行业让位，A9 买不到
        self.assertEqual(an.pick_a(row, 0.45, carriers, tags), ["A0"])                    # 只有一个比底座强
        self.assertEqual(an.pick_a(row, 0.95, carriers, tags), [])
        self.assertEqual(an.pick_a(row, 0.15, carriers, tags, dedup=False), ["A0", "A1", "A2"])
        self.assertEqual(an.pick_a(row, np.nan, carriers, tags), [])

    def test_a_holds_only_the_anchor_when_nothing_is_stronger(self):
        data = build(seed=3)
        m = market(*data)
        m.signal[["SPX", "NDX"]] = m.signal[["SPX", "NDX"]].values * np.exp(0.02 * np.arange(len(m.signal)))[:, None]
        eq, log = an.run_a(m, str(data[0][300].date()))
        self.assertTrue(all(set(p) <= {"SPX", "NDX"} for p in log.picks))

    def test_satellite_never_borrows(self):
        data = build(seed=11)
        m = market(*data)
        eq, trades = an.run_satellite(m, str(data[0][300].date()))
        self.assertTrue((eq > 0).all())
        self.assertLessEqual(trades.w.max(), 0.25 + 1e-9)
        open_now = pd.concat([pd.Series(1, trades.entry), pd.Series(-1, trades.exit)]).sort_index(kind="stable").groupby(level=0).sum().cumsum()
        self.assertLessEqual(open_now.max(), 8)

    def test_composite_returns_to_half_and_half_each_month(self):
        idx = pd.bdate_range("2020-01-27", periods=10)
        close = pd.DataFrame({"a": np.linspace(1, 2, 10), "b": np.ones(10)}, idx)
        o, c = an.composite(close, close.shift(1).fillna(1.0))
        jan = close["a"].iloc[:5] / close["a"].iloc[0]
        np.testing.assert_allclose(c.iloc[:5].values, (0.5 * jan + 0.5).values)
        feb_first = idx.get_loc(idx[idx.month == 2][0])
        step = close["a"].iloc[feb_first] / close["a"].iloc[feb_first - 1]
        np.testing.assert_allclose(c.iloc[feb_first] / c.iloc[feb_first - 1], 0.5 * step + 0.5)

    def test_insurance_switches_at_the_next_open_not_the_same_close(self):
        idx = pd.bdate_range("2019-01-01", periods=420)
        base = pd.Series(np.r_[np.linspace(1, 2, 300), np.linspace(2, 1, 120)], idx)
        bond = pd.Series(1.0, idx)
        o, c = an.insured(base.shift(1).fillna(1.0), base, bond, bond, base, cost=0.0)
        ratio = (c / c.shift(1)) / (base / base.shift(1))
        first_off = ratio[ratio.sub(1).abs() > 1e-9].index[0]
        months = idx.month.values
        month_ends = idx[:-1][months[1:] != months[:-1]]
        self.assertGreater(first_off, month_ends[month_ends < first_off][-1])      # 月末定，之后才换
        self.assertLess(c.iloc[-1], 2.0)
        self.assertGreater(c.iloc[-1], base.iloc[-1])


REAL = cm.CACHE / "panels.pkl"
DB = cm.ROOT / "data" / "market.sqlite"


@unittest.skipUnless(REAL.exists() and DB.exists() and DB.stat().st_size > 10 ** 6, "没有行情库或面板缓存")
class RealDataNoLookahead(unittest.TestCase):
    """复核人（2026-12-11）指出上面的检查只用构造数据。这里在真实数据上走 tradable_market 这条路：
    只装到某一天的市场，和装到最后再截取的市场，必须一模一样；两套规则在这一天以前的净值也必须一样。"""

    @classmethod
    def setUpClass(cls):
        cls.panels = cm.load_panels()
        cls.cut = "2021-06-30"
        cls.full = an.tradable_market(cls.panels)
        cls.short = an.tradable_market(cls.panels, end=cls.cut)

    def test_market_tables_built_to_the_cut_equal_the_full_ones(self):
        for name in ("atr", "close", "open"):
            short = getattr(self.short, name)
            np.testing.assert_array_equal(getattr(self.full, name).loc[:self.cut][short.columns].values, short.values)
        short = self.short.carrier.astype(object).fillna("")
        full = self.full.carrier.loc[:self.cut][short.columns].astype(object).fillna("")
        self.assertTrue((full.values == short.values).all())
        self.assertGreater((short.values != "").sum(), 10000)

    def test_insured_base_built_to_the_cut_equals_the_full_one(self):
        full = an.tradable_market(self.panels, insurance=True).close[an.BASE].loc[:self.cut]
        short = an.tradable_market(self.panels, insurance=True, end=self.cut).close[an.BASE]
        np.testing.assert_array_equal(full.values, short.values)

    def test_both_rules_give_the_same_equity_up_to_the_cut(self):
        for run in (an.run_a, an.run_satellite):
            full, _ = run(self.full, "2015-12-31")
            short, _ = run(self.short, "2015-12-31")
            np.testing.assert_array_equal(full.loc[:self.cut].values, short.values)

    def test_no_fund_is_bought_before_its_first_bar(self):
        _, log = an.run_a(self.full, "2015-12-31")
        first = self.full.close.apply(lambda s: s.first_valid_index())
        for _, row in log.iterrows():
            for code in row.carriers:
                self.assertLessEqual(first[code], row.date)
        _, trades = an.run_satellite(self.full, "2015-12-31")
        self.assertTrue((trades.entry > trades.code.map(first)).all())

    def test_two_rulers_always_have_enough_candidates_in_the_judged_window(self):
        st = an.strength(self.full.signal)
        ok = (st["slow"].notna() & st["score"].notna()).sum(axis=1).loc["2015-12-31":]
        self.assertGreaterEqual(int(ok.min()), an.MIN_CANDIDATES)


if __name__ == "__main__":
    unittest.main()
