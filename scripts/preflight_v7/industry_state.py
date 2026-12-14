"""D57 诊断：大盘自己的 12−1 小于 0 的月份，“挑最强的行业”还灵不灵。
只用 French 行业数据 1927-07 → 2015-12，不读 2016 年以后的任何一行。
规则见 operations/planning/2026-12-11-d57-market-state-long-history.md。

用法：python scripts/preflight_v7/industry_state.py     输出 results/v7-preflight/industry-state.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import industry as ind  # noqa: E402

WINDOW = ("1927-07", "2015-12")
SEGMENTS = {"1927–1962": ("1927-07", "1962-12"), "1963–1999": ("1963-01", "1999-12"), "2000–2015": ("2000-01", "2015-12")}


def market_state(market: pd.Series) -> pd.Series:
    """每个持有月份对应的状态：上个月末大盘自己的 12−1 是否不小于 0。"""
    return (ind.strength(market) >= 0).where(ind.strength(market).notna()).shift(1)


def stay_in_market(frame: pd.DataFrame, up: pd.Series, cost: float = ind.COST) -> pd.Series:
    """大盘跌过的月份全部留在大盘。状态切换的那个月多收一次全仓来回。"""
    up = up.reindex(frame.index).astype(bool)
    out = frame["策略"].where(up, frame["大盘"])
    flips = up.ne(up.shift(1)).fillna(False)
    flips.iloc[0] = False
    return out - flips * 2 * cost


def ann(r: pd.Series) -> float:
    return float((1 + r).prod() ** (12 / len(r)) - 1) * 100


def study(frame: pd.DataFrame, up: pd.Series) -> dict:
    x = frame.loc[WINDOW[0]:WINDOW[1]]
    u = up.reindex(x.index).astype(bool)
    diff = x["策略"] - x["大盘"]
    a, b = diff[u], diff[~u]
    t_gap = (a.mean() - b.mean()) / (a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) ** .5
    held = stay_in_market(frame, up)
    seg = {}
    for name, (s, e) in {"1927–2015": WINDOW, **SEGMENTS}.items():
        plain, changed, mkt = frame["策略"].loc[s:e], held.loc[s:e], frame["大盘"].loc[s:e]
        worst = ((1 + changed).groupby(changed.index.year).prod() - (1 + mkt).groupby(mkt.index.year).prod()).min() * 100
        worst_plain = ((1 + plain).groupby(plain.index.year).prod() - (1 + mkt).groupby(mkt.index.year).prod()).min() * 100
        seg[name] = {"不改_每年多%": round(ann(plain) - ann(mkt), 2), "改了_每年多%": round(ann(changed) - ann(mkt), 2),
                     "不改_最差的一年（点）": round(float(worst_plain), 1), "改了_最差的一年（点）": round(float(worst), 1)}
    return {"跌过的月份占%": round(100 * float((~u).mean()), 1),
            "涨过的月份_平均每月多%": round(float(a.mean() * 100), 3), "涨过_t值": round(float(a.mean() / a.std(ddof=1) * len(a) ** .5), 2),
            "跌过的月份_平均每月多%": round(float(b.mean() * 100), 3), "跌过_t值": round(float(b.mean() / b.std(ddof=1) * len(b) ** .5), 2),
            "两者之差的t值": round(float(t_gap), 2), "分段": seg}


def main() -> None:
    data = ind.load()
    market, ten = data["market"].loc[:WINDOW[1]], data["ind10"].loc[:WINDOW[1]]
    up = market_state(market)
    res = {"说明": "French 10 个行业，1927-07 → 2015-12。没有读 2016 年以后的数据。"}
    for label, top in (("最强 3 个", 3), ("最强 1 个", 1)):
        res[label] = study(ind.run(ten, market, top=top), up)
    conds = {}
    for label in ("最强 3 个", "最强 1 个"):
        r = res[label]
        first = r["跌过的月份_平均每月多%"] <= 0
        second = sum(r["分段"][s]["改了_每年多%"] >= r["分段"][s]["不改_每年多%"] for s in SEGMENTS) >= 2
        conds[label] = {"条件一：跌过的月份平均超额不大于 0": bool(first), "条件二：三段里至少两段改了不比不改差": bool(second)}
    res["按登记的用法"] = conds | {"第 2 轮加不加这一条": bool(all(v for c in conds.values() for v in c.values()))}
    for k, v in res.items():
        print(f"\n=== {k}")
        print(json.dumps(v, ensure_ascii=False, indent=1) if isinstance(v, dict) else v)
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "industry-state.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
