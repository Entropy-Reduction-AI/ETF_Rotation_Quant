"""把 D53 高赔率版已有的 A 股成交，按进场时“多数 A 股候选一年涨幅高于美股”这个状态重新分组（Owner 2026-12-14：
“平常小，确认是大行情以后再放大”在已有的记录里是什么样）。规则原样，没有新的成交；只是重新分组和按比例折算。

“确认”= 进场前一天收盘时，有读数的 A 股候选里，一年涨幅高于美股的占三分之二以上。三等分是事先写的，没有调过。
两段都是看过的数据：2006–2015 指数池（当年大多买不到），2016–2026 可交易池。

另外把几次尖顶前后 A 股这部分逐月的仓位和盈亏摆出来。

用法：python scripts/preflight_v7/sleeve_states.py     输出 results/v7-preflight/sleeve-states.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a_share_role as role  # noqa: E402
import anchor as an  # noqa: E402
import anchor_run as ar  # noqa: E402
import common as cm  # noqa: E402

LABELS = ["不到三分之一", "三分之一到三分之二", "三分之二以上"]
CONFIRMED = LABELS[2]
SIZES = ((0.30, 0.30), (0.10, 0.30), (0.10, 0.50), (0.05, 0.50), (0.0, 0.50))      # （平常，确认以后）卫星占组合
TOPS = {"2006–2015 指数池": (("2007-08", "2008-03"), ("2009-06", "2009-10"), ("2015-04", "2015-09")),
        "2016–2026 可交易池": (("2020-12", "2021-04"), ("2024-08", "2024-11"), ("2025-07", "2025-11"))}
pd.set_option("display.width", 250)


def breadth(m: an.Market, start: str) -> pd.Series:
    st = an.strength(m.signal)
    a = [c for c in m.signal.columns if c not in m.us]
    have = st["slow"][a].notna()
    beat = st["slow"][a].gt(st["hurdle_slow"], axis=0) & have
    return (beat.sum(axis=1) / have.sum(axis=1).where(have.sum(axis=1) >= 5)).loc[start:]


def bucket(x):
    return pd.cut(x, [-0.01, 1 / 3, 2 / 3, 1.01], labels=LABELS)


def a_trades(m: an.Market, start: str) -> tuple[pd.DataFrame, pd.Series]:
    t = role.by_market(role.one_period(m, start))
    t = t[t.market == "A股候选"].copy()
    b = breadth(m, start)
    t["state"] = bucket(b.shift(1).reindex(t.entry).values)            # 进场前一天收盘时的读数
    return t, b


def by_state(t: pd.DataFrame, b: pd.Series) -> pd.DataFrame:
    years = len(b.dropna()) / 244
    g = t.groupby("state", observed=False)
    out = pd.DataFrame({"日子占比%": (bucket(b.dropna()).value_counts(normalize=True) * 100).round(0),
                        "成交笔数（单个换仓日）": (g.size() / t.offset.nunique()).round(0),
                        "赚钱的笔%": (g.ret.apply(lambda x: (x > 0).mean()) * 100).round(0),
                        "每笔比留在美股多%": (g.apply(lambda x: (x.ret - x.base_ret).mean()) * 100).round(2),
                        "给组合的贡献合计（点，卫星三成）": g.points.sum().round(1)}).reindex(LABELS)
    out["折成每年（点）"] = (out["给组合的贡献合计（点，卫星三成）"] / years).round(2)
    return out


def around_tops(m: an.Market, t: pd.DataFrame, b: pd.Series, spans) -> dict:
    """顶部前后逐月：A 股候选平均、美股、卫星里在 A 股上的仓位、A 股这部分比留在美股多几点（占卫星）。近似，没有扣成本。"""
    a = [c for c in m.signal.columns if c not in m.us]
    base = m.close[an.BASE].pct_change()
    pnl, held = pd.Series(0.0, m.dates), pd.Series(0.0, m.dates)
    n = t.offset.nunique()
    for r in t.itertuples():
        seg = m.close[r.code].pct_change().loc[r.entry:r.exit].iloc[1:]
        pnl.loc[seg.index] += r.w * (seg - base.reindex(seg.index)).values / n
        held.loc[seg.index] += r.w / n
    by = lambda x: x.groupby(x.index.to_period("M"))  # noqa: E731
    tab = pd.DataFrame({"A 股候选平均%": (by(1 + m.signal[a].pct_change().mean(axis=1)).prod() - 1) * 100,
                        "全拿美股%": (by(1 + base).prod() - 1) * 100, "月初在 A 股上的仓位%": by(held).first() * 100,
                        "当月平均仓位%": by(held).mean() * 100, "A 股部分比留在美股多（卫星的点）": by(pnl).sum() * 100,
                        "一年涨幅高于美股的候选占比%": by(b).mean() * 100}).round(1)
    return {f"{s} → {e}": {str(k): v for k, v in tab.loc[s:e].to_dict("index").items()} for s, e in spans}


def resized(yearly: pd.DataFrame) -> pd.DataFrame:
    """按进场时的状态把成交的贡献等比例缩放：平常占 s0，确认以后占 s1。近似，不是一次新的检验。"""
    rows = {}
    for s0, s1 in SIZES:
        y = yearly["其余"] * s0 / an.SATELLITE_B + yearly["确认以后"] * s1 / an.SATELLITE_B
        late = y.loc[2016:]
        rows[f"平常 {int(s0 * 100)}%，确认以后 {int(s1 * 100)}%"] = {
            "21 年平均每年（点）": round(float(y.sum() / len(y)), 2), "2016–2026 平均每年（点）": round(float(late.sum() / len(late)), 2),
            "最差的一年（点）": f"{y.min():+.1f}（{int(y.idxmin())}）", "2006 / 2007 / 2015（点）": " / ".join(f"{y.get(k, 0.0):+.1f}" for k in role.BIG_YEARS),
            "落后的年数": int((y < -0.05).sum())}
    return pd.DataFrame(rows).T


def main() -> None:
    panels, lines = cm.load_panels(), cm.load_lines()
    periods = {"2006–2015 指数池": (an.index_market(panels, lines), ar.DESIGN_SIGNAL),
               "2016–2026 可交易池": (an.tradable_market(panels), ar.FIRST_SIGNAL)}
    res, all_trades = {"说明": "D53 的规则原样；只把已有的 A 股成交按进场时的状态重新分组、按比例折算。两段都是看过的数据。"}, []
    for name, (m, start) in periods.items():
        t, b = a_trades(m, start)
        table = by_state(t, b)
        on = (b >= 2 / 3)
        share = (on.groupby(on.index.year).mean() * 100).round(0)
        tops = around_tops(m, t, b, TOPS[name])
        res[name] = {"按进场时的状态": table.to_dict("index"), "确认状态的日子按年占比%": {int(k): int(v) for k, v in share.items() if v > 0},
                     "顶部前后": tops}
        all_trades.append(t)
        print(f"\n=== {name}\n{table.to_string()}\n确认状态的日子按年占比%：{res[name]['确认状态的日子按年占比%']}")
        for span, rows in tops.items():
            print(f"--- 顶部前后 {span}\n{pd.DataFrame(rows).T.to_string()}")
    t = pd.concat(all_trades)
    t["group"] = (t.state == CONFIRMED).map({True: "确认以后", False: "其余"})
    yearly = t.pivot_table(index="year", columns="group", values="points", aggfunc="sum").reindex(range(2006, 2027)).fillna(0.0)
    res["逐年（点，卫星三成）"] = {int(k): {kk: round(float(vv), 1) for kk, vv in v.items()} for k, v in yearly.to_dict("index").items()}
    table = resized(yearly)
    res["按状态改变卫星的大小（等比例折算）"] = table.to_dict("index")
    print(f"\n=== 逐年（点，卫星三成）\n{yearly.round(1).T.to_string()}\n\n=== 按状态改变卫星的大小（等比例折算，近似）\n{table.to_string()}")
    (cm.OUT / "sleeve-states.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
