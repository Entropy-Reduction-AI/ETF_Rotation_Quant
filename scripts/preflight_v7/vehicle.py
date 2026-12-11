"""D54 信息价值预估：同一个美股指数，买最便宜的那只基金，比固定拿 513500、513100 每年多几点。
规则见 operations/planning/2026-12-11-d54-us-vehicle-information-value.md，这里不放没有登记的数字。

时间顺序：第 t 天收盘后，用第 t 天的收盘价和第 t−2 个交易日及以前最近一次公布的单位净值算溢价；
第 t+1 天开盘换。净值晚两天，是因为 QDII 第 T 天的净值要等美股收盘，T+1 晚上才公布。

用法：python scripts/preflight_v7/vehicle.py     输出 results/v7-preflight/vehicle.json
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402

# config/v3/universe.toml 里 spx、ndx100 两个容器登记的全部场内基金
LEGS = {
    "标普500": ["513500", "159612", "513650", "161125", "159655"],
    "纳指100": ["513100", "159941", "513300", "159632", "159660", "159659", "159501", "159513", "159696", "160213",
              "513110", "513390", "513870", "501312"],
}
FIXED = {"标普500": "513500", "纳指100": "513100"}
THRESHOLD = 0.005
GRID = (0.002, 0.005, 0.010)
STEP = 5
NAV_LAG = 2
FIRST_SIGNAL = "2015-12-31"
pd.set_option("display.width", 250)


def load(end: str = cm.END) -> dict:
    codes = sorted({c for v in LEGS.values() for c in v})
    funds = an.load_funds(codes, end)
    marks = ",".join("?" * len(codes))
    con = sqlite3.connect(cm.ROOT / "data" / "market.sqlite")
    try:
        raw = pd.read_sql_query(f"select code, date, close from bars where adj='raw' and close>0 and date<=? and code in ({marks})",
                                con, params=[end, *codes])
        nav = pd.read_sql_query(f"select code, date, unit_nav from fund_nav where unit_nav>0 and date<=? and code in ({marks})",
                                con, params=[end, *codes])
    finally:
        con.close()
    raw["date"], nav["date"] = pd.to_datetime(raw["date"]), pd.to_datetime(nav["date"])
    cal = funds["close"].index
    eligible, _ = an.eligibility(funds["close"], funds["amount"].reindex(cal))
    return {"cal": cal, "open": funds["open"], "close": funds["close"].ffill(), "eligible": eligible,
            "raw": raw.pivot(index="date", columns="code", values="close").reindex(cal),
            "nav": nav.pivot(index="date", columns="code", values="unit_nav")}


def known_nav(nav: pd.DataFrame, cal: pd.DatetimeIndex, lag: int = NAV_LAG) -> tuple[pd.DataFrame, pd.DataFrame]:
    """第 t 天收盘时看得到的净值：净值日期不晚于第 t−lag 个交易日的最近一次。返回（净值、它的日期）。"""
    value, stamp = {}, {}
    for code in nav.columns:
        s = nav[code].dropna()
        dates = pd.Series(s.index, index=s.index)
        value[code] = s.reindex(cal.union(s.index)).ffill().reindex(cal).shift(lag)
        stamp[code] = dates.reindex(cal.union(s.index)).ffill().reindex(cal).shift(lag)
    return pd.DataFrame(value), pd.DataFrame(stamp)


def premiums(data: dict, lag: int = NAV_LAG) -> tuple[pd.DataFrame, pd.DataFrame]:
    value, stamp = known_nav(data["nav"], data["cal"], lag)
    return data["raw"] / value[data["raw"].columns] - 1, stamp[data["raw"].columns]


def run_leg(data: dict, funds: list[str], start_fund: str, start: str, *, threshold: float = THRESHOLD, step: int = STEP,
            extra_lag: int = 0, cost: float = cm.COST, prem=None, stamp=None) -> tuple[pd.Series, pd.DataFrame]:
    """一条腿：一直只拿一只基金。每 step 个交易日看一次，手里这只比最便宜那只贵出 threshold 以上才换。"""
    cal = data["cal"]
    if prem is None:
        prem, stamp = premiums(data)
    i0 = cal.get_loc(cal[cal >= start][0])
    C, O = data["close"][funds].values, data["open"][funds].values
    P, S, E = prem[funds].values, stamp[funds].values, data["eligible"][funds].values
    held = funds.index(start_fund)
    shares = 1.0 / C[i0, held]
    pending, equity, log = {}, [], []
    for t in range(i0, len(cal)):
        if t in pending:
            new = pending.pop(t)
            sell = O[t, held] if np.isfinite(O[t, held]) else C[t - 1, held]
            buy = O[t, new]
            if np.isfinite(buy):
                shares = shares * sell * (1 - cost) * (1 - cost) / buy
                log.append({"date": cal[t], "from": funds[held], "to": funds[new]})
                held = new
        equity.append(shares * C[t, held])
        if (t - i0) % step:
            continue
        mine = P[t, held]
        usable = E[t] & np.isfinite(P[t]) & (S[t] == S[t, held])
        if not np.isfinite(mine) or not usable.any():
            continue
        best = int(np.flatnonzero(usable)[np.argmin(P[t, usable])])
        if best != held and np.isfinite(threshold) and (mine - P[t, best] > threshold or not E[t, held]):
            pending[t + 1 + extra_lag] = best
    return pd.Series(equity, cal[i0:]), pd.DataFrame(log, columns=["date", "from", "to"])


def run(data: dict, start: str = FIRST_SIGNAL, **kw) -> tuple[pd.Series, dict]:
    """两条腿各半、每月回到各半。返回（日收益、每条腿换基金的记录）。"""
    prem, stamp = premiums(data)
    legs, logs = [], {}
    for name, funds in LEGS.items():
        eq, log = run_leg(data, funds, FIXED[name], start, prem=prem, stamp=stamp, **kw)
        legs.append(eq.pct_change().fillna(0.0))
        logs[name] = log
    return cm.mix(legs, [.5, .5]).iloc[1:], logs


def describe_market(data: dict) -> dict:
    """只描述，不是规则：每年同指数基金之间的溢价差；513500、513100 自己的溢价（事后口径，对前一交易日净值）。"""
    prem, stamp = premiums(data)
    out = {}
    for name, funds in LEGS.items():
        ok = data["eligible"][funds].values & np.isfinite(prem[funds].values) & (stamp[funds].values == stamp[[FIXED[name]]].values)
        p = prem[funds].where(ok)
        spread = (p.max(axis=1) - p.min(axis=1)).loc["2016":]
        gap = (p[FIXED[name]] - p.min(axis=1)).loc["2016":]
        count = pd.DataFrame(ok, index=data["cal"]).sum(axis=1).loc["2016":]
        after = data["raw"][FIXED[name]] / data["nav"][FIXED[name]].reindex(data["cal"].union(data["nav"].index)).ffill().reindex(data["cal"]).shift(1) - 1
        by = lambda s: {int(y): round(100 * v, 2) for y, v in s.groupby(s.index.year).mean().items()}  # noqa: E731
        out[name] = {"可比的基金只数（年均）": {int(y): round(v, 1) for y, v in count.groupby(count.index.year).mean().items()},
                     "最贵减最便宜（年均，点）": by(spread), f"{FIXED[name]} 比最便宜那只贵多少（年均，点）": by(gap),
                     f"{FIXED[name]} 自己的溢价（事后口径，年均，点）": by(after.loc["2016":].dropna())}
    return out


def main() -> None:
    data = load()
    fixed, _ = run(data, threshold=np.inf)
    res = {"说明": "D54 登记的规则原样运行。数据到 2026-09-30，是已经看过的时段。溢价用晚两天的净值。",
           "固定拿 513500、513100 年化%": round(cm.ann(fixed), 2)}
    smart, logs = run(data)
    ex = smart - fixed
    yearly = pd.DataFrame({"换着拿": cm.yearly(smart), "固定拿": cm.yearly(fixed)}) * 100
    res["主结果（门槛 0.5 点）"] = {
        "年化%": round(cm.ann(smart), 2), "每年多%": round(cm.ann(smart) - cm.ann(fixed), 2),
        "日超额t值": round(ex.mean() / ex.std(ddof=1) * len(ex) ** .5, 2), "跟踪误差%": round(ex.std(ddof=1) * cm.TDAYS ** .5 * 100, 2),
        "多的年份": f"{int((yearly['换着拿'] > yearly['固定拿']).sum())}/{len(yearly)}",
        "换了几次": {k: len(v) for k, v in logs.items()},
        "逐年多%": {int(y): round(v, 2) for y, v in (yearly["换着拿"] - yearly["固定拿"]).items()},
        "分段每年多%": {seg: round(cm.ann(smart[a:b]) - cm.ann(fixed[a:b]), 2) for seg, (a, b) in
                    {"2016–2020": ("2016", "2020"), "2021–2026": ("2021", "2026")}.items()}}
    res["门槛对照_每年多%"] = {f"{100 * th:.1f} 点": round(cm.ann(run(data, threshold=th)[0]) - cm.ann(fixed), 2) for th in GRID}
    res["检查_每年多%"] = {"晚一天成交": round(cm.ann(run(data, extra_lag=1)[0]) - cm.ann(run(data, threshold=np.inf, extra_lag=1)[0]), 2),
                      "成本4倍": round(cm.ann(run(data, cost=0.002)[0]) - cm.ann(fixed), 2),
                      "净值再晚一天（晚三天）": None}
    late_p, late_s = premiums(data, lag=3)
    legs = [run_leg(data, f, FIXED[n], FIRST_SIGNAL, prem=late_p, stamp=late_s)[0].pct_change().fillna(0.0) for n, f in LEGS.items()]
    res["检查_每年多%"]["净值再晚一天（晚三天）"] = round(cm.ann(cm.mix(legs, [.5, .5]).iloc[1:]) - cm.ann(fixed), 2)
    time_in = {}
    for name, funds in LEGS.items():
        eq, log = run_leg(data, funds, FIXED[name], FIRST_SIGNAL)
        holder = pd.Series(FIXED[name], index=eq.index)
        for _, row in log.iterrows():
            holder.loc[row["date"]:] = row["to"]
        time_in[name] = {k: round(100 * v, 1) for k, v in holder.value_counts(normalize=True).items()}
    res["各基金持有时间%"] = time_in
    res["市场描述"] = describe_market(data)
    for k, v in res.items():
        print(f"\n=== {k}：", json.dumps(v, ensure_ascii=False, default=str))
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "vehicle.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    pd.concat([v.assign(leg=k) for k, v in logs.items()]).to_csv(cm.OUT / "vehicle-switches.csv", index=False, encoding="utf-8")


if __name__ == "__main__":
    main()
