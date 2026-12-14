"""因子卡第三批：美国 49 个行业的盈利动量，从成份公司的财报自己算。
登记见 operations/planning/2026-12-14-d62-v7-factor-card-us-earnings-registration.md。评估器沿用 factor_cards.py。

数据：SEC 的 Financial Statement Data Sets 里每家公司每份季报、年报（data/research/sec-earnings/filings.csv.gz，
由 fetch_sec.py 抽出）。公司按 SEC 登记的 SIC 代码归到 French 的 49 个行业，和行业收益用的是同一套划分。

防未来函数：一份报告从它的申报日（filed）那天起才算数；去年同期的数取自同一份报告里的对比数。

用法：python scripts/preflight_v7/factor_cards_sec.py [describe]
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import factor_cards as fc  # noqa: E402

SRC = cm.ROOT / "data" / "research" / "sec-earnings" / "filings.csv.gz"
SIC = cm.ROOT / "data" / "research" / "french-industry" / "Siccodes49.zip"
MIN_FIRMS = 5
US = fc.Windows(main=("2010-07", "2026-10"),
                segments={"2010–2015": ("2010-07", "2015-12"), "2016–2020": ("2016-01", "2020-12"), "2021–2026": ("2021-01", "2026-10")},
                holdout=("2099-01", "2099-12"), holdout_label="留出段（这一批没有，历史只有 16 年）", cost=cm.COST)


def sic_ranges() -> list[tuple[int, int, str]]:
    """French 的 49 个行业各自包含哪些 SIC 代码段。"""
    with zipfile.ZipFile(SIC) as z:
        lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    out, name = [], None
    for line in lines:
        parts = line.split()
        if not parts:
            continue
        if parts[0].isdigit() and len(parts[0]) <= 2:
            name = parts[1]
        elif "-" in parts[0] and name:
            lo, hi = parts[0].split("-")
            out.append((int(lo), int(hi), name))
    return out


def industry_of(sic: pd.Series, ranges: list | None = None) -> pd.Series:
    code = pd.to_numeric(sic, errors="coerce")
    out = pd.Series("Other", index=sic.index, dtype=object)
    out[code.isna()] = None
    for lo, hi, name in ranges or sic_ranges():
        out[(code >= lo) & (code <= hi)] = name
    return out


def load_filings(path: Path = SRC) -> pd.DataFrame:
    f = pd.read_csv(path, dtype={"adsh": str, "cik": str, "sic": str}, parse_dates=["period", "filed"])
    f = f.dropna(subset=["income", "income_last_year", "equity", "quarters"])
    f["delta"] = (f.income - f.income_last_year) / f.quarters            # 年初至今的净利润比去年同期多多少，折成每季度
    f["industry"] = industry_of(f.sic)
    return f.dropna(subset=["industry"]).sort_values("filed").reset_index(drop=True)


def us_pool(filings: pd.DataFrame | None = None) -> fc.Pool:
    pool = fc.french_pool()
    pool.extras["filings"] = load_filings() if filings is None else filings
    return pool


def sig_earn(p: fc.Pool, stale: int = 6) -> pd.DataFrame:
    """行业盈利动量：每个月末，每家公司取最近 stale 个月内申报的最新一份报告，
    行业内把“净利润的同比变化（每季度）”加总，除以行业净资产合计。不足 MIN_FIRMS 家公司的行业没有读数。"""
    f = p.extras["filings"]
    months = p.monthly.index[p.monthly.index >= f.filed.min()]
    filed = f.filed.values
    rows = {}
    for m in months:
        lo, hi = np.searchsorted(filed, np.datetime64(m - pd.DateOffset(months=stale)), side="right"), np.searchsorted(filed, np.datetime64(m), side="right")
        latest = f.iloc[lo:hi].drop_duplicates("cik", keep="last")
        g = latest.groupby("industry").agg(delta=("delta", "sum"), equity=("equity", "sum"), firms=("cik", "size"))
        ok = (g.firms >= MIN_FIRMS) & (g.equity > 0)
        rows[m] = (g.delta / g.equity)[ok]
    return pd.DataFrame(rows).T.reindex(index=p.monthly.index, columns=p.monthly.columns)


SPECS = (
    fc.Spec("MOM", "12−1 强弱（同一个窗口上重算，量独立性用）", fc.sig_mom, {"lookback": 12, "skip": 1},
            (("6−1", {"lookback": 6, "skip": 1}), ("24−1", {"lookback": 24, "skip": 1})), "Jegadeesh、Titman 1993", "行业层面的消息被慢慢消化"),
    fc.Spec("EARN", "盈利动量：成份公司净利润的同比变化 ÷ 净资产", sig_earn, {"stale": 6},
            (("只用 4 个月内的报告", {"stale": 4}), ("用 9 个月内的报告", {"stale": 9})),
            "Chan、Jegadeesh、Lakonishok 1996；Novy-Marx 2015", "盈利在变好，价格反应不足"),
)
SPEC = {s.key: s for s in SPECS}


def describe(p: fc.Pool) -> dict:
    f = p.extras["filings"]
    signal = sig_earn(p)
    count = signal.notna().sum(axis=1)
    return {"报告数": int(len(f)), "公司数": int(f.cik.nunique()), "申报日起止": [str(f.filed.min().date()), str(f.filed.max().date())],
            "有读数的行业个数（每年最少的一个月）": {int(y): int(v) for y, v in count[count.index >= "2009-06"].groupby(count[count.index >= "2009-06"].index.year).min().items()},
            "每年的报告数": {int(y): int(v) for y, v in f.groupby(f.filed.dt.year).size().items()},
            "归不到 48 个具体行业、落在 Other 里的报告占%": round(100 * float((f.industry == "Other").mean()), 1)}


def main(mode: str = "all") -> None:
    pd.set_option("display.width", 260)
    pool = us_pool()
    if mode == "describe":
        print(json.dumps(describe(pool), ensure_ascii=False))
        return
    base = fc.sig_mom(pool)
    cards = {s.key: fc.card(s, pool, None, base, None, US) for s in SPECS}
    res = {"说明": "D62 登记的因子卡。美国 49 个行业，被预测的月份 2010-07 → 2026-10。成本按单边 0.05%。", "数据": describe(pool), "因子卡": cards,
           "合成（等权）": {" + ".join(k): fc.composite_card(pool, k, US, SPEC) for k in (["MOM"], ["MOM", "EARN"])}}
    for k, c in cards.items():
        near = c["靠近赢家"]
        print(k, c["准确度"], "| 三段", [v.get("准确度") for v in c["分段"].values()], "| 参数对照", [v.get("准确度") for v in c["参数对照"].values()],
              "| 和 12−1", c.get("和 12−1"), "| 最强 1/3 多", near["最强三分之一比平均每年多（毛，点）"], "t", near.get("最强三分之一比平均多_t"),
              "最弱 1/3 少", near.get("最弱三分之一比平均每年少（点）"), "换手", near["每月换掉%"], "|", c["验收"])
    for k, c in res["合成（等权）"].items():
        print("合成", k, c["验收窗口"], c["靠近赢家（验收窗口）"], c["最强三分之一比平均每年多（毛，点）_分段"])
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "factor-cards-sec.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
