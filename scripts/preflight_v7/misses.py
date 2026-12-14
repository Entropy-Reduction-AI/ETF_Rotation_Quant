"""翻 D53 高赔率版（B）在 2006–2015 年指数池上的成交记录：2009、2014 年 A 股大涨，为什么没接住。
规则是 D53 登记的原样（anchor.py），这里不改规则、不加新的做法，只把进场条件和成交逐月摆出来。
2006–2015 是指数口径（当年大多买不到），成交价是收盘价，止损用的是只有收盘价时的替代算法（比真实的紧）。

另外按已有的成交，把“卫星占多大”换算成“平常年份少多少、大行情那一年多多少”（Owner 2026-12-14 要的保费对照）。

用法：python scripts/preflight_v7/misses.py     输出 results/v7-preflight/misses.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a_share_role as role  # noqa: E402
import anchor as an  # noqa: E402
import anchor_run as ar  # noqa: E402
import common as cm  # noqa: E402

WINDOWS = {"2006–2007（接住了）": ("2006-01", "2007-12"), "2009（没接住）": ("2008-11", "2009-12"),
           "2014（没接住）": ("2014-01", "2014-12"), "2015 上半年（接住了）": ("2015-01", "2015-06")}
BIG_YEARS = role.BIG_YEARS
pd.set_option("display.width", 250)


def conditions(m: an.Market) -> pd.DataFrame:
    """每个看盘日（每 5 个交易日，第 0 个换仓日），A 股候选里过每一道进场条件的个数。"""
    st = an.strength(m.signal)
    a = [c for c in m.signal.columns if c not in m.us]
    days = m.dates[m.dates >= ar.DESIGN_SIGNAL][::5]
    strong = st["strong"].reindex(days)[a]
    beat = st["slow"].reindex(days)[a].gt(st["hurdle_slow"].reindex(days), axis=0)
    have = st["slow"].reindex(days)[a].notna()
    return pd.DataFrame({"有读数的 A 股候选": have.sum(axis=1), "排在全部候选最强的三分之一": strong.sum(axis=1),
                         "一年涨幅高于美股": (beat & have).sum(axis=1), "两条都过": (strong & beat).sum(axis=1)})


def exposure(m: an.Market, trades: pd.DataFrame) -> pd.Series:
    """卫星里有多少在 A 股候选上（进场时的仓位之和，五个换仓日平均）。"""
    a = trades[~trades.cand.isin(set(m.us))]
    out = pd.Series(0.0, m.dates)
    for row in a.itertuples():
        out.loc[row.entry:row.exit] += row.w
    return out / trades.offset.nunique()


def window_report(m: an.Market, sat: pd.Series, base: pd.Series, trades: pd.DataFrame, cond: pd.DataFrame, held: pd.Series, span: tuple) -> dict:
    a, b = span
    grow = lambda r: float((1 + r.loc[a:b]).prod() - 1) * 100  # noqa: E731
    csi = m.close["csi300"].pct_change()
    theme_cols = [c for c in m.signal.columns if c not in m.us]
    themes = m.close[theme_cols].pct_change().mean(axis=1)
    t = trades[(trades.entry >= a) & (trades.entry <= pd.Timestamp(b) + pd.offsets.MonthEnd(0)) & ~trades.cand.isin(set(m.us))]
    c = cond.loc[a:b]
    monthly = pd.DataFrame({
        "沪深300 当月%": ((1 + csi).groupby(csi.index.to_period("M")).prod() - 1) * 100,
        "全拿美股 当月%": ((1 + base).groupby(base.index.to_period("M")).prod() - 1) * 100,
        "卫星 当月%": ((1 + sat).groupby(sat.index.to_period("M")).prod() - 1) * 100,
        "卫星里在 A 股上的仓位%": held.groupby(held.index.to_period("M")).mean() * 100,
        "一年涨幅高于美股的 A 股候选": cond["一年涨幅高于美股"].groupby(cond.index.to_period("M")).mean(),
        "两条都过的 A 股候选": cond["两条都过"].groupby(cond.index.to_period("M")).mean()}).loc[a:b].round(1)
    first = t.entry.min() if len(t) else None
    low = m.close["csi300"].loc[:b].loc[pd.Timestamp(a) - pd.DateOffset(months=3):].idxmin()
    out = {"沪深300 这一段涨了%": round(grow(csi), 1), "A 股候选平均涨了%": round(grow(themes), 1), "全拿美股涨了%": round(grow(base), 1),
           "卫星涨了%": round(grow(sat), 1), "卫星里在 A 股上的仓位%（平均）": round(float(held.loc[a:b].mean() * 100), 1),
           "有读数的 A 股候选（平均）": round(float(c["有读数的 A 股候选"].mean()), 1),
           "排在最强三分之一的（平均）": round(float(c["排在全部候选最强的三分之一"].mean()), 1),
           "一年涨幅高于美股的（平均）": round(float(c["一年涨幅高于美股"].mean()), 1), "两条都过的（平均）": round(float(c["两条都过"].mean()), 1),
           "A 股成交笔数（单个换仓日）": round(len(t) / trades.offset.nunique(), 1),
           "其中 10 个交易日内就被止损的%": round(100 * float(((t.days <= 10) & (t.ret < 0)).mean()), 1) if len(t) else None,
           "赚钱的笔%": round(100 * float((t.ret > 0).mean()), 1) if len(t) else None,
           "每笔平均仓位（占卫星）%": round(100 * float(t.w.mean()), 1) if len(t) else None,
           "沪深300 的低点": str(low.date()), "第一笔 A 股进场": str(first.date()) if first is not None else None,
           "第一笔进场时沪深300 已经从低点涨了%": round(float(m.close["csi300"].loc[first] / m.close["csi300"].loc[low] - 1) * 100, 1) if first is not None else None,
           "逐月": {str(k): v for k, v in monthly.to_dict("index").items()}}
    return out


def decompose(m: an.Market, trades: pd.DataFrame) -> pd.DataFrame:
    """逐月：A 股候选平均涨了多少；卫星里有多少在 A 股上；A 股这部分给卫星贡献了几点；持有的那些当月涨了多少。
    按进场时的仓位和候选的日收益近似，没有扣成本。"""
    a_cols = [c for c in m.signal.columns if c not in m.us]
    ret = m.close[a_cols].pct_change()
    pnl, held = pd.Series(0.0, m.dates), pd.Series(0.0, m.dates)
    n = trades.offset.nunique()
    for r in trades[~trades.cand.isin(set(m.us))].itertuples():
        seg = ret[r.cand].loc[r.entry:r.exit].iloc[1:]                 # 进场当天收盘成交，之后才有收益
        pnl.loc[seg.index] += r.w * seg.values / n
        held.loc[seg.index] += r.w / n
    by = lambda x: x.groupby(x.index.to_period("M"))  # noqa: E731
    out = pd.DataFrame({"A 股候选平均%": (by(1 + ret.mean(axis=1)).prod() - 1) * 100, "在 A 股上的仓位%": by(held).mean() * 100,
                        "A 股部分给卫星的贡献（点）": by(pnl).sum() * 100})
    out["持有的那些当月涨了%"] = out["A 股部分给卫星的贡献（点）"] / out["在 A 股上的仓位%"].where(out["在 A 股上的仓位%"] > 1) * 100
    return out


def trade_shape(m: an.Market, trades: pd.DataFrame, span: tuple) -> dict:
    a_cols = [c for c in m.signal.columns if c not in m.us]
    a, b = span
    t = trades[(trades.entry >= a) & (trades.entry <= pd.Timestamp(b) + pd.offsets.MonthEnd(0)) & ~trades.cand.isin(set(m.us))]
    stop = float((2 * m.atr[a_cols] / m.close[a_cols]).loc[a:b].mean().mean() * 100)
    move = float(m.close[a_cols].pct_change().loc[a:b].abs().mean().mean() * 100)
    return {"持有天数（中位）": float(t.days.median()), "赚的平均%": round(float(t.ret[t.ret > 0].mean() * 100), 1),
            "亏的平均%": round(float(t.ret[t.ret <= 0].mean() * 100), 1), "止损离买入价多远%（平均）": round(stop, 1),
            "候选平常一天涨跌多少%": round(move, 2), "止损相当于几天的正常波动": round(stop / move, 1)}


def premium_table() -> dict:
    """保费对照：按已有的成交（2006–2015 指数池、2016–2026 可交易池，D53 的规则），卫星占三成时，
    A 股成交每年让组合多或少几点；其余占比按比例折算（近似）。"""
    panels, lines = cm.load_panels(), cm.load_lines()
    early = role.one_period(an.index_market(panels, lines), ar.DESIGN_SIGNAL)
    late = role.one_period(an.tradable_market(panels), ar.FIRST_SIGNAL)
    split = pd.concat([role.by_market(early), role.by_market(late)])
    yearly = split[split.market == "A股候选"].groupby("year").points.sum()
    quiet = yearly[~yearly.index.isin(BIG_YEARS)]
    big = yearly[yearly.index.isin(BIG_YEARS)]
    rows = {}
    for share in (0.10, 0.20, 0.30, 0.50):
        k = share / an.SATELLITE_B
        rows[f"卫星占 {int(share * 100)}%"] = {
            "平常的 18 年，平均每年少（点）": round(float(-quiet.mean() * k), 2), "平常年份里最差的一年少（点）": round(float(-quiet.min() * k), 1),
            "大行情的 3 年，每年多（点）": [round(float(v * k), 1) for v in big.values],
            "21 年合起来平均每年多（点）": round(float(yearly.sum() / len(yearly) * k), 2),
            "只算 2016–2026，平均每年（点）": round(float(yearly.loc[2016:].mean() * k), 2)}
    return {"卫星占三成时逐年（点）": {int(y): round(float(v), 1) for y, v in yearly.items()}, "换算": rows}


def main() -> None:
    panels, lines = cm.load_panels(), cm.load_lines()
    m = an.index_market(panels, lines)
    runs = [an.run_satellite(m, ar.DESIGN_SIGNAL, offset=k) for k in range(5)]
    trades = pd.concat([t.assign(offset=k) for k, (_, t) in enumerate(runs)], ignore_index=True)
    trades["entry"], trades["exit"] = pd.to_datetime(trades.entry), pd.to_datetime(trades.exit)
    sat = pd.concat([eq.pct_change() for eq, _ in runs], axis=1).mean(axis=1).fillna(0.0)
    base = m.close[an.BASE].pct_change().reindex(sat.index).fillna(0.0)
    cond, held = conditions(m), exposure(m, trades)
    res = {"说明": "D53 的高赔率版原样，2006–2015 指数池。只把进场条件和成交摆出来，没有新规则。",
           "各段": {name: window_report(m, sat, base, trades, cond, held, span) for name, span in WINDOWS.items()},
           "保费对照": premium_table()}
    monthly = decompose(m, trades)
    for name, span in WINDOWS.items():
        x = monthly.loc[span[0]:span[1]]
        res["各段"][name]["成交的样子"] = trade_shape(m, trades, span)
        res["各段"][name]["A 股部分逐月"] = {str(k): {kk: (None if pd.isna(vv) else round(float(vv), 1)) for kk, vv in v.items()} for k, v in x.to_dict("index").items()}
        res["各段"][name]["A 股部分合计"] = {"A 股候选平均累计涨了%": round(float(((1 + x["A 股候选平均%"] / 100).prod() - 1) * 100), 1),
                                    "给卫星的贡献合计（点）": round(float(x["A 股部分给卫星的贡献（点）"].sum()), 1),
                                    "在 A 股上的仓位%（平均）": round(float(x["在 A 股上的仓位%"].mean()), 1)}
    skip = ("逐月", "成交的样子", "A 股部分逐月", "A 股部分合计")
    keys = [k for k in next(iter(res["各段"].values())) if k not in skip]
    print(pd.DataFrame({name: {k: v[k] for k in keys} for name, v in res["各段"].items()}).to_string())
    print(pd.DataFrame({name: {**v["成交的样子"], **v["A 股部分合计"]} for name, v in res["各段"].items()}).to_string())
    for name in ("2009（没接住）", "2014（没接住）"):
        print(f"\n=== {name} 逐月")
        print(pd.DataFrame(res["各段"][name]["逐月"]).T.join(pd.DataFrame(res["各段"][name]["A 股部分逐月"]).T).to_string())
    print("\n=== 保费对照")
    print(json.dumps(res["保费对照"]["卫星占三成时逐年（点）"], ensure_ascii=False))
    print(pd.DataFrame(res["保费对照"]["换算"]).T.to_string())
    (cm.OUT / "misses.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
