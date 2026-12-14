"""申万行业因子卡的检查。只用构造数据。

- 月收益 = 当月涨跌幅 + 上个月末的股息率 ÷ 12；晚出现的行业在出现之前没有读数；
- 每个登记的因子（默认参数和对照参数）：砍掉某个月以后的数据，之前的信号逐位不变；
- 净资产收益率 = 市净率 ÷ 市盈率，和价格无关；盈利动量、便宜、异常换手的方向和对齐。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import factor_cards as fc  # noqa: E402
import factor_cards_sw as sw  # noqa: E402


def long_table(seed: int = 4, months: int = 150, names: int = 18, late: int = 3) -> pd.DataFrame:
    """造一张和申万月度分析表同样列名的长表。最后 late 个行业从第 40 个月才出现。"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2000-01-31", periods=months, freq="BME")                  # 每个月最后一个工作日
    rows = []
    for j in range(names):
        start = 40 if j >= names - late else 0
        pb, pe = 2.0 + j * 0.1, 20.0 + j
        for i, d in enumerate(dates):
            if i < start:
                continue
            pct = rng.normal(0.8, 6.0)
            pb *= 1 + pct / 100
            pe *= (1 + pct / 100) * (1 + (rng.normal(0, 0.03) if d.month in (4, 8, 10) else 0.0))   # 财报只在 4、8、10 月更新
            rows.append({"指数代码": f"8010{j:02d}", "指数名称": f"行业{j}", "发布日期": d.date().isoformat(), "收盘指数": 1000.0, "涨跌幅": round(pct, 2),
                         "市盈率": pe, "市净率": pb, "股息率": 1.2 + 0.1 * j, "换手率": float(rng.uniform(10, 60)), "成交额占比": float(rng.uniform(1, 8))})
    return pd.DataFrame(rows)


class SwPool(unittest.TestCase):
    def setUp(self):
        self.table = long_table()
        self.pool = sw.pool_from_table(self.table, "申万一级行业")

    def test_monthly_return_is_published_change_plus_last_months_dividend_yield(self):
        code = "801000"
        t = self.table[self.table["指数代码"] == code].reset_index(drop=True)
        r = self.pool.monthly[code]
        self.assertAlmostEqual(r.iloc[0], t["涨跌幅"].iloc[0] / 100)                      # 第一个月没有上个月的股息率
        self.assertAlmostEqual(r.iloc[5], t["涨跌幅"].iloc[5] / 100 + t["股息率"].iloc[4] / 1200)
        self.assertEqual(self.pool.monthly.index[0], pd.Timestamp(t["发布日期"].iloc[0]) + pd.offsets.MonthEnd(0))

    def test_an_industry_that_appears_late_has_no_reading_before_it_appears(self):
        late = self.pool.monthly["801017"]
        self.assertTrue(late.iloc[:40].isna().all())
        self.assertTrue(late.iloc[40:].notna().all())
        self.assertTrue(sw.sig_earn(self.pool)["801017"].iloc[:52].isna().all())          # 还要再攒 12 个月

    def test_every_registered_signal_is_unchanged_when_the_future_is_removed(self):
        cut = self.pool.monthly.index[110]
        short = sw.upto(self.pool, cut)
        checked = 0
        for spec in sw.SPECS:
            for label, params in (("默认", spec.default), *spec.variants):
                full, part = spec.signal(self.pool, **params), spec.signal(short, **params)
                pd.testing.assert_frame_equal(full.loc[:cut], part, check_freq=False, obj=f"{spec.key} {label}")
                self.assertGreater(int(part.notna().sum().sum()), 100, f"{spec.key} {label} 没有读数")
                checked += 1
        self.assertEqual(checked, sum(1 + len(s.variants) for s in sw.SPECS))

    def test_roe_does_not_move_with_price_and_earnings_momentum_is_its_change(self):
        roe = sw.roe(self.pool)["801000"]
        change = roe.diff().abs()
        quiet = change[~change.index.month.isin([4, 8, 10])].dropna()
        busy = change[change.index.month.isin([4, 8, 10])].dropna()
        self.assertLess(quiet.max(), 1e-9)                                                 # 没有财报的月份，价格再怎么动读数也不变
        self.assertGreater(busy.mean(), 1e-4)
        earn = sw.sig_earn(self.pool, 12)["801000"]
        self.assertAlmostEqual(earn.iloc[30], roe.iloc[30] - roe.iloc[18])

    def test_cheap_and_quiet_score_high(self):
        months = pd.date_range("2010-01-31", periods=14, freq="ME")
        frame = lambda a, b: pd.DataFrame({"a": a, "b": b}, months)                        # noqa: E731
        pool = fc.Pool("x", frame(0.0, 0.0), extras={"pb": frame(1.0, 4.0), "pe": frame(10.0, 40.0), "dy": frame(3.0, 1.0),
                                                     "turn": frame([10.0] * 13 + [10.0], [10.0] * 13 + [30.0]), "share": frame(2.0, 2.0)})
        self.assertGreater(sw.sig_bp(pool)["a"].iloc[-1], sw.sig_bp(pool)["b"].iloc[-1])
        self.assertGreater(sw.sig_bp(pool, kind="ep")["a"].iloc[-1], sw.sig_bp(pool, kind="ep")["b"].iloc[-1])
        self.assertGreater(sw.sig_dy(pool)["a"].iloc[-1], sw.sig_dy(pool)["b"].iloc[-1])
        ab = sw.sig_abturn(pool)
        self.assertAlmostEqual(ab["a"].iloc[-1], -1.0)
        self.assertAlmostEqual(ab["b"].iloc[-1], -30.0 / ((11 * 10 + 30) / 12))
        self.assertTrue(ab.iloc[:11].isna().all().all())

    def test_cards_run_and_describe_finds_the_reporting_months(self):
        d = sw.describe(self.pool)
        share = d["净资产收益率读数每月变动的平均幅度（各月占全年的比例%）"]
        self.assertAlmostEqual(share[4] + share[8] + share[10], 100.0, delta=0.5)
        base = fc.sig_mom(self.pool)
        c = fc.card(sw.SPEC["EARN"], self.pool, None, base, None, sw.SW)
        self.assertIn(sw.SW.holdout_label, c)
        self.assertIn("最强三分之一比平均多_t", c["靠近赢家"])
        self.assertIsNone(c["验收"]["各条"]["别的市场方向相同"])
        comp = fc.composite_card(self.pool, ["MOM", "EARN"], sw.SW, sw.SPEC)
        self.assertIn("验收窗口", comp)


if __name__ == "__main__":
    unittest.main()
