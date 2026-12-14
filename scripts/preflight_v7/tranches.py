"""D64 的引擎：A 股这块钱分成三份（试探仓、主仓、加码），每一份一把尺子。规则见
operations/planning/2026-12-14-d64-three-tranches-registration.md，这里不放任何没有登记的数字。

每一份都是 sixth.run_satellite 的同一套成交规则（V1 的止损和仓位），只在“什么时候可以进”上不同：
- 主仓：250 天名次加 20 天名次排在最强的三分之一，250 天涨幅高于标普、纳指的平均（和 sixth 完全相同）。
- 试探仓：只看 20 天，20 天涨幅排在最强的三分之一，并且高于标普、纳指 20 天涨幅的平均。
- 加码：确认以后主仓放大。确认有两种读法：看市场（多数候选一年涨幅高于美股）、看盈利（主仓自己一年跑赢底座）。

时间顺序（防未来函数）：
- 每一份里：第 t 天收盘出信号，第 t+1 天开盘成交（引擎原样）。
- 每一份占多大：第 t 天收盘读，第 t+2 天起生效。确认只在月末读；缩仓每 5 个交易日读一次。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402
import sixth as sx  # noqa: E402

BASE = an.BASE
W_PILOT, W_CORE, W_ADD = 0.10, 0.20, 0.20     # 登记第 2 节
W_CONTROL = 0.30                              # 对照：现在的做法，只有主仓
CONFIRM_LINE = 2 / 3
MIN_READ = 5                                  # 看市场：有读数的候选不足 5 个不算确认
EFFECT_LAG = 2                                # 第 t 天读，第 t+2 天起生效
LEGS = ("试探仓", "主仓", "加码")


@dataclass(frozen=True)
class Rule:
    """什么时候可以进：strong 是排名够不够，passes 是比底座强不强，order 是同一天多个候选时谁先。"""
    strong: pd.DataFrame
    passes: pd.DataFrame
    order: pd.DataFrame


@dataclass(frozen=True)
class Tranche:
    nav: pd.Series
    invested: pd.Series                        # 这一份里有多少在候选上（其余在底座）
    trades: pd.DataFrame

    @property
    def ret(self) -> pd.Series:
        return self.nav.pct_change().fillna(0.0)


# ---------- 两把尺子 ----------

def slow_rule(signal: pd.DataFrame, universe: list[str]) -> Rule:
    st = sx.satellite_strength(signal, universe)
    hurdle = st["hurdle_slow"]
    return Rule(st["strong"], st["slow"].gt(hurdle, axis=0) & np.isfinite(hurdle).values[:, None], st["score"])


def fast_rule(signal: pd.DataFrame, universe: list[str]) -> Rule:
    lg = np.log(signal)
    fast = lg - lg.shift(an.FAST)
    u = list(universe)
    ok = fast[u].notna()
    n = ok.sum(axis=1)
    rank = fast[u].where(ok).rank(axis=1, ascending=False)
    third = (n // 3).where(n >= an.MIN_CANDIDATES)
    hurdle = fast[list(an.ANCHOR)].mean(axis=1, skipna=False)
    return Rule(rank.le(third, axis=0) & ok, fast[u].gt(hurdle, axis=0) & np.isfinite(hurdle).values[:, None], fast[u])


# ---------- 一份钱 ----------

def run_book(m: an.Market, start: str, rule: Rule, *, offset: int = 0, cost: float = cm.COST, risk: float = 0.005,
             cap: float = 0.25, max_pos: int = 8, step: int = 5, cooldown: int = 20, init: float = 2.0,
             trail: float = 3.0) -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """sixth.run_satellite 的同一套成交规则，进场条件由 rule 给出。返回（净值、成交、在候选上的仓位）。"""
    dates = m.dates
    i0 = dates.get_loc(dates[dates >= start][0])
    C, O, A = m.close.values, m.open.values, m.atr.values
    col = {c: j for j, c in enumerate(m.close.columns)}
    b = col[BASE]
    base_units = 1.0 / C[i0, b]
    pos, exits, entries, last_entry = {}, {}, [], {}
    equity, held, log = [], [], []

    def exec_price(t, j):
        return O[t, j] if np.isfinite(O[t, j]) else C[t - 1, j]

    for t in range(i0, len(dates)):
        base_open = exec_price(t, b)
        for cand in [c for c, due in exits.items() if due <= t]:
            p = pos.pop(cand)
            price = exec_price(t, p["j"])
            base_units += p["sh"] * price * (1 - cost) * (1 - cost) / base_open
            log.append({"cand": cand, "code": p["code"], "entry": dates[p["t0"]], "exit": dates[t],
                        "R": (price - p["pe"]) / p["R"] - 2 * cost * p["pe"] / p["R"], "ret": price / p["pe"] - 1,
                        "days": t - p["t0"], "w": p["w"]})
            del exits[cand]
        total = base_units * base_open + sum(p["sh"] * exec_price(t, p["j"]) for p in pos.values())
        ready = sorted((e for e in entries if e[0] <= t), key=lambda e: -e[4])
        entries = [e for e in entries if e[0] > t]
        for _, cand, code, R, _ in ready:
            j = col[code]
            pe = O[t, j]
            if len(pos) >= max_pos or cand in pos or not np.isfinite(pe):
                continue
            size = min(risk * total / (R / pe), cap * total, base_units * base_open * (1 - cost) / (1 + cost))
            if size <= 0.005 * total:
                continue
            base_units -= size * (1 + cost) / (base_open * (1 - cost))
            pos[cand] = dict(code=code, j=j, sh=size / pe, pe=pe, R=R, stop=pe - R, top=pe, armed=False, t0=t,
                             w=size / total)
            last_entry[cand] = t
        for cand, p in pos.items():
            c = C[t, p["j"]]
            p["top"] = max(p["top"], c)
            p["armed"] = p["armed"] or c >= p["pe"] + p["R"]
            if p["armed"] and np.isfinite(A[t, p["j"]]):
                p["stop"] = max(p["stop"], p["top"] - trail * A[t, p["j"]])
            if c < p["stop"] and cand not in exits:
                exits[cand] = t + 1
        in_pos = sum(p["sh"] * C[t, p["j"]] for p in pos.values())
        equity.append(base_units * C[t, b] + in_pos)
        held.append(in_pos / equity[-1])
        if (t - i0 - offset) % step == 0:
            day = dates[t]
            if day not in rule.strong.index or day not in m.carrier.index:
                continue
            carriers_ = m.carrier.loc[day]
            strong, passes = rule.strong.loc[day], rule.passes.loc[day]
            for cand in [c for c in rule.strong.columns if an.buyable(carriers_, c) and strong[c] and passes[c]]:
                code = carriers_[cand]
                a = A[t, col[code]]
                if cand in pos or t - last_entry.get(cand, -cm.NEVER) < cooldown or not np.isfinite(a) or a <= 0:
                    continue
                entries.append((t + 1, cand, code, init * a, rule.order.at[day, cand]))
    trades = pd.DataFrame(log, columns=["cand", "code", "entry", "exit", "R", "ret", "days", "w"])
    return pd.Series(equity, dates[i0:]), trades, pd.Series(held, dates[i0:])


def run_tranche(m: an.Market, start: str, rule: Rule, *, offsets=range(5), **kw) -> Tranche:
    """一周五个换仓日各管五分之一的钱，互相不调。"""
    runs = [run_book(m, start, rule, offset=k, **kw) for k in offsets]
    navs = pd.concat([eq / eq.iloc[0] for eq, _, _ in runs], axis=1)
    invested = (pd.concat([h for _, _, h in runs], axis=1).values * navs.values).sum(axis=1) / navs.values.sum(axis=1)
    trades = pd.concat([t.assign(offset=k) for k, (_, t, _) in zip(offsets, runs)], ignore_index=True)
    return Tranche(navs.mean(axis=1), pd.Series(invested, navs.index), trades)


# ---------- 确认和缩仓：只决定每一份占多大 ----------

def breadth(signal: pd.DataFrame, universe: list[str]) -> pd.Series:
    """有 250 天读数的候选里，250 天涨幅高于标普、纳指平均的占多少。读数不足 MIN_READ 个是空值。"""
    st = sx.satellite_strength(signal, universe)
    have = st["slow"].notna() & np.isfinite(st["hurdle_slow"]).values[:, None]
    beat = st["slow"].gt(st["hurdle_slow"], axis=0) & have
    return beat.sum(axis=1) / have.sum(axis=1).where(have.sum(axis=1) >= MIN_READ)


def confirmed_by_market(signal: pd.DataFrame, universe: list[str]) -> pd.Series:
    return breadth(signal, universe) >= CONFIRM_LINE


def confirmed_by_profit(core_nav: pd.Series, base: pd.Series) -> pd.Series:
    """主仓自己的净值，过去 250 个交易日跑赢了底座。"""
    ratio = core_nav / base.reindex(core_nav.index)
    return ratio > ratio.shift(an.SLOW)


def month_ends(dates: pd.DatetimeIndex) -> np.ndarray:
    """月末 = 下一个交易日已经是下个月。数据的最后一天后面没有交易日，不算。"""
    months = dates.year.values * 12 + dates.month.values
    return np.flatnonzero(months[1:] != months[:-1])


def effective(state: pd.Series, read_at: np.ndarray, default) -> pd.Series:
    """只在 read_at 这些日子读 state；第 t 天生效的，是不晚于第 t−EFFECT_LAG 天的最近一次读数。还没有读数时用 default。"""
    values = state.values
    k = np.searchsorted(read_at, np.arange(len(state)) - EFFECT_LAG, side="right") - 1
    out = np.where(k >= 0, values[read_at[np.clip(k, 0, None)]] if len(read_at) else default, default)
    return pd.Series(out, state.index)


def vol_scale(signal: pd.DataFrame, universe: list[str]) -> pd.Series:
    """候选等权平均的 20 日波动，高于自己以往的中位数时按比例缩；不放大；以往的读数不满 250 个不缩。"""
    r = signal[list(universe)].pct_change(fill_method=None).mean(axis=1)
    vol = r.rolling(an.FAST).std()
    ref = vol.expanding(min_periods=an.SLOW).median()
    return (ref / vol).clip(upper=1.0).fillna(1.0)


# ---------- 把几份钱合成一个组合 ----------

def assemble(base: pd.Series, legs: dict, weights: pd.DataFrame, cost: float = cm.COST) -> pd.DataFrame:
    """base 是底座的日收益；legs[名字] = (这一份的日收益, 这一份里在候选上的仓位)；weights 是每天生效的大小。
    每月第一个交易日、或者某一份的大小变了，回到 weights；其余时间随涨跌漂移。
    大小变了才扣成本：变动的比例 × 这一份里在候选上的仓位 × 2 × cost。
    返回每天的：组合收益、底座收益、各份比留在底座多的部分、成本。"""
    names = list(legs)
    R = np.column_stack([base.values] + [legs[k][0].reindex(base.index).fillna(0.0).values for k in names])
    F = np.column_stack([legs[k][1].reindex(base.index).ffill().fillna(0.0).values for k in names])
    W = weights[names].reindex(base.index).values
    months = base.index.month.values
    cur = np.r_[1.0 - W[0].sum(), W[0]]
    out = np.zeros((len(R), len(names) + 2))
    for t in range(len(R)):
        changed = t > 0 and not np.allclose(W[t], W[t - 1], atol=1e-12)
        fee = 0.0
        if t == 0 or changed or months[t] != months[t - 1]:
            if changed:
                fee = float((np.abs(W[t] - cur[1:]) * F[t - 1]).sum() * 2 * cost)
            cur = np.r_[1.0 - W[t].sum(), W[t]]
        gain = float((cur * (1 + R[t])).sum()) * (1 - fee)
        out[t, 0] = gain - 1
        out[t, 1:-1] = cur[1:] * (R[t, 1:] - R[t, 0])
        out[t, -1] = fee
        cur = cur * (1 + R[t]) / (cur * (1 + R[t])).sum()
    frame = pd.DataFrame(out, base.index, columns=["组合"] + names + ["改大小的成本"])
    frame.insert(1, "底座", base.values)
    return frame


@dataclass(frozen=True)
class Parts:
    base: pd.Series
    pilot: Tranche
    core: Tranche
    confirm: dict                              # 两种确认，每天生效的读数
    scale: pd.Series                           # 波动缩仓，每天生效的比例
    start: str


def build(m: an.Market, start: str) -> Parts:
    """跑出两份钱和三张“占多大”的表。组合怎么拼在 structure 里。"""
    universe = sx.a_cols(m)
    pilot = run_tranche(m, start, fast_rule(m.signal, universe))
    core = run_tranche(m, start, slow_rule(m.signal, universe))
    idx = core.nav.index
    base_close = m.close[BASE].reindex(idx)
    ends = month_ends(idx)
    by_market = confirmed_by_market(m.signal, universe).reindex(idx).fillna(False)
    by_profit = confirmed_by_profit(core.nav, base_close)
    weekly = np.arange(0, len(idx), 5)
    confirm = {"看市场": effective(by_market, ends, False), "看盈利": effective(by_profit, ends, False)}
    scale = effective(vol_scale(m.signal, universe).reindex(idx).fillna(1.0), weekly, 1.0)
    return Parts(base_close.pct_change().fillna(0.0), pilot, core, confirm, scale, start)


def structure(p: Parts, *, confirm: str | None, trim: bool = False, cost: float = cm.COST) -> pd.DataFrame:
    """confirm=None 是对照（只有主仓，占 30%）；否则是三份钱，confirm 选“看市场”或“看盈利”。trim 是波动缩仓。"""
    idx = p.base.index
    scale = p.scale if trim else pd.Series(1.0, idx)
    if confirm is None:
        weights = pd.DataFrame({"试探仓": 0.0, "主仓": W_CONTROL * scale, "加码": 0.0}, idx)
    else:
        on = p.confirm[confirm].astype(float)
        weights = pd.DataFrame({"试探仓": W_PILOT * scale, "主仓": W_CORE * scale, "加码": W_ADD * on * scale}, idx)
    legs = {"试探仓": (p.pilot.ret, p.pilot.invested), "主仓": (p.core.ret, p.core.invested), "加码": (p.core.ret, p.core.invested)}
    frame = assemble(p.base, legs, weights, cost).iloc[1:]
    held = weights["试探仓"] * p.pilot.invested + (weights["主仓"] + weights["加码"]) * p.core.invested
    return frame.assign(在候选上的仓位=held.reindex(frame.index))


VARIANTS = {"对照（主仓 30%）": dict(confirm=None), "三份钱·看市场": dict(confirm="看市场"), "三份钱·看盈利": dict(confirm="看盈利")}


def excess_per_year(frame: pd.DataFrame) -> float:
    return cm.ann(frame["组合"]) - cm.ann(frame["底座"])


def contributions(frame: pd.DataFrame) -> dict:
    """各份比留在底座多的部分，折成每年几点（按日相加，近似）。"""
    years = len(frame) / cm.TDAYS
    out = {k: float(frame[k].sum() / years * 100) for k in LEGS}
    out["改大小的成本"] = float(-frame["改大小的成本"].sum() / years * 100)
    return out
