"""v7 预演的公共部分（D53，2026-12-11）。在仓库根目录运行同目录下的脚本。

数据窗口到 2026-09-30。Owner 2026-12-07 放开了这轮探索对 2016 年以后数据的使用，
所以这里的任何数字都不是样本外结果，只用来估量级和写预测表。

止损、跟踪、仓位的数字全部来自 V1 预注册（docs/prereg/etf-rotation-prereg-v1.md §4、§5），没有调过：
初始止损 2×ATR20，浮盈到 +1R 后跟踪最高收盘 − 3×ATR20，每笔风险 0.5% 净值，单只 ≤25%，最多 8 只。
"""

from __future__ import annotations

import pickle
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "v7-preflight"
CACHE = ROOT / "outputs" / "v7-preflight"
END = "2026-09-30"
COST = 0.0005          # 单边，V1 §6
TDAYS = 243            # A 股日历每年的交易日数，年化用
NEVER = 10 ** 9


# ---------- 数据 ----------

def load_panels() -> dict:
    """v6 冻结加载段的面板：A 股 39 个候选的点位（全收益，主题按发布日截断）、国债、现金。"""
    path = CACHE / "panels.pkl"
    if path.exists():
        return pickle.load(path.open("rb"))
    sys.path.insert(0, str(ROOT))
    from src.v6 import guard
    guard.open_official_isolation(END, authorized=True)
    from src.v6.load import load_panels as frozen
    panels = frozen()
    keep = {k: panels[k] for k in ("A", "A_pub", "US", "bond", "cash", "amt")}
    CACHE.mkdir(parents=True, exist_ok=True)
    pickle.dump(keep, path.open("wb"))
    return keep


def load_etf_ohlc() -> dict:
    """29 只 A 股 ETF 的后复权开高低收（v4_series 的 backward）。QDII、黄金、国债、现金、原油不在内。"""
    universe = pd.read_csv(ROOT / "data" / "universe.csv", dtype=str).fillna("")
    skip = ("黄金", "国债", "现金", "原油")
    codes = [c for c, q, t in zip(universe.execution_fund_code, universe.qdii_or_lof, universe.theme)
             if c and not q and t not in skip]
    con = sqlite3.connect(ROOT / "data" / "market.sqlite")
    try:
        frame = pd.read_sql_query(
            "select code, date, open, high, low, close from v4_series where kind='backward' and date<=? "
            "and code in (%s)" % ",".join("?" * len(codes)), con, params=[END, *codes])
    finally:
        con.close()
    frame["date"] = pd.to_datetime(frame["date"])
    ohlc = {k: frame.pivot(index="date", columns="code", values=k) for k in ("open", "high", "low", "close")}
    # 复权后有十几行最高、最低和开收盘对不上，按开收盘修正
    ohlc["high"] = np.maximum(ohlc["high"], np.maximum(ohlc["open"], ohlc["close"]))
    ohlc["low"] = np.minimum(ohlc["low"], np.minimum(ohlc["open"], ohlc["close"]))
    return ohlc


def load_lines() -> pd.DataFrame:
    """正式一次性检验同一次运行导出的日收益，另加反解出来的纳指100。"""
    df = pd.read_csv(ROOT / "results" / "v6" / "oneshot" / "returns-daily.csv", parse_dates=["date"]).set_index("date")
    df["纳指100全收益"] = invert_ndx(df)
    return df


def invert_ndx(df: pd.DataFrame) -> pd.Series:
    """BM-同仓位 = 40% 沪深300 + 30% 标普 + 30% 纳指，每月第一根收益前回到权重、月内漂移。
    按月内累计净值把纳指解出来。"""
    parts = []
    for _, g in df.groupby([df.index.year, df.index.month]):
        total = (1 + g["BM-同仓位"]).cumprod()
        a = (1 + g["沪深300全收益"]).cumprod()
        s = (1 + g["标普500全收益"]).cumprod()
        n = (total - 0.4 * a - 0.3 * s) / 0.3
        parts.append(n / n.shift(1).fillna(1.0) - 1)
    return pd.concat(parts)


