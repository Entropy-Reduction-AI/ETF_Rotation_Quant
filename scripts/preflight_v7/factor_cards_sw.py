"""因子卡第二批：申万行业（A 股），用行业层面的基本面和成交数据。
登记见 operations/planning/2026-12-14-d61-v7-factor-cards-sw-registration.md。评估器沿用 factor_cards.py。

数据是申万宏源研究每个月末公布的行业分析表（data/research/sw-industry/），表里只有当时已经存在的行业，
市盈率、市净率、股息率、换手率都是当时公布的数。月收益 = 表里的月涨跌幅 + 上个月末的股息率 ÷ 12。

用法：python scripts/preflight_v7/factor_cards_sw.py [describe]
     describe 只描述数据（行业个数、盈利读数在哪几个月变动），不算任何准确度
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import factor_cards as fc  # noqa: E402

SRC = cm.ROOT / "data" / "research" / "sw-industry"
SW = fc.Windows(main=("2002-01", "2019-12"),
                segments={"2002–2007": ("2002-01", "2007-12"), "2008–2013": ("2008-01", "2013-12"), "2014–2019": ("2014-01", "2019-12")},
                holdout=("2020-01", "2026-11"), holdout_label="留出段 2020-01 → 2026-11（没有参加验收）", cost=cm.COST)
LEVELS = {"level1": "申万一级行业", "level2": "申万二级行业"}
fc.MIN_NAMES.update({"申万一级行业": 12, "申万二级行业": 20})
FIELDS = {"pe": "市盈率", "pb": "市净率", "dy": "股息率", "turn": "换手率", "share": "成交额占比", "pct": "涨跌幅", "close": "收盘指数"}


# ---------- 数据 ----------

def pool_from_table(table: pd.DataFrame, name: str) -> fc.Pool:
    """table 是把各个月的分析表接起来的长表。"""
    t = table.copy()
    t["month"] = pd.to_datetime(t["发布日期"]) + pd.offsets.MonthEnd(0)
    t["指数代码"] = t["指数代码"].astype(str)
    wide = {k: t.pivot_table(index="month", columns="指数代码", values=v, aggfunc="last") for k, v in FIELDS.items()}
    months = pd.date_range(wide["pct"].index[0], wide["pct"].index[-1], freq="ME")
    wide = {k: v.reindex(months) for k, v in wide.items()}
    carry = wide["dy"].shift(1).fillna(0.0) / 1200                       # 上个月末的股息率摊到这个月
    monthly = (wide["pct"] / 100 + carry).where(wide["pct"].notna())
    extras = {k: wide[k] for k in ("pe", "pb", "dy", "turn", "share")}
    extras["names"] = t.sort_values("month").groupby("指数代码")["指数名称"].last()
    return fc.Pool(name=name, monthly=monthly, market=monthly.mean(axis=1).rename("market"), extras=extras)


def sw_pool(level: str = "level1") -> fc.Pool:
    return pool_from_table(pd.read_csv(SRC / f"{level}.csv", dtype={"指数代码": str}), LEVELS[level])


# Pool.upto 只认识 French 的年度表和月度表；这里的 extras 都是月度表，另有一张名称表
def upto(pool: fc.Pool, month: pd.Timestamp) -> fc.Pool:
    extras = {k: (v if k == "names" else v.loc[:month]) for k, v in pool.extras.items()}
    return fc.Pool(pool.name, pool.monthly.loc[:month], None, pool.market.loc[:month], None, extras)


# ---------- 信号 ----------

def roe(p: fc.Pool) -> pd.DataFrame:
    """过去四个季度的净资产收益率 = 市净率 ÷ 市盈率。价格在分子分母里消掉了，只在财报更新时变。"""
    pe, pb = p.extras["pe"], p.extras["pb"]
    return (pb / pe.where(pe != 0)).reindex(columns=p.monthly.columns)


def sig_earn(p: fc.Pool, months: int = 12) -> pd.DataFrame:
    """盈利动量：净资产收益率比 months 个月以前高了多少。"""
    r = roe(p)
    return r - r.shift(months)


def sig_bp(p: fc.Pool, kind: str = "bp", window: int = 60) -> pd.DataFrame:
    """便宜：bp = 净资产 ÷ 市值的对数；ep = 盈利 ÷ 市值；rel = 市净率比自己过去 window 个月的中位数低多少。"""
    pe, pb = p.extras["pe"], p.extras["pb"].where(p.extras["pb"] > 0)
    if kind == "ep":
        out = 1 / pe.where(pe != 0)
    elif kind == "rel":
        out = -np.log(pb / pb.rolling(window, min_periods=window).median())
    else:
        out = -np.log(pb)
    return out.reindex(columns=p.monthly.columns)


def sig_dy(p: fc.Pool, relative: bool = False, window: int = 60) -> pd.DataFrame:
    dy = p.extras["dy"]
    out = dy - dy.rolling(window, min_periods=window).median() if relative else dy
    return out.reindex(columns=p.monthly.columns)


def sig_abturn(p: fc.Pool, field: str = "turn", recent: int = 1, base: int = 12) -> pd.DataFrame:
    """异常换手，取负：最近 recent 个月的换手 ÷ 过去 base 个月的平均换手。越冷清越好。"""
    x = p.extras[field].where(p.extras[field] > 0)
    now = x.rolling(recent, min_periods=recent).mean()
    return -(now / x.rolling(base, min_periods=base).mean()).reindex(columns=p.monthly.columns)


SPECS = (
    fc.Spec("MOM", "12−1 强弱（在这个池子上重验）", fc.sig_mom, {"lookback": 12, "skip": 1},
            (("6−1", {"lookback": 6, "skip": 1}), ("24−1", {"lookback": 24, "skip": 1})),
            "Jegadeesh、Titman 1993；Moskowitz、Grinblatt 1999", "行业层面的消息被慢慢消化"),
    fc.Spec("MOM12_7", "12−7（重验）", fc.sig_window, {"far": 12, "near": 7},
            (("12−6", {"far": 12, "near": 6}), ("12−8", {"far": 12, "near": 8})), "Novy-Marx 2012", "中期的信息反应得最慢"),
    fc.Spec("SEAS", "同月季节性（重验）", fc.sig_season, {"years": 20},
            (("10 年", {"years": 10}), ("5 年", {"years": 5})), "Heston、Sadka 2008", "资金和业务按日历重复"),
    fc.Spec("RESMOM", "残差强弱（重验，只扣大盘）", fc.sig_resmom, {"window": 36},
            (("回归 18 个月", {"window": 18}), ("回归 72 个月", {"window": 72})), "Blitz、Huij、Martens 2011", "行业自己的消息"),
    fc.Spec("EARN", "盈利动量：净资产收益率的同比变化", sig_earn, {"months": 12},
            (("半年变化", {"months": 6}), ("一个季度变化", {"months": 3})),
            "Chan、Jegadeesh、Lakonishok 1996；Novy-Marx 2015", "盈利在变好，价格反应不足"),
    fc.Spec("BP", "便宜：净资产 ÷ 市值", sig_bp, {"kind": "bp"},
            (("盈利 ÷ 市值", {"kind": "ep"}), ("市净率比自己 5 年中位数低多少", {"kind": "rel"})),
            "Fama、French 1992；Asness、Moskowitz、Pedersen 2013", "便宜的行业补涨"),
    fc.Spec("DY", "股息率", sig_dy, {"relative": False},
            (("比自己 5 年中位数高多少", {"relative": True}),), "Litzenberger、Ramaswamy 1979", "高股息的行业被低估"),
    fc.Spec("ABTURN", "异常换手（取负）", sig_abturn, {"field": "turn", "recent": 1, "base": 12},
            (("成交额占比口径", {"field": "share", "recent": 1, "base": 12}), ("最近 3 个月", {"field": "turn", "recent": 3, "base": 12})),
            "Liu、Stambaugh、Yuan 2019", "换手突然放大是情绪过热，之后收益低"),
)
SPEC = {s.key: s for s in SPECS}
NEW = ("EARN", "BP", "DY", "ABTURN")


# ---------- 描述（不算准确度） ----------

def describe(pool: fc.Pool) -> dict:
    """行业个数；净资产收益率的读数在一年里哪几个月变动。财报在 4 月、8 月、10 月集中披露，
    如果读数在季末（3、6、9、12 月）就变了，说明历史数据用了当时还不知道的财报。"""
    r = roe(pool)
    change = r.diff().abs()
    by_month = change.groupby(change.index.month).mean().mean(axis=1)
    count = pool.monthly.notna().sum(axis=1)
    return {"行业个数": {int(y): int(v) for y, v in count.groupby(count.index.year).max().items()},
            "净资产收益率读数每月变动的平均幅度（各月占全年的比例%）": {int(m): round(100 * float(v / by_month.sum()), 1) for m, v in by_month.items()},
            "起止": [str(pool.monthly.index[0].date()), str(pool.monthly.index[-1].date())]}


# ---------- 运行 ----------

def run_level(level: str) -> dict:
    pool = sw_pool(level)
    base = fc.sig_mom(pool)
    cards = {s.key: fc.card(s, pool, None, base, None, SW) for s in SPECS}
    passed = [k for k, c in cards.items() if c["验收"]["结论"] == "过关"]
    out = {"数据": describe(pool), "因子卡": cards, "过关": passed}
    extra = [k for k in passed if k != fc.BASE]
    combos = [[fc.BASE, k] for k in extra] + ([[fc.BASE, *extra]] if len(extra) > 1 else [])
    out["合成（12−1 加上过关的因子，等权）"] = {" + ".join(keys): fc.composite_card(pool, keys, SW, SPEC) for keys in [[fc.BASE]] + combos}
    return out


def table(res: dict) -> pd.DataFrame:
    rows = []
    for k, c in res["因子卡"].items():
        near = c["靠近赢家"]
        rows.append({"因子": k, "准确度": c["准确度"].get("准确度"), "t": c["准确度"].get("t"),
                     "三段": " / ".join(str(v.get("准确度")) for v in c["分段"].values()),
                     "参数对照": " / ".join(str(v.get("准确度")) for v in c["参数对照"].values()),
                     "和12−1相关": c.get("和 12−1", {}).get("信号名次的相关"), "扣掉后t": c.get("和 12−1", {}).get("扣掉 12−1 以后", {}).get("t"),
                     "最强1/3多": near["最强三分之一比平均每年多（毛，点）"], "其t": near.get("最强三分之一比平均多_t"),
                     "最弱1/3少": near.get("最弱三分之一比平均每年少（点）"), "换手%": near["每月换掉%"],
                     "留出段": c[SW.holdout_label].get("准确度"), "留出段t": c[SW.holdout_label].get("t"),
                     "留出段1/3多": near.get("留出段_最强三分之一比平均每年多（点）"), "结论": c["验收"]["结论"]})
    return pd.DataFrame(rows)


def main(mode: str = "all") -> None:
    pd.set_option("display.width", 280)
    if mode == "describe":
        for level in LEVELS:
            print(level, json.dumps(describe(sw_pool(level)), ensure_ascii=False))
        return
    res = {"说明": "D61 登记的因子卡。申万行业，被预测的月份 2002-01 → 2019-12 验收，2020-01 → 2026-11 留出。成本按单边 0.05%。"}
    for level, name in LEVELS.items():
        res[name] = run_level(level)
        print(f"\n=== {name}")
        print(table(res[name]).to_string(index=False))
        for combo, c in res[name]["合成（12−1 加上过关的因子，等权）"].items():
            near = c["靠近赢家（验收窗口）"]
            print(f"  合成 {combo}: 准确度 {c['验收窗口']['合成'].get('准确度')}（t {c['验收窗口']['合成'].get('t')}，比 12−1 多的 t {c['验收窗口']['合成减 12−1 的 t']}）；"
                  f"最强 1/3 多 {near['最强三分之一比平均每年多（毛，点）']} 点，换手 {near['每月换掉%']}%；"
                  f"分段 {c['最强三分之一比平均每年多（毛，点）_分段']}；留出段准确度 {c['留出段']['合成'].get('准确度')}")
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "factor-cards-sw.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
