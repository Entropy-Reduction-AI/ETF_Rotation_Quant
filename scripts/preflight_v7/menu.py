"""D63：长历史上的“菜单”。用库里已有的因子，拿得越集中，多赚多少、多担多少偏离。
登记见 operations/planning/2026-12-14-d63-v7-long-history-menu-registration.md。

每个月末选，下个月持有，等权；换手按单边 0.05% 收成本；对照物是市值加权的全市场。

用法：python scripts/preflight_v7/menu.py     输出 results/v7-preflight/menu.json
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

START = "1931-07"
WINDOWS = {"1931–2015": (START, "2015-12"), "其中 2000–2015": ("2000-01", "2015-12"), "2016–2026": ("2016-01", "2026-10")}
PICKS = (16, 5, 3, 1)
MIN_NAMES = 20


def hold(score: pd.DataFrame, returns: pd.DataFrame, k: int, cost: float = cm.COST) -> pd.Series:
    """每个月末按 score 取最强的 k 个，等权持有下个月。返回按持有月份标日期的净收益。"""
    score = score.reindex(index=returns.index, columns=returns.columns)
    fwd = returns.shift(-1)
    ok = score.notna() & fwd.notna()
    rank = score.where(ok).rank(axis=1, ascending=False, method="first")
    picked = rank.le(k) & ok & (ok.sum(axis=1) >= MIN_NAMES).values[:, None]
    count = picked.sum(axis=1)
    gross = fwd.where(picked).mean(axis=1)
    stay = (picked & picked.shift(1, fill_value=False)).sum(axis=1)
    traded = 2 * (1 - stay / count.where(count > 0))                       # 卖出的加买进的，占这份钱的比例
    net = (gross - cost * traded.fillna(2.0)).where(count == k)
    net.index = net.index + pd.offsets.MonthEnd(1)
    return net.dropna()


def scaled(active: pd.Series, market: pd.Series, weight: pd.Series, cost: float = cm.COST) -> pd.Series:
    """缩仓：weight 是上个月末定的主动比例（不超过 1），其余放在全市场。比例变动也收成本。"""
    w = weight.copy()
    w.index = w.index + pd.offsets.MonthEnd(1)
    frame = pd.concat([active.rename("a"), market.rename("m"), w.rename("w")], axis=1, sort=True).dropna()
    change = frame.w.diff().abs().fillna(0.0)
    return frame.w * frame.a + (1 - frame.w) * frame.m - 2 * cost * change


def measure(r: pd.Series, market: pd.Series, span: tuple) -> dict:
    x = pd.concat([r.rename("r"), market.rename("m")], axis=1, sort=True).dropna().loc[span[0]:span[1]]
    if len(x) < 36:
        return {}
    years = len(x) / 12
    ann = lambda s: float((1 + s).prod() ** (1 / years) - 1) * 100  # noqa: E731
    diff = x.r - x.m
    te = float(diff.std(ddof=1) * 12 ** .5 * 100)
    by_year = ((1 + x.r).groupby(x.index.year).prod() - (1 + x.m).groupby(x.index.year).prod()) * 100
    rel = (1 + x.r).cumprod() / (1 + x.m).cumprod()
    below = (rel < rel.cummax()).astype(int)
    low = lambda s: float(((1 + s).cumprod() / (1 + s).cumprod().cummax()).min() - 1) * 100  # noqa: E731
    return {"每年多（点）": round(ann(x.r) - ann(x.m), 2), "偏离（年化，点）": round(te, 1),
            "每担 1 点偏离多赚": round(float(diff.mean() * 1200 / te), 2), "t": round(float(diff.mean() / diff.std(ddof=1) * len(diff) ** .5), 2),
            "赢的年份%": round(float((by_year > 0).mean() * 100)), "最差的一年（点）": round(float(by_year.min()), 1),
            "最长连续落后（月）": int(below.groupby((below == 0).cumsum()).sum().max()),
            "相对全市场最深落后%": round(float((rel / rel.cummax() - 1).min() * 100), 1),
            "最深回撤%": round(low(x.r), 1), "全市场最深回撤%": round(low(x.m), 1)}


def scores(pool: fc.Pool) -> dict:
    return {"12−1": fc.sig_mom(pool), "季节性": fc.sig_season(pool), "三个合成": fc.composite(pool, ["MOM", "SEAS", "HIGH52"])}


def volscale_weight(pool: fc.Pool) -> pd.Series:
    """D60 的 VOLSCALE：12−1 最强三分之一减各行业平均，近 126 个交易日的日波动；高于自己以往的中位数时按比例缩。"""
    _, daily = fc.momentum_spread(pool, MIN_NAMES)
    realized = daily.rolling(126, min_periods=126).std()
    vol = realized.groupby(realized.index.to_period("M")).last()
    vol.index = vol.index.to_timestamp("M")
    return fc.scale_rule(vol.reindex(pool.monthly.index).dropna())


def build(pool: fc.Pool) -> dict:
    r, market = pool.monthly, pool.market
    s = scores(pool)
    weight = volscale_weight(pool)
    out = {}
    for k in PICKS:
        mom, seas, comp = hold(s["12−1"], r, k), hold(s["季节性"], r, k), hold(s["三个合成"], r, k)
        out[f"12−1，最强 {k} 个"] = mom
        out[f"三个合成，最强 {k} 个"] = comp
        out[f"12−1 和季节性各一半，各取最强 {k} 个"] = ((mom + seas) / 2).dropna()
        out[f"12−1，最强 {k} 个，开缩仓"] = scaled(mom, market, weight)
        out[f"12−1 和季节性各一半，各取最强 {k} 个，开缩仓"] = scaled(((mom + seas) / 2).dropna(), market, weight)
    return {name: series.loc[START:] for name, series in out.items()}


def main() -> None:
    pd.set_option("display.width", 260)
    pool = fc.french_pool()
    runs = build(pool)
    res = {"说明": "D63。French 49 个行业，对照物是市值加权的全市场，成本单边 0.05%。所有做法从 1931-07 起算。"}
    for label, span in WINDOWS.items():
        table = {name: measure(series, pool.market, span) for name, series in runs.items()}
        res[label] = table
        print(f"\n=== {label}")
        print(pd.DataFrame(table).T.to_string())
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "menu.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
