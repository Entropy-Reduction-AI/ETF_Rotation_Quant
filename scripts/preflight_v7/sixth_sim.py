"""第 6 次尝试的合成行情仿真（设计评审第 2 步）：规则先在造出来的行情上跑，不碰历史数据。

造法：每个候选的日收益 = 自己的 β × 市场当天的涨跌 + 自己相对市场的漂移 + 自己的噪音。
市场的路径按六种行情写死；候选之间谁领先、领先多久也写死；只有噪音是随机的，每种行情换 30 个随机种子。
美股族 8 个候选（标普、纳指、6 个行业），A 股 18 个主题。成交价用收盘价（下一个交易日）。

事前画像写在登记文件第 6 节，是跑这个脚本之前写的。这里只负责把数字跑出来。

用法：python scripts/preflight_v7/sixth_sim.py     输出 results/v7-preflight/sixth-sim.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402
import sixth as sx  # noqa: E402

YEAR = 243
SEEDS = 30
WARMUP = 300                                   # 攒够 250 天强弱再开始
SECTORS = [f"S{k}" for k in range(1, 7)]
US = ["SPX", "NDX"] + SECTORS
BETA = {"SPX": 1.0, "NDX": 1.2, "S1": 1.5, "S2": 1.2, "S3": 1.0, "S4": 0.9, "S5": 0.7, "S6": 0.6}
THEMES = [f"A{k}" for k in range(18)]
IDIO = 0.008                                   # 行业自己的日波动
A_IDIO = 0.015


def path(segments: list[tuple[int, float, float]], rng) -> np.ndarray:
    """市场的日对数收益。每段给（天数、这一段总共涨跌多少、年波动）。"""
    out = []
    for days, total, vol in segments:
        noise = rng.normal(0.0, vol / YEAR ** .5, days)
        out.append(noise - noise.mean() + np.log1p(total) / days)
    return np.concatenate(out)


def bull(years: float, per_year: float = 0.12) -> tuple[int, float, float]:
    days = int(years * YEAR)
    return days, (1 + per_year) ** years - 1, 0.14


def leaders(n: int, schedule: list[tuple[int, dict]]) -> pd.DataFrame:
    """每个候选相对市场的年化漂移。schedule 给（从第几天起、{候选: 漂移}），没写到的候选是 0。"""
    out = pd.DataFrame(0.0, index=range(n), columns=US)
    for (start, drift), nxt in zip(schedule, schedule[1:] + [(n, {})]):
        for name, value in drift.items():
            out.loc[start:nxt[0] - 1, name] = value
    return out


def us_levels(market: np.ndarray, drift: pd.DataFrame, rng) -> pd.DataFrame:
    n = len(market)
    lr = {c: BETA[c] * market + drift[c].values / YEAR + rng.normal(0, IDIO if c in SECTORS else 0.002, n) for c in US}
    return np.exp(pd.DataFrame(lr).cumsum())


def a_levels(n: int, rng, market: np.ndarray | None = None, hot: dict | None = None) -> pd.DataFrame:
    """A 股主题。market 不给就是没有方向的震荡（年波动 25%）；hot 给出{主题: 相对漂移}。"""
    if market is None:
        market = rng.normal(0.0, 0.25 / YEAR ** .5, n)
    hot = hot or {}
    lr = {c: market + hot.get(c, 0.0) / YEAR + rng.normal(0, A_IDIO, n) for c in THEMES}
    return np.exp(pd.DataFrame(lr).cumsum())


def make_market(us: pd.DataFrame, a: pd.DataFrame) -> an.Market:
    dates = pd.bdate_range("2000-01-03", periods=len(us))
    us, a = us.set_axis(dates), a.set_axis(dates)
    levels = pd.concat([a, us], axis=1)
    _, anchor = an.composite(us[["SPX", "NDX"]], us[["SPX", "NDX"]])
    close = levels.copy()
    close[sx.BASE] = anchor
    carrier = pd.DataFrame({c: [c] * len(dates) for c in levels.columns}, index=dates, dtype=object)
    return an.Market(close=close, open=close.copy(), atr=cm.atr_from_close(close), carrier=carrier,
                     signal=pd.concat([a, us.shift(1)], axis=1), us=tuple(US), tags={})


# ---------- 六种行情 ----------

def scenario(name: str, rng) -> tuple[an.Market, dict]:
    """返回（市场、这种行情要看的日子）。"""
    crash = (30, -0.35, 0.35)
    if name == "慢牛，领先的不换":
        market = path([bull(6)], rng)
        drift = leaders(len(market), [(0, {"S1": 0.08, "NDX": 0.03})])
        marks = {}
    elif name == "急跌":
        market = path([bull(3), crash, bull(2, 0.0)], rng)
        drift = leaders(len(market), [(0, {"S1": 0.08, "NDX": 0.03})])
        marks = {"top": int(3 * YEAR), "bottom": int(3 * YEAR) + 30}
    elif name == "慢熊":
        market = path([bull(2), (int(2.5 * YEAR), 0.85 ** 2.5 - 1, 0.18), bull(1.5)], rng)
        drift = leaders(len(market), [(0, {"S1": 0.08, "NDX": 0.03})])
        marks = {"top": int(2 * YEAR), "bottom": int(4.5 * YEAR)}
    elif name == "V 型反转":
        market = path([bull(3), crash, (60, 0.50, 0.30), bull(2)], rng)
        drift = leaders(len(market), [(0, {"S1": 0.08, "NDX": 0.03})])
        marks = {"top": int(3 * YEAR), "bottom": int(3 * YEAR) + 30}
    elif name == "震荡，半年一换":
        market = path([bull(6, 0.06)], rng)
        half = YEAR // 2
        flips = [(k * half, {s: (0.15 if (k + j) % 2 else -0.15) for j, s in enumerate(SECTORS)})
                 for k in range(len(market) // half + 1)]
        drift = leaders(len(market), flips)
        marks = {}
    elif name == "接力，两年一换":
        market = path([bull(8)], rng)
        order = ["S1", "S4", "S2", "S6"]
        turns = [(k * 2 * YEAR, {order[k]: 0.12, order[k - 1]: -0.04} if k else {order[0]: 0.12}) for k in range(4)]
        drift = leaders(len(market), turns)
        marks = {"turns": [(k * 2 * YEAR, order[k]) for k in range(1, 4)]}
    else:
        raise KeyError(name)
    us = us_levels(market, drift, rng)
    return make_market(us, a_levels(len(us), rng)), marks


US_SCENARIOS = ["慢牛，领先的不换", "急跌", "慢熊", "V 型反转", "震荡，半年一换", "接力，两年一换"]


def a_scenario(name: str, rng) -> tuple[an.Market, dict]:
    """美股一直慢牛，A 股换两种走法，看卫星。"""
    market = path([bull(5)], rng)
    us = us_levels(market, leaders(len(market), [(0, {})]), rng)
    n = len(us)
    if name == "A 股大涨后尖顶":
        run_up, top = 2 * YEAR, 2 * YEAR + 160
        a_market = path([(run_up, 0.0, 0.22), (160, 1.00, 0.30), (40, -0.40, 0.45), (n - top - 40, -0.10, 0.25)], rng)
        a = a_levels(n, rng, a_market, hot={"A0": 0.30, "A1": 0.30, "A2": 0.30})
        marks = {"run_start": run_up, "top": top, "bottom": top + 40}
    elif name == "A 股没有方向":
        a = a_levels(n, rng)
        marks = {}
    else:
        raise KeyError(name)
    return make_market(us, a), marks


A_SCENARIOS = ["A 股大涨后尖顶", "A 股没有方向"]


# ---------- 量什么 ----------

def window_excess(r: pd.Series, base: pd.Series, start: int, days: int) -> float:
    a, b = r.iloc[start:start + days], base.iloc[start:start + days]
    return float(((1 + a).prod() - (1 + b).prod()) * 100)


def measure_core(m: an.Market, marks: dict, top: int) -> dict:
    start = str(m.dates[WARMUP].date())
    nav, runs = sx.run_core(m, start, top=top)
    free, _ = sx.run_core(m, start, top=top, cost=0.0)
    r, base = sx.returns(nav), m.close[sx.BASE].pct_change().loc[nav.index].iloc[1:]
    years = len(r) / YEAR
    log = runs[0][1]                                              # 月末那一份
    changed = sum(set(a) != set(b) for a, b in zip(log.picks, log.picks[1:]))
    weights = [len(p) / top for p in log.picks]
    out = {"每年多%": cm.ann(r) - cm.ann(base), "每年成本%": cm.ann(sx.returns(free)) - cm.ann(r),
           "最低剩比底座（万）": cm.floor_wan(r) - cm.floor_wan(base), "底座最低剩（万）": cm.floor_wan(base),
           "每年换人次数": changed / years, "平均离开底座的仓位%": 100 * float(np.mean(weights))}
    offset = WARMUP + 1
    if "bottom" in marks:
        out["下跌那一段比底座%"] = window_excess(r, base, marks["top"] - offset, marks["bottom"] - marks["top"])
        out["见底后 6 个月比底座%"] = window_excess(r, base, marks["bottom"] - offset, YEAR // 2)
    if "turns" in marks:
        lags = []
        for day, leader in marks["turns"]:
            later = log[log.date >= m.dates[day]]
            hit = later[later.picks.apply(lambda p: leader in p)]
            lags.append((hit.date.iloc[0] - m.dates[day]).days / 30.4 if len(hit) else np.nan)
        out["换到新的领先者晚了几个月"] = float(np.nanmean(lags))
    return out


def measure_satellite(m: an.Market, marks: dict) -> dict:
    start = str(m.dates[WARMUP].date())
    nav, trades = sx.run_a_share_satellite(m, start)
    r, base = sx.returns(nav), m.close[sx.BASE].pct_change().loc[nav.index].iloc[1:]
    years = len(r) / YEAR
    out = {"三成卫星让组合每年多%": sx.SATELLITE_B * (cm.ann(r) - cm.ann(base)), "每年成交笔数（单个换仓日）": len(trades) / 5 / years,
           "赚钱的笔%": 100 * float((trades.ret > 0).mean()) if len(trades) else np.nan}
    offset = WARMUP + 1
    if "top" in marks:
        themes = m.close[THEMES].mean(axis=1)
        out["主题平均从起涨到顶%"] = float((themes.iloc[marks["top"]] / themes.iloc[marks["run_start"]] - 1) * 100)
        out["主题平均从顶到底%"] = float((themes.iloc[marks["bottom"]] / themes.iloc[marks["top"]] - 1) * 100)
        up = slice(marks["run_start"] - offset, marks["top"] - offset)
        down = slice(marks["top"] - offset, marks["bottom"] - offset)
        out["上涨段卫星自己涨了%"] = float(((1 + r.iloc[up]).prod() - 1) * 100)
        out["上涨段底座涨了%"] = float(((1 + base.iloc[up]).prod() - 1) * 100)
        out["下跌段卫星比底座%"] = float(((1 + r.iloc[down]).prod() - (1 + base.iloc[down]).prod()) * 100)
    return out


def median(rows: list[dict]) -> dict:
    frame = pd.DataFrame(rows)
    return {k: round(float(frame[k].median()), 1) for k in frame} | {"每年多%_10到90分位": [round(float(frame.iloc[:, 0].quantile(q)), 1) for q in (.1, .9)]}


def main() -> None:
    res = {"说明": f"合成行情，每种 {SEEDS} 个随机种子，报中位数。不含任何历史数据。"}
    for label, top in (("A：美股族最强 3 个", sx.TOP_A), ("B 的美股部分：最强 1 个", sx.TOP_B)):
        res[label] = {}
        for name in US_SCENARIOS:
            rows = []
            for seed in range(SEEDS):
                m, marks = scenario(name, np.random.default_rng(1000 + seed))
                rows.append(measure_core(m, marks, top))
            res[label][name] = median(rows)
    res["B 的 A 股卫星"] = {}
    for name in A_SCENARIOS:
        rows = []
        for seed in range(SEEDS):
            m, marks = a_scenario(name, np.random.default_rng(2000 + seed))
            rows.append(measure_satellite(m, marks))
        res["B 的 A 股卫星"][name] = median(rows)
    for block, table in res.items():
        if isinstance(table, dict):
            print(f"\n=== {block}")
            print(pd.DataFrame(table).T.to_string())
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "sixth-sim.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    main()
