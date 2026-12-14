"""因子卡评估器的检查。只用构造数据。

- 每个登记的因子（默认参数和对照参数）：砍掉某个月以后的数据，这个月及以前的信号逐位不变；
- 准确度的算法和 pandas 自带的逐行名次相关一致；埋进去的信号量得出来，纯噪音量不出来；
- 几个容易写错的时间对齐：同月季节性、12−7、年度的账面市值比。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import factor_cards as fc  # noqa: E402


def synthetic(seed: int = 5, years: int = 14, names: int = 30) -> fc.Pool:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("1990-01-01", periods=years * 252)
    cols = [f"i{k}" for k in range(names)]
    market_d = rng.normal(0.0003, 0.01, len(days))
    daily = pd.DataFrame(market_d[:, None] * rng.uniform(0.6, 1.4, names) + rng.normal(0, 0.012, (len(days), names)), days, cols)
    daily.iloc[:400, :4] = np.nan                                       # 有几个行业晚开始
    monthly = (1 + daily).groupby(daily.index.to_period("M")).prod(min_count=15) - 1
    monthly.index = monthly.index.to_timestamp("M")
    months = monthly.index
    factors = pd.DataFrame({"Mkt-RF": rng.normal(0.005, 0.04, len(months)), "SMB": rng.normal(0, 0.03, len(months)),
                            "HML": rng.normal(0, 0.03, len(months)), "RF": 0.002}, months)
    yrs = range(months[0].year, months[-1].year + 1)
    table = lambda: pd.DataFrame(rng.uniform(0.2, 2.0, (len(yrs), names)), list(yrs), cols)  # noqa: E731
    extras = {"beme_sum": table(), "beme_vw": table(), "firms": pd.DataFrame(rng.integers(5, 80, (len(months), names)).astype(float), months, cols),
              "size": pd.DataFrame(rng.uniform(10, 500, (len(months), names)), months, cols)}
    return fc.Pool("构造", monthly, daily, (factors["Mkt-RF"] + factors["RF"]).rename("market"), factors, extras)


class NoLookahead(unittest.TestCase):
    def test_every_registered_signal_is_unchanged_when_the_future_is_removed(self):
        pool = synthetic()
        cut = pool.monthly.index[130]
        short = pool.upto(cut)
        self.assertEqual(short.monthly.index[-1], cut)
        checked = 0
        for spec in fc.SPECS:
            for label, params in (("默认", spec.default), *spec.variants):
                full, part = spec.signal(pool, **params), spec.signal(short, **params)
                pd.testing.assert_frame_equal(full.loc[:cut], part, check_freq=False, obj=f"{spec.key} {label}")
                self.assertGreater(int(part.notna().sum().sum()), 100, f"{spec.key} {label} 没有读数")
                checked += 1
        self.assertGreaterEqual(checked, 25)

    def test_state_readings_and_weights_only_use_the_past(self):
        state = pd.Series(np.random.default_rng(1).uniform(1, 2, 200), pd.date_range("2000-01-31", periods=200, freq="ME"))
        w = fc.scale_rule(state)
        moved = state.copy()
        moved.iloc[150:] *= 5
        np.testing.assert_array_equal(fc.scale_rule(moved).iloc[:150].values, w.iloc[:150].values)
        self.assertTrue((w.dropna() <= 1.0).all() and w.iloc[:59].isna().all())


class Alignment(unittest.TestCase):
    def setUp(self):
        self.months = pd.date_range("2000-01-31", periods=96, freq="ME")

    def test_seasonality_reads_the_calendar_month_being_predicted(self):
        r = pd.DataFrame({"a": [m.month / 100 for m in self.months]}, self.months)     # 一月都是 1%，二月都是 2%……
        s = fc.sig_season(fc.Pool("x", r), years=3, min_years=3)
        self.assertTrue(s["a"].iloc[:35].isna().all())
        for i in range(36, 95):
            self.assertAlmostEqual(s["a"].iloc[i], self.months[i + 1].month / 100)

    def test_twelve_to_seven_and_twelve_minus_one_windows(self):
        r = pd.DataFrame({"a": 0.0}, self.months)
        t = 50                                                                          # 在第 50 个月月末出信号，预测第 51 个月
        for back, in_12_7, in_12_1 in ((0, False, False), (1, False, True), (5, False, True), (6, True, True), (11, True, True), (12, False, False)):
            x = r.copy()
            x.iloc[t - back] = 0.10
            pool = fc.Pool("x", x)
            self.assertEqual(abs(fc.sig_window(pool, 12, 7)["a"].iloc[t]) > 1e-9, in_12_7, back)
            self.assertEqual(abs(fc.sig_mom(pool)["a"].iloc[t]) > 1e-9, in_12_1, back)

    def test_annual_book_to_market_is_used_from_the_end_of_june(self):
        table = pd.DataFrame({"a": [1.0, 2.0, 4.0]}, [2000, 2001, 2002])
        pool = fc.Pool("x", pd.DataFrame({"a": 0.0}, self.months), extras={"beme_sum": table})
        s = fc.sig_value(pool)["a"]
        self.assertAlmostEqual(s.loc["2001-05-31"], np.log(1.0))
        self.assertAlmostEqual(s.loc["2001-06-30"], np.log(2.0))
        self.assertAlmostEqual(s.loc["2002-05-31"], np.log(2.0))
        self.assertAlmostEqual(s.loc["2002-06-30"], np.log(4.0))

    def test_high_is_one_at_a_new_high_and_max_is_negative_of_the_biggest_day(self):
        days = pd.bdate_range("2000-01-03", periods=600)
        d = pd.DataFrame({"up": 0.001, "down": -0.001}, days)
        d.loc[days[590], "down"] = 0.05
        monthly = (1 + d).groupby(d.index.to_period("M")).prod() - 1
        monthly.index = monthly.index.to_timestamp("M")
        pool = fc.Pool("x", monthly, d)
        high = fc.sig_high(pool, 252)
        self.assertAlmostEqual(high["up"].dropna().iloc[-1], 1.0)
        self.assertLess(high["down"].dropna().iloc[-2], 0.9)
        self.assertAlmostEqual(fc.sig_max(pool)["down"].loc[monthly.index[-2]:].min(), -0.05)
        self.assertAlmostEqual(fc.sig_max(pool)["up"].dropna().iloc[5], -0.001)


class Measures(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(11)
        self.months = pd.date_range("1950-01-31", periods=600, freq="ME")
        cols = [f"i{k}" for k in range(40)]
        self.z = pd.DataFrame(rng.standard_normal((600, 40)), self.months, cols)
        noise = pd.DataFrame(rng.standard_normal((600, 40)), self.months, cols)
        self.r = (0.10 * self.z.shift(1) + noise).fillna(0.0) * 0.05                    # 下个月收益里有 10% 来自这个月的信号
        self.noise = pd.DataFrame(rng.standard_normal((600, 40)), self.months, cols)

    def test_rank_correlation_matches_pandas_row_by_row(self):
        s = self.z.copy()
        s.iloc[::7, 3] = np.nan
        ic = fc.ic_series(s, self.r, 1, 20)
        fwd = self.r.shift(-1)
        for i in (5, 77, 300):
            row = pd.concat([s.iloc[i], fwd.iloc[i]], axis=1).dropna()
            self.assertAlmostEqual(ic.loc[self.months[i + 1]], row.iloc[:, 0].rank().corr(row.iloc[:, 1].rank()), places=12)
        self.assertEqual(ic.index[0], self.months[1])

    def test_planted_signal_is_found_and_noise_is_not(self):
        found, none = fc.stat(fc.ic_series(self.z, self.r, 1, 20)), fc.stat(fc.ic_series(self.noise, self.r, 1, 20))
        self.assertAlmostEqual(found["准确度"], 0.095, delta=0.03)   # 理论值约 0.095，600 个月的误差约 ±0.007
        self.assertGreater(found["t"], 10)
        self.assertLess(abs(none["t"]), 3)
        self.assertLess(abs(fc.stat(fc.ic_series(self.z, self.r, 3, 20))["t"]), 3)      # 只管下一个月，隔两个月就没有了

    def test_top_third_hit_rate_bits_and_residual(self):
        tt = fc.top_third(self.z, self.r, 20)
        self.assertGreater(tt["hit"].mean(), tt["random"].mean() + 0.02)
        self.assertAlmostEqual(tt["random"].mean(), 13 / 40)
        self.assertGreater(tt["spread"].mean(), 0)
        self.assertGreater(tt["turn"].mean(), 0.5)                                       # 信号每月重新抽，换手很高
        span = ("1950-01", "1999-12")
        self.assertGreater(fc.bits(self.z, self.r, span, 20), 2.0)
        self.assertLess(fc.bits(self.noise, self.r, span, 20), 0.5)
        mixed = self.z + 0.5 * self.noise
        self.assertLess(abs(fc.stat(fc.residual_ic(mixed, self.z, self.r, 20))["t"]), 3)  # 去掉 z 以后只剩噪音
        self.assertGreater(fc.stat(fc.residual_ic(self.z, self.noise, self.r, 20))["t"], 10)
        self.assertGreater(fc.signal_corr(mixed, self.z, 20).mean(), 0.8)

    def test_state_card_flags_a_state_that_really_hurts(self):
        rng = np.random.default_rng(2)
        months = pd.date_range("1927-06-30", periods=1060, freq="ME")
        state = pd.Series(np.exp(rng.normal(0, 0.5, 1060)), months)
        spread = pd.Series(0.004 - 0.006 * (state.values > 1.2) + rng.normal(0, 0.02 * state.values), months + pd.offsets.MonthEnd(1))
        out = fc.state_card("x", "", "", state, spread)
        self.assertLess(out["1927–2015"]["高减低的 t"], -3)
        self.assertGreater(out["1927–2015"]["缩了_每担 1 点偏离多赚"], out["1927–2015"]["不缩_每担 1 点偏离多赚"])
        flat = fc.state_card("x", "", "", state, pd.Series(rng.normal(0.003, 0.02, 1060), months + pd.offsets.MonthEnd(1)))
        self.assertEqual(flat["验收"]["各条"]["读数高的月份之后明显更差（高减低的 t ≤ −3）"], False)


class Cards(unittest.TestCase):
    def test_cards_and_composite_run_on_a_synthetic_pool(self):
        pool = synthetic(years=16)
        fc.MIN_NAMES["构造"] = 15
        base = fc.sig_mom(pool)
        for key in ("MOM", "SEAS", "VALUE"):
            c = fc.card(fc.SPEC[key], pool, pool, base, base)
            self.assertIn(c["验收"]["结论"], ("过关", "不过关", "过关，但和 12−1 是同一族"))
            self.assertEqual(set(c["分段"]), set(fc.SEGMENTS))
        comp = fc.composite(pool, ["MOM", "SEAS"])
        self.assertTrue(((comp.dropna(how="all") > 0) | comp.dropna(how="all").isna()).all().all())
        states = fc.state_cards(pool)
        self.assertEqual(set(states), {"VOLSCALE", "DISPERSION"})


if __name__ == "__main__":
    unittest.main()
