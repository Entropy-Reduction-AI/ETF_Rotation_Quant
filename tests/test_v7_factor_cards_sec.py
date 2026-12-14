"""美国行业盈利动量的检查。只用构造数据。

- 一份报告从申报日那个月的月末起才进读数；过了时限就不再算；同一家公司只算最新的一份；
- 把某个月以后申报的报告全部拿掉，之前的读数逐位不变；
- SIC 代码归到 French 的行业；公司太少的行业没有读数。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "preflight_v7"))
import factor_cards as fc  # noqa: E402
import factor_cards_sec as us  # noqa: E402

MONTHS = pd.date_range("2010-01-31", periods=60, freq="ME")
RANGES = [(100, 199, "Agric"), (2000, 2099, "Food")]


def pool(filings: pd.DataFrame) -> fc.Pool:
    return fc.Pool("美国 49 个行业", pd.DataFrame(0.0, MONTHS, ["Agric", "Food", "Other"]), extras={"filings": filings.sort_values("filed").reset_index(drop=True)})


def filing(cik, industry, filed, delta, equity=100.0):
    return {"cik": str(cik), "industry": industry, "filed": pd.Timestamp(filed), "delta": delta, "equity": equity}


class Mapping(unittest.TestCase):
    def test_sic_codes_map_to_industries(self):
        got = us.industry_of(pd.Series(["0150", "2011", "9999", None, "abc"]), RANGES)
        self.assertEqual(got.tolist()[:3], ["Agric", "Food", "Other"])
        self.assertTrue(got.iloc[3] is None and got.iloc[4] is None)

    @unittest.skipUnless(us.SIC.exists(), "French 的行业划分文件在数据的 PR（#406）里，合入以前跳过")
    def test_real_definition_file_has_49_industries_named_like_the_return_file(self):
        names = {name for _, _, name in us.sic_ranges()}
        self.assertEqual(len(names), 49)
        self.assertEqual(names, set(fc.read_block("49_Industry_Portfolios_CSV.zip", "Average Value Weighted Returns -- Monthly", 6).columns))
        self.assertEqual(us.industry_of(pd.Series(["3674", "1311"])).tolist(), ["Chips", "Oil"])


class Signal(unittest.TestCase):
    def setUp(self):
        rows = [filing(c, "Agric", "2011-05-10", 5.0) for c in range(5)]             # 5 家公司，5 月 10 日申报
        rows += [filing(c, "Food", "2011-05-20", -2.0) for c in range(10, 14)]       # 只有 4 家，不够
        self.filings = pd.DataFrame(rows)

    def test_a_filing_counts_from_the_month_end_after_it_is_filed_until_it_goes_stale(self):
        s = us.sig_earn(pool(self.filings), stale=6)
        self.assertTrue(s["Agric"].loc[:"2011-04-30"].isna().all())
        self.assertAlmostEqual(s["Agric"].loc["2011-05-31"], 5 * 5.0 / (5 * 100.0))
        self.assertAlmostEqual(s["Agric"].loc["2011-10-31"], 0.05)
        self.assertTrue(np.isnan(s["Agric"].loc["2011-11-30"]))                       # 11 月 10 日过了 6 个月
        self.assertTrue(s["Food"].isna().all())                                       # 不足 5 家

    def test_only_the_latest_filing_of_a_company_counts(self):
        more = pd.concat([self.filings, pd.DataFrame([filing(0, "Agric", "2011-08-09", 25.0)])])
        s = us.sig_earn(pool(more), stale=6)
        self.assertAlmostEqual(s["Agric"].loc["2011-07-31"], 0.05)
        self.assertAlmostEqual(s["Agric"].loc["2011-08-31"], (4 * 5.0 + 25.0) / 500.0)

    def test_removing_later_filings_does_not_change_earlier_readings(self):
        rng = np.random.default_rng(0)
        rows = [filing(c, ind, MONTHS[m] - pd.Timedelta(days=int(rng.integers(0, 25))), float(rng.normal(0, 5)), float(rng.uniform(50, 500)))
                for ind in ("Agric", "Food") for c in range(8) for m in range(3, 60, 3)]
        full = pd.DataFrame([{**r, "cik": r["cik"] + r["industry"]} for r in rows])
        cut = MONTHS[35]
        a, b = us.sig_earn(pool(full)), us.sig_earn(pool(full[full.filed <= cut]))
        pd.testing.assert_frame_equal(a.loc[:cut], b.loc[:cut])
        self.assertGreater(int(a.loc[:cut].notna().sum().sum()), 40)
        self.assertTrue(b.loc[MONTHS[45]:].isna().all().all())

    @unittest.skipUnless(us.SIC.exists(), "French 的行业划分文件在数据的 PR（#406）里，合入以前跳过")
    def test_change_is_scaled_to_one_quarter(self):
        csv = "\n".join(["adsh,cik,sic,form,period,fp,filed,quarters,income,income_last_year,equity",
                         "a,1,0150,10-Q,2020-06-30,Q2,2020-08-01,2,30,10,100",
                         "b,2,0150,10-K,2020-12-31,FY,2021-02-20,4,80,40,100",
                         "c,3,0150,10-Q,2020-03-31,Q1,2020-05-01,1,,5,100"]) + "\n"
        path = Path("/tmp/test-filings.csv")
        path.write_text(csv)
        f = us.load_filings(path)
        self.assertEqual(sorted(f.delta.tolist()), [10.0, 10.0])                       # (30−10)÷2 和 (80−40)÷4；缺数的那份被丢掉
        self.assertEqual(set(f.industry), {"Agric"})


if __name__ == "__main__":
    unittest.main()