def us_long_history() -> pd.DataFrame:
    """2000 年起的纳指100（价格）和标普500 全收益，美元。2005-07 以前人民币盯住美元。"""
    con = sqlite3.connect(ROOT / "data" / "market.sqlite")
    try:
        out = {}
        for name, code in (("纳指100", "NDX"), ("标普500", "^SP500TR")):
            f = pd.read_sql_query("select date, close from bars where code=? and adj='raw' and close>0 and date<=? "
                                  "order by date", con, params=(code, END))
            out[name] = pd.Series(f.close.astype(float).values, pd.to_datetime(f.date))
    finally:
        con.close()
    return pd.DataFrame(out).dropna()


# ---------- 信号和尺子 ----------

def signals(close: pd.DataFrame, min_n: int):
    """两把尺子：过去 250 天涨幅的名次 + 过去 20 天涨幅的名次，等权相加。
    返回（可参选、最强三分之一、最弱三分之一、分数）。候选不足 min_n 个的日子不出信号。"""
    lg = np.log(close)
    slow, fast = lg - lg.shift(250), lg - lg.shift(20)
    ok = slow.notna() & fast.notna()
    n = ok.sum(axis=1)
    score = slow.where(ok).rank(axis=1) + fast.where(ok).rank(axis=1)
    rk = score.rank(axis=1, ascending=False)
    third = (n // 3).where(n >= min_n)
    enough = (n >= min_n).values[:, None]
    strong = rk.le(third, axis=0) & ok
    weak = rk.gt(n - third, axis=0) & ok & enough
    return ok & enough, strong, weak, score


def atr_from_close(close: pd.DataFrame) -> pd.DataFrame:
    """只有收盘价时的替代：20 日平均绝对涨跌。比真 ATR 小一半左右，止损因此更紧。"""
    return close.pct_change().abs().rolling(20).mean() * close


def atr_from_ohlc(ohlc: dict) -> pd.DataFrame:
    cl, hi, lo = ohlc["close"], ohlc["high"], ohlc["low"]
    tr = np.maximum(hi - lo, np.maximum((hi - cl.shift(1)).abs(), (lo - cl.shift(1)).abs()))
    return tr.rolling(20).mean()


def close_only(close: pd.DataFrame) -> dict:
    return dict(close=close, open=None, high=close, low=close)


def weekly_entries(mask: pd.DataFrame, start: str, step: int = 5) -> list:
    idx = mask.index
    i0 = idx.get_loc(idx[idx >= start][0])
    m = mask.values
    return [(i, j) for i in range(i0, len(idx) - 2, step) for j in np.flatnonzero(m[i])]


# ---------- 胜率–赔率换算线 ----------

def barrier(panel: dict, atr: pd.DataFrame, entries: list, mult: float, ks, horizon: int = 120, cost: float = COST) -> dict:
    """第 i 天收盘买入，止损在 −1R（R = mult×ATR），目标在 +kR，看先碰到哪个；次日起才能卖。
    同一天两头都碰到按止损算；跳空按开盘价成交；到期没碰到按当时收盘价算。返回 {k: 每笔的 R}。"""
    cl, hi, lo = panel["close"].values, panel["high"].values, panel["low"].values
    op = None if panel["open"] is None else panel["open"].values
    a = atr.values
    out = {k: [] for k in ks}
    for i, j in entries:
        p0, s = cl[i, j], mult * a[i, j]
        if not np.isfinite(s) or s <= 0 or i + 2 >= len(cl):
            continue
        sl = slice(i + 1, min(i + 1 + horizon, len(cl)))
        c, h, l = (cl[sl, j] - p0) / s, (hi[sl, j] - p0) / s, (lo[sl, j] - p0) / s
        good = np.isfinite(c)
        if good.sum() < 2:
            continue
        c, h, l = c[good], h[good], l[good]
        o = c if op is None else ((op[sl, j] - p0) / s)[good]
        fee = 2 * cost * p0 / s
        hit = np.flatnonzero(l <= -1)
        first_stop = hit[0] if len(hit) else NEVER
        for k in ks:
            hit = np.flatnonzero(h >= k)
            first_target = hit[0] if len(hit) else NEVER
            if first_stop == first_target == NEVER:
                r = c[-1]
            elif first_stop <= first_target:
                r = c[first_stop] if op is None else min(o[first_stop], -1.0)
            else:
                r = c[first_target] if op is None else max(o[first_target], k)
            out[k].append(r - fee)
    return {k: np.array(v) for k, v in out.items()}


# ---------- V1 的离场：逐笔 ----------

def v1_trades(panel: dict, atr: pd.DataFrame, mask: pd.DataFrame, start: str, *, step: int = 5, cooldown: int = 20,
              init: float = 2.0, trail: float = 3.0, cost: float = COST) -> pd.DataFrame:
    """不限资金，每个信号都做，只看每一笔的 R。收盘出信号、次日成交；收盘跌破止损、次日卖出。"""
    cl = panel["close"].values
    op = cl if panel["open"] is None else panel["open"].values
    a, m, idx = atr.values, mask.values, panel["close"].index
    T, N = cl.shape
    i0 = idx.get_loc(idx[idx >= start][0])
    busy = np.full(N, -1)
    last = np.full(N, -NEVER)
    rows = []
    for i in range(i0, T - 2, step):
        for j in np.flatnonzero(m[i]):
            if i <= busy[j] or i - last[j] < cooldown or not np.isfinite(a[i, j]) or a[i, j] <= 0:
                continue
            ie, pe = i + 1, op[i + 1, j]
            if not np.isfinite(pe):
                continue
            R = init * a[i, j]
            stop, top, armed, out, c = pe - R, pe, False, None, pe
            for t in range(ie, T):
                if not np.isfinite(cl[t, j]):
                    continue
                c = cl[t, j]
                top = max(top, c)
                armed = armed or c >= pe + R
                if armed and np.isfinite(a[t, j]):
                    stop = max(stop, top - trail * a[t, j])
                if c < stop:
                    tx = t + 1
                    while tx < T and not np.isfinite(op[tx, j]):
                        tx += 1
                    out = (tx, op[tx, j]) if tx < T else (T - 1, c)
                    break
            if out is None:
                out = (T - 1, c)
            rows.append(dict(code=panel["close"].columns[j], entry=idx[ie], days=out[0] - ie,
                             R=(out[1] - pe) / R - 2 * cost * pe / R, risk_pct=R / pe))
            busy[j], last[j] = out[0], i
    return pd.DataFrame(rows)


def r_stats(r: np.ndarray) -> dict:
    """V1 §6 的口径：期望、赔率、集中度；胜率只作描述。"""
    r = np.asarray(r, float)
    win = r > 0
    top = np.sort(r)[::-1]
    return {
        "笔数": int(len(r)), "胜率%": round(100 * win.mean(), 1),
        "赢的平均R": round(r[win].mean(), 2), "输的平均R": round(r[~win].mean(), 2),
        "赔率": round(r[win].mean() / -r[~win].mean(), 2), "期望R": round(r.mean(), 3),
        ">+2R %": round(100 * (r > 2).mean(), 1), "<−1R %": round(100 * (r < -1.05).mean(), 1),
        "去掉最好1/2/3笔后期望R": [round(top[k:].mean(), 3) for k in (1, 2, 3)],
        "最好5%的笔占毛利%": round(100 * top[:max(1, len(r) // 20)].sum() / r[win].sum()),
    }


# ---------- 卫星：V1 的仓位规则，带执行偏差 ----------

@dataclass(frozen=True)
class Execution:
    """人工执行和计划的偏差。默认是按计划：每天收盘后判定，次日开盘成交。"""
    entry_delay: int = 0      # 买入指令晚几个交易日成交
    exit_delay: int = 0       # 卖出指令晚几个交易日成交
    miss_prob: float = 0.0    # 每个交易日有这个概率什么都没做，指令顺延
    check_step: int = 1       # 每隔几个交易日看一次止损、上移一次止损位
    cond_stop: bool = False   # 止损交给券商条件单：盘中触价就卖，不用人看
    hold_losers: bool = False  # 亏着的不止损，等回到买入价才卖；赚着的照常跟踪止盈
    seed: int = 20261211


def satellite(panel: dict, atr: pd.DataFrame, mask: pd.DataFrame, score: pd.DataFrame, start: str, *,
              risk: float = 0.005, cap: float = 0.25, max_pos: int = 8, step: int = 5, cooldown: int = 20,
              init: float = 2.0, trail: float = 3.0, cost: float = COST, cash_ret: pd.Series | None = None,
              ex: Execution = Execution(), offset: int = 0):
    """返回（净值、仓位、成交记录）。不加杠杆，买不进的部分放现金。
    offset：每周哪一天出进场信号（0–4）。同一套规则换一天，结果会不一样，要几个 offset 一起看。"""
    close = panel["close"]
    idx = close.index
    C = close.values
    Op = C if panel["open"] is None else panel["open"].values
    Lo = panel["low"].values
    At, M, S = atr.values, mask.values, score.values
    T, N = C.shape
    i0 = idx.get_loc(idx[idx >= start][0])
    cr = np.zeros(T) if cash_ret is None else cash_ret.reindex(idx).fillna(0).values
    rng = np.random.default_rng(ex.seed)
    cash, pos, exits, entries = 1.0, {}, {}, []
    last_entry = np.full(N, -NEVER)
    last_px = np.full(N, np.nan)
    equity, exposure, log = [], [], []

    def sell(j, price, t):
        nonlocal cash
        p = pos.pop(j)
        cash += p["sh"] * price * (1 - cost)
        log.append((idx[p["t0"]], idx[t], (price - p["pe"]) / p["R"] - 2 * cost * p["pe"] / p["R"], t - p["t0"], p["w"]))
        exits.pop(j, None)

    for t in range(i0, T):
        cash *= 1 + cr[t]
        if not (ex.miss_prob > 0 and rng.random() < ex.miss_prob):
            for j in [j for j, due in exits.items() if due <= t]:
                if j in pos and np.isfinite(Op[t, j]):
                    sell(j, Op[t, j], t)
            total = cash + sum(p["sh"] * (Op[t, j] if np.isfinite(Op[t, j]) else last_px[j]) for j, p in pos.items())
            due = sorted((e for e in entries if e[0] <= t), key=lambda e: -e[3])
            entries = [e for e in entries if e[0] > t]
            for _, j, R, _ in due:
                pe = Op[t, j]
                if len(pos) >= max_pos or j in pos or not np.isfinite(pe):
                    continue
                size = min(risk * total / (R / pe), cap * total, cash / (1 + cost))
                if size <= 0.005 * total:
                    continue
                cash -= size * (1 + cost)
                pos[j] = dict(sh=size / pe, pe=pe, R=R, stop=pe - R, top=pe, armed=False, stuck=False, t0=t, w=size / total)
                last_entry[j] = t
        if ex.cond_stop:
            for j in [j for j, p in pos.items() if p["t0"] < t and np.isfinite(Lo[t, j]) and Lo[t, j] <= p["stop"]]:
                sell(j, min(Op[t, j], pos[j]["stop"]) if np.isfinite(Op[t, j]) else pos[j]["stop"], t)
        look = (t - i0 - offset) % ex.check_step == 0
        for j, p in pos.items():
            c = C[t, j]
            if not np.isfinite(c):
                continue
            last_px[j] = c
            p["top"] = max(p["top"], c)
            p["armed"] = p["armed"] or c >= p["pe"] + p["R"]
            if not look:
                continue
            if p["armed"] and np.isfinite(At[t, j]):
                p["stop"] = max(p["stop"], p["top"] - trail * At[t, j])
            if ex.cond_stop or j in exits:
                continue
            if ex.hold_losers and c < p["pe"]:
                p["stuck"] = p["stuck"] or c < p["stop"]
            elif c < p["stop"] or p["stuck"]:
                exits[j] = t + 1 + ex.exit_delay
        if (t - i0 - offset) % step == 0:
            for j in np.flatnonzero(M[t]):
                if j not in pos and t - last_entry[j] >= cooldown and np.isfinite(At[t, j]) and At[t, j] > 0:
                    entries.append((t + 1 + ex.entry_delay, j, init * At[t, j], S[t, j]))
        held = sum(p["sh"] * last_px[j] for j, p in pos.items() if np.isfinite(last_px[j]))
        equity.append(cash + held)
        exposure.append(held / (cash + held))
    trades = pd.DataFrame(log, columns=["entry", "exit", "R", "days", "w"])
    return pd.Series(equity, idx[i0:]), pd.Series(exposure, idx[i0:]), trades


# ---------- 上保险的沪深300：K2A 的 A 股腿单独拿出来 ----------

def insured_leg(a_ret: pd.Series, bond: pd.Series, cash: pd.Series, *, delay_down: int = 0, delay_up: int = 0,
                vol_scaling: bool = True, cost: float = 0.001, year: int = 252, week: int = 5):
    """算法照 src/v6/k2a.py：月末站上 10 个月均线才持有；每 5 个交易日看一次波动，
    20 日波动高于一年波动时按比例缩仓（变化不到 0.10 不动）；其余放 10 年国债（2008 年前放现金）。
    delay_down / delay_up：减仓、加仓指令晚几个交易日执行。返回（日收益、股票仓位、指令记录）。"""
    index = a_ret.index
    a = a_ret.values
    lr = np.log1p(a)
    level = np.exp(np.cumsum(lr))
    b = np.where(bond.reindex(index).notna(), bond.reindex(index).fillna(0), cash.reindex(index).fillna(0))
    months = index.month.values
    month_ends = np.flatnonzero(np.r_[months[1:] != months[:-1], True])
    is_month_end = np.zeros(len(a), bool)
    is_month_end[month_ends] = True
    on = frac = 1.0
    decided = applied = 1.0
    queue, orders = [], []
    held = np.array([1.0, 0.0])
    nav = 1.0
    navs, share = np.empty(len(a)), np.empty(len(a))
    for t in range(len(a)):
        gain = 1 + held[0] * a[t] + held[1] * b[t]
        held = np.array([held[0] * (1 + a[t]), held[1] * (1 + b[t])]) / gain
        nav *= gain
        if is_month_end[t]:
            prior = month_ends[month_ends <= t]
            if len(prior) >= 10:
                on = float(level[t] >= level[prior[-10:]].mean())
        if vol_scaling and (t + 1) % week == 0 and t >= year:
            scaled = min(1.0, lr[t - year + 1:t + 1].std() / max(lr[t - 19:t + 1].std(), 1e-9))
            if abs(scaled - frac) >= 0.10:
                frac = scaled
        target = on * frac
        if abs(target - decided) > 1e-12:
            queue.append((t + (delay_down if target < decided else delay_up), target))
            orders.append((index[t], decided, target))
            decided = target
        ready = [x for x in queue if x[0] <= t]
        queue = [x for x in queue if x[0] > t]
        if ready:
            applied = ready[-1][1]
        if ready or is_month_end[t]:
            want = np.array([applied, 1 - applied])
            nav *= 1 - cost * np.abs(want - held).sum()
            held = want
        navs[t], share[t] = nav, held[0]
    ret = pd.Series(navs, index).pct_change()
    ret.iloc[0] = navs[0] - 1
    return ret, pd.Series(share, index), pd.DataFrame(orders, columns=["date", "from", "to"])


# ---------- 组合和度量 ----------

def mix(legs: list, weights: list) -> pd.Series:
    """每月第一个交易日回到权重，月内随涨跌漂移。"""
    frame = pd.concat(legs, axis=1).fillna(0.0)
    R, w = frame.values, np.array(weights, float)
    months = frame.index.month.values
    cur, out = w.copy(), np.empty(len(R))
    for t in range(len(R)):
        if t == 0 or months[t] != months[t - 1]:
            cur = w.copy()
        gain = (cur * (1 + R[t])).sum()
        out[t] = gain - 1
        cur = cur * (1 + R[t]) / gain
    return pd.Series(out, frame.index)


def satellite_all_offsets(*args, offsets=range(5), **kwargs) -> list:
    """同一套规则，进场信号分别放在每周的 5 个不同日子上各跑一遍。"""
    return [satellite(*args, offset=k, **kwargs) for k in offsets]


def ann(r: pd.Series, start: str | None = None) -> float:
    r = r if start is None else r[start:]
    return ((1 + r).prod() ** (TDAYS / len(r)) - 1) * 100


def floor_wan(r: pd.Series) -> float:
    """100 万最低剩多少万（按日，从任一高点算）。"""
    nav = np.r_[1.0, (1 + r).cumprod().values]
    return float(100 * (nav / np.maximum.accumulate(nav)).min())


def yearly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.year).prod() - 1
