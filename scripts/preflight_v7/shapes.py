"""D53 试验登记第 3 组：胜率、赔率、笔数各是什么量级（2026-12-11）。

A. Martin 2025 年的账。
B. 胜率–赔率换算线：止损 1R，目标 kR，先碰到哪个。纯随机时胜率是 1/(k+1)、期望为 0。
C. V1 写好没跑的离场（2×ATR 止损、+1R 后 3×ATR 跟踪、不设时间上限）每一笔的 R。
D. 已有规则每一段持有的胜率和赔率。
E. 一直拿着的几条线，按月、按年的胜率和赔率。
F. V1 §3.2 的恐慌买入（月末收盘 z ≤ −2）。

用法：python scripts/preflight_v7/shapes.py        输出 results/v7-preflight/shapes.json
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

KS = (0.5, 1, 2, 3, 5, 8)
pd.set_option("display.width", 250)


def show(title: str, obj) -> None:
    print(f"\n=== {title}：", json.dumps(obj, ensure_ascii=False))


def martin() -> dict:
    n, win, avg_win, avg_loss = 940, 209 / 940, 14.12, 2.08
    payoff = avg_win / avg_loss
    edge = (win * avg_win - (1 - win) * avg_loss) / avg_loss
    return {"笔数": n, "胜率%": round(100 * win, 1), "赔率": round(payoff, 2), "每笔期望R": round(edge, 2),
            "不赚不亏的胜率%": round(100 / (1 + payoff), 1), "单利%（每笔风险0.5%）": round(n * edge * 0.5),
            "同一份期望换成别的赔率时的胜率%": {str(k): round(100 * (1 + edge) / (1 + k)) for k in (1, 2, 3, 7, 15)}}


def frontier(panel, atr, min_n, start, mult=2) -> pd.DataFrame:
    ok, strong, weak, _ = cm.signals(panel["close"], min_n)
    groups = {"任意进场": ok, "强的三分之一": strong, "弱的三分之一": weak}
    res = {g: cm.barrier(panel, atr, cm.weekly_entries(m, start), mult, KS) for g, m in groups.items()}
    rows = []
    for k in KS:
        row = {"目标k": k, "纯随机胜率%": round(100 / (k + 1), 1)}
        for g in groups:
            row[f"{g}_胜率%"] = round(100 * (res[g][k] > 0).mean(), 1)
            row[f"{g}_期望R"] = round(res[g][k].mean(), 3)
        row["强_笔数"] = len(res["强的三分之一"][k])
        rows.append(row)
    return pd.DataFrame(rows)


def trigger_compare(etf, etf_atr) -> pd.DataFrame:
    """同一批进场，止损按盘中最低价触发，还是按收盘价触发。"""
    _, strong, _, _ = cm.signals(etf["close"], 12)
    entries = cm.weekly_entries(strong, "2020-06-01")
    rows = []
    for mult in (1, 2):
        for name, panel in (("盘中触发", etf), ("收盘触发", cm.close_only(etf["close"]))):
            r = cm.barrier(panel, etf_atr, entries, mult, KS)
            rows.append({"止损": f"{mult}×ATR", "触发": name, **{f"k={k}_期望R": round(r[k].mean(), 3) for k in KS}})
    return pd.DataFrame(rows)


def v1_exit(panel, atr, min_n, start) -> dict:
    ok, strong, weak, _ = cm.signals(panel["close"], min_n)
    years = (panel["close"].index[-1] - pd.Timestamp(start)).days / 365.25
    out = {}
    for name, mask in (("强的三分之一", strong), ("任意进场", ok), ("弱的三分之一", weak)):
        t = cm.v1_trades(panel, atr, mask, start)
        win = t.R > 0
        out[name] = {**cm.r_stats(t.R.values), "每年笔数": round(len(t) / years, 1),
                     "赢/输持有天数中位": [int(t.days[win].median()), int(t.days[~win].median())],
                     "每笔风险%中位": round(100 * t.risk_pct.median(), 1)}
        if name == "强的三分之一":
            by = t.groupby(t.entry.dt.year).R.mean()
            out[name]["逐年期望R"] = {int(y): round(v, 2) for y, v in by.items()}
            out[name]["期望为正的年份"] = f"{int((by > 0).sum())}/{len(by)}"
    return out


def spells(A: pd.DataFrame) -> pd.DataFrame:
    """v6 的 A 股名额实际持仓，和上周的每周轮动（两把尺子、前三分之一），每一段连续持有算一笔。"""
    start = "2016-01-01"
    lr = np.log(A).diff().loc[start:]

    def v6_holdings():
        path = cm.ROOT / "results/v6/oneshot/supplement/positions-monthly.csv"
        pos = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["名额"] == "A股"]
        H = pd.DataFrame(False, index=A.index, columns=A.columns)
        for r, nxt in zip(pos, pos[1:] + [None]):
            d0 = A.index.searchsorted(pd.Timestamp(r["月份"]), "right")
            d1 = A.index.searchsorted(pd.Timestamp(nxt["月份"]), "right") if nxt else len(A) - 1
            names = [r[f"持有{i}"] for i in range(1, 7) if r[f"持有{i}"] in A.columns]
            H.iloc[d0:d1, [A.columns.get_loc(n) for n in names]] = True
        return H

    def weekly_holdings(step=5):
        _, strong, _, _ = cm.signals(A, 15)
        s = strong.shift(1).fillna(False).values      # 晚一天成交
        i0 = A.index.get_loc(A.index[A.index >= "2015-12-01"][0])
        H = np.zeros(A.shape, bool)
        held = np.zeros(A.shape[1], bool)
        for i in range(i0, len(A)):
            if (i - i0) % step == 0 and s[i].any():
                held = s[i]
            if i + 1 < len(A):
                H[i + 1] = held
        return pd.DataFrame(H, index=A.index, columns=A.columns)

    rows = []
    for name, H in (("v6 的 A 股名额实际持仓", v6_holdings()), ("每周轮动（两把尺子、前三分之一）", weekly_holdings())):
        H = H.loc[start:]
        out = []
        for c in H.columns:
            h, i = H[c].values, 0
            while i < len(h):
                if not h[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(h) and h[j + 1]:
                    j += 1
                out.append((j - i + 1, np.expm1(lr[c].iloc[i:j + 1].sum())))
                i = j + 1
        s = pd.DataFrame(out, columns=["days", "r"])
        win = s.r > 0
        rows.append({"规则": name, "段数": len(s), "每年段数": round(len(s) / 10.75, 1), "胜率%": round(100 * win.mean()),
                     "赢的平均%": round(100 * s.r[win].mean(), 1), "输的平均%": round(100 * s.r[~win].mean(), 1),
                     "赔率": round(s.r[win].mean() / -s.r[~win].mean(), 2)})
    return pd.DataFrame(rows)


def held_lines(df: pd.DataFrame, panels: dict) -> pd.DataFrame:
    us = cm.mix([df["标普500全收益"], df["纳指100全收益"]], [.5, .5])
    ins, _, _ = cm.insured_leg(df["沪深300全收益"], panels["bond"], panels["cash"])
    lines = {"全拿美股（标普、纳指各半）": us, "美股六成 + 上保险的沪深300 四成": cm.mix([us, ins], [.6, .4]),
             "沪深300 全收益": df["沪深300全收益"]}
    rows = []
    for name, r in lines.items():
        m = (1 + r).groupby([r.index.year, r.index.month]).prod() - 1
        y = cm.yearly(r)
        rows.append({"线": name, "月胜率%": round(100 * (m > 0).mean()), "月赔率": round(m[m > 0].mean() / -m[m <= 0].mean(), 2),
                     "赚钱的年份": f"{int((y > 0).sum())}/{len(y)}", "亏的年份平均%": round(100 * y[y <= 0].mean()),
                     "最差一年%": round(100 * y.min())})
    return pd.DataFrame(rows)


def panic(A: pd.DataFrame) -> dict:
    me = A.groupby([A.index.year, A.index.month]).tail(1)
    z = (me - me.shift(1).rolling(20).mean()) / me.shift(1).rolling(20).std()
    masks = {"恐慌买入": (z <= -2) & me.notna(), "任意月末": z.notna() & me.notna()}
    loc = {d: i for i, d in enumerate(A.index)}
    C = A.values
    out = {}
    for name, mask in masks.items():
        rows = []
        for d in mask.index[mask.index >= "2006-01-01"]:
            i = loc[d]
            if i + 60 >= len(C):
                continue
            for j in np.flatnonzero(mask.loc[d].values):
                if np.isfinite(C[i + 60, j]):
                    rows.append((d.year, C[i + 60, j] / C[i, j] - 1))
        f = pd.DataFrame(rows, columns=["year", "r"])
        out[name] = {"次数": len(f), "之后60日胜率%": round(100 * (f.r > 0).mean()), "之后60日平均%": round(100 * f.r.mean(), 1)}
        if name == "恐慌买入":
            top = f.year.value_counts().head(3)
            out[name]["次数最多的三年"] = {int(y): int(n) for y, n in top.items()}
    return out


def main() -> None:
    panels = cm.load_panels()
    A = panels["A"].loc[:cm.END]
    etf = cm.load_etf_ohlc()
    etf_atr, idx_atr = cm.atr_from_ohlc(etf), cm.atr_from_close(A)
    idx = cm.close_only(A)
    df = cm.load_lines()
    res = {"说明": "数据到 2026-09-30，不是样本外；止损和仓位的数字来自 V1 预注册，没有调过。", "A_Martin": martin()}
    show("A. Martin 2025", res["A_Martin"])

    for name, panel, atr, min_n, start in (("指数口径2006–2026", idx, idx_atr, 15, "2006-01-01"),
                                           ("ETF实价2021–2026", etf, etf_atr, 12, "2020-06-01")):
        f = frontier(panel, atr, min_n, start)
        res[f"B_换算线_{name}"] = f.to_dict("records")
        print(f"\n=== B. 换算线 {name}（止损 2×ATR）")
        print(f.to_string(index=False))
    f1 = frontier(etf, etf_atr, 12, "2020-06-01", mult=1)
    res["B_换算线_ETF实价_止损1×ATR_强的三分之一期望R"] = dict(zip(map(str, KS), f1["强的三分之一_期望R"]))
    tc = trigger_compare(etf, etf_atr)
    res["B2_止损触发方式_ETF实价"] = tc.to_dict("records")
    print("\n=== B2. 止损触发方式（ETF 实价，强的三分之一）")
    print(tc.to_string(index=False))

    for name, panel, atr, min_n, start in (("指数口径2006–2026", idx, idx_atr, 15, "2006-01-01"),
                                           ("ETF实价2021–2026", etf, etf_atr, 12, "2020-06-01")):
        v = v1_exit(panel, atr, min_n, start)
        res[f"C_V1离场逐笔_{name}"] = v
        show(f"C. V1 的离场，逐笔 {name}", v)

    sp = spells(A)
    res["D_已有规则每段持有"] = sp.to_dict("records")
    print("\n=== D. 已有规则每一段持有（指数口径 2016-01 → 2026-09）")
    print(sp.to_string(index=False))
    hl = held_lines(df, panels)
    res["E_一直拿着的线"] = hl.to_dict("records")
    print("\n=== E. 一直拿着的线（2006-01 → 2026-09）")
    print(hl.to_string(index=False))
    res["F_恐慌买入"] = panic(A)
    show("F. 恐慌买入", res["F_恐慌买入"])

    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "shapes.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
