"""D53 的引擎：全拿美股做底座，主动仓位只买比底座强的候选。规则见
operations/planning/2026-12-11-d53-v7-design-registration.md，这里不放任何没有登记的数字。

时间顺序（防未来函数）：
- 第 t 天收盘后出信号，只用第 t 天及以前的 A 股指数、第 t−1 天及以前的美股指数；
- 第 t+1 天开盘成交；
- 基金在自己第一根 K 线之前不存在，流动性只看当天及以前的成交额。
"""

from __future__ import annotations

import sqlite3
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

ANCHOR = ("SPX", "NDX")
ANCHOR_FUNDS = ("513500", "513100")
BOND_FUNDS = ("511010", "511260")      # 511260 上市（2017-08-24）以后用它
BASE = "BASE"
MIN_AMOUNT = 2_000_000.0               # D36-5
AMOUNT_WINDOW = 5                      # D36-5
TOP_N = 3                              # v6 预注册
ACTIVE_A = 0.40                        # Owner 2026-12-11
SATELLITE_B = 0.30                     # Owner 2026-12-11
SLOW, SKIP, FAST = 250, 20, 20
MIN_CANDIDATES = 15

# v6 预注册附表 A 的实盘载体，原样照抄。没有场内基金的候选不列。
CARRIERS = {
    "SPX": ["513500", "161125", "159612"], "NDX": ["513100", "159941", "513300"], "DJIA": ["513400"],
    "SOX": ["501225"], "NBI": ["513290"], "XLY": ["159529"], "DWRTF": ["160140"], "XLK": ["161128"],
    "XLV": ["161126"], "XLE": ["163208"],
    "csi300": ["510300"], "csi500": ["510500"], "csi1000": ["512100"], "chinext": ["159915"],
    "csi-dividend": ["515180"], "theme-上证红利": ["510880"], "theme-中证红利低波动": ["512890", "515100"],
    "allshare-discretionary": ["159936"], "allshare-financials-re": ["159940"], "allshare-materials": ["159944"],
    "theme-沪深300医药卫生": ["512010", "159938", "512170"], "theme-中证主要消费": ["159928", "510630"],
    "theme-中证农业": ["159825", "159827"], "theme-中证酒": ["512690"], "theme-中证创新药产业": ["159992", "515120"],
    "theme-中证半导体材料设备主题": ["159516", "159327", "159558"],
    "theme-中证全指半导体产品与设备": ["512480", "159813"], "theme-中证全指软件": ["515230", "159852"],
    "theme-中证全指通信设备": ["515880", "159695"], "theme-中证人工智能主题": ["159819", "515070", "159381"],
    "theme-中证消费电子主题": ["159732", "561600"], "theme-中证有色金属": ["512400", "159881"],
    "theme-中证煤炭": ["515220"], "theme-中证钢铁": ["515210"], "theme-中证银行": ["512800", "515020", "159887"],
    "theme-中证全指证券公司": ["512880", "512000", "159841"], "theme-中证全指房地产": ["512200", "159707"],
    "theme-中证军工": ["512660", "512810"], "theme-中证机器人": ["562500", "159770"],
    "theme-中证新能源汽车": ["515030", "159806", "515700"], "theme-中证光伏产业": ["515790", "159857"],
    "theme-中证全球中国教育主题人民币指数": ["513360"],
}


@dataclass
class Market:
    """一个可以跑的市场：每个标的的开盘和收盘，每个候选当天买哪个标的，以及只用来算强弱的指数。"""
    close: pd.DataFrame                 # 标的（基金或指数）+ BASE
    open: pd.DataFrame
    atr: pd.DataFrame                   # 标的的 ATR（价格单位）
    carrier: pd.DataFrame               # 日期 × 候选 → 标的代码；买不到是 None
    signal: pd.DataFrame                # 日期 × 候选的指数点位；美股已经晚一天
    us: tuple = ()
    tags: dict = field(default_factory=dict)

    @property
    def dates(self) -> pd.DatetimeIndex:
        return self.close.index


# ---------- 数据 ----------

def sector_tags() -> dict:
    raw = tomllib.loads((cm.ROOT / "config/v6-preflight/sector-tags.toml").read_text(encoding="utf-8"))
    return {name: (market, label) for market in ("us", "a") for name, label in raw[market].items()}


def signal_panel(panels: dict, end: str = cm.END) -> tuple[pd.DataFrame, tuple]:
    """指数池。美股指数整体晚一个交易日：A 股第 t 天收盘时，能看到的美股收盘是第 t−1 天的。"""
    a = panels["A"].loc[:end]
    us = panels["US"].loc[:end].shift(1)
    return pd.concat([a, us], axis=1), tuple(us.columns)


def load_funds(codes: list[str], end: str = cm.END) -> dict:
    """基金的后复权开高低收和不复权成交额，对齐到 A 股日历之前的原始形状。"""
    con = sqlite3.connect(cm.ROOT / "data" / "market.sqlite")
    marks = ",".join("?" * len(codes))
    try:
        px = pd.read_sql_query(
            f"select code, date, open, high, low, close from v4_series where kind='backward' and date<=? and code in ({marks})",
            con, params=[end, *codes])
        amt = pd.read_sql_query(
            f"select code, date, amount from bars where adj='raw' and date<=? and code in ({marks})",
            con, params=[end, *codes])
    finally:
        con.close()
    px["date"], amt["date"] = pd.to_datetime(px["date"]), pd.to_datetime(amt["date"])
    out = {k: px.pivot(index="date", columns="code", values=k) for k in ("open", "high", "low", "close")}
    out["high"] = np.maximum(out["high"], np.maximum(out["open"], out["close"]))
    out["low"] = np.minimum(out["low"], np.minimum(out["open"], out["close"]))
    out["amount"] = amt.pivot(index="date", columns="code", values="amount")
    return out


def eligibility(close: pd.DataFrame, amount: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """D36-5：已经上市，近 5 个自身交易日成交额中位数 ≥ 200 万元（不满 5 天用已有天数）。
    返回（当天是否合格、当天的成交额中位数）。只用当天及以前的数。"""
    med = {}
    for code in close.columns:
        own = amount[code].reindex(close[code].dropna().index).fillna(0.0)
        med[code] = own.rolling(AMOUNT_WINDOW, min_periods=1).median()
    median = pd.DataFrame(med).reindex(close.index).ffill()
    listed = close.notna().cummax()
    return listed & (median >= MIN_AMOUNT), median


def choose_carriers(eligible: pd.DataFrame, median: pd.DataFrame, mapping: dict, candidates) -> pd.DataFrame:
    """每个候选当天买哪只基金。第一次选成交额中位数最高的；已选的只要还合格就不换。"""
    out = pd.DataFrame(None, index=eligible.index, columns=list(candidates), dtype=object)
    for cand in candidates:
        funds = [f for f in mapping.get(cand, []) if f in eligible.columns]
        if not funds:
            continue
        ok, med = eligible[funds].values, median[funds].values
        chosen, col = None, []
        for t in range(len(eligible)):
            if chosen is None or not ok[t, chosen]:
                live = np.flatnonzero(ok[t])
                chosen = int(live[np.argmax(med[t, live])]) if len(live) else None
            col.append(funds[chosen] if chosen is not None else None)
        out[cand] = col
    return out


def true_range_atr(funds: dict, window: int = 20, min_days: int = 5) -> pd.DataFrame:
    """基金自己的 ATR；上市不满 20 天用已有天数，不满 5 天没有读数。"""
    out = {}
    for code in funds["close"].columns:
        c = funds["close"][code].dropna()
        h, l = funds["high"][code].reindex(c.index), funds["low"][code].reindex(c.index)
        tr = np.maximum(h - l, np.maximum((h - c.shift(1)).abs(), (l - c.shift(1)).abs()))
        tr.iloc[0] = h.iloc[0] - l.iloc[0]
        out[code] = tr.rolling(window, min_periods=min_days).mean()
    return pd.DataFrame(out)


def composite(close: pd.DataFrame, open_: pd.DataFrame, weights=(0.5, 0.5)) -> tuple[pd.Series, pd.Series]:
    """两只基金各半、每月第一个交易日回到权重。返回这个组合的（开盘水平、收盘水平）。"""
    c, o = close.ffill().values, open_.values
    o = np.where(np.isfinite(o), o, np.vstack([c[:1], c[:-1]]))
    months = close.index.month.values
    w = np.array(weights, float)
    cur = w.copy()
    lvl_c, lvl_o = np.empty(len(c)), np.empty(len(c))
    level = 1.0
    lvl_c[0] = lvl_o[0] = level
    for t in range(1, len(c)):
        if months[t] != months[t - 1]:
            cur = w.copy()
        at_open = cur * o[t] / c[t - 1]
        lvl_o[t] = level * at_open.sum()
        at_close = cur * c[t] / c[t - 1]
        level *= at_close.sum()
        lvl_c[t] = level
        cur = at_close / at_close.sum()
    return pd.Series(lvl_o, close.index), pd.Series(lvl_c, close.index)


def insured(base_open: pd.Series, base_close: pd.Series, bond_open: pd.Series, bond_close: pd.Series,
            signal_level: pd.Series, cost: float = cm.COST, year: int = 252, week: int = 5) -> tuple[pd.Series, pd.Series]:
    """给底座上保险（D39 的算法）：月末信号指数跌破 10 个月均线就换成国债基金；每 5 个交易日按
    20 日波动对一年波动的比例缩仓，变化不到 0.10 不动。第 t 天收盘定，第 t+1 天开盘换。
    signal_level 是底座对应的指数（已经晚一天），只用来出信号；收益来自基金。"""
    idx = base_close.index
    sig = signal_level.reindex(idx).ffill()
    lr = np.log(sig).diff().fillna(0.0).values
    level = sig.values
    months = idx.month.values
    month_ends = np.flatnonzero(months[1:] != months[:-1])
    is_me = np.zeros(len(idx), bool)
    is_me[month_ends] = True
    bo, bc, so, sc = base_open.values, base_close.values, bond_open.values, bond_close.values
    on, frac, x = 1.0, 1.0, 1.0
    pending = None
    lvl_o, lvl_c = np.empty(len(idx)), np.empty(len(idx))
    value = 1.0
    lvl_o[0] = lvl_c[0] = value
    for t in range(1, len(idx)):
        night = x * (bo[t] / bc[t - 1]) + (1 - x) * (so[t] / sc[t - 1])
        value *= night
        lvl_o[t] = value
        if pending is not None:
            value *= 1 - cost * abs(pending - x) * 2
            x, pending = pending, None
        value *= x * (bc[t] / bo[t]) + (1 - x) * (sc[t] / so[t])
        lvl_c[t] = value
        if is_me[t]:
            prior = month_ends[month_ends <= t]
            if len(prior) >= 10 and np.isfinite(level[prior[-10:]]).all():
                on = float(level[t] >= level[prior[-10:]].mean())
        if (t + 1) % week == 0 and t >= year:
            scaled = min(1.0, lr[t - year + 1:t + 1].std() / max(lr[t - 19:t + 1].std(), 1e-9))
            if abs(scaled - frac) >= 0.10:
                frac = scaled
        if abs(on * frac - x) > 1e-12:
            pending = on * frac
    return pd.Series(lvl_o, idx), pd.Series(lvl_c, idx)


def tradable_market(panels: dict, start: str = "2014-02-01", insurance: bool = False, end: str = cm.END) -> Market:
    """2016 年起用的市场：标的是基金，收益只来自基金自己的价格。
    start 只是预热的起点（513500 在 2014-01-15 上市），保险的 10 个月均线和一年波动要在 2016 年以前攒够。"""
    signal, us = signal_panel(panels, end)
    codes = sorted({f for v in CARRIERS.values() for f in v} | set(BOND_FUNDS))
    funds = load_funds(codes, end)
    cal = signal.index[signal.index >= start]
    close_raw = funds["close"]
    eligible, median = eligibility(close_raw, funds["amount"].reindex(close_raw.index))
    # “第一次选”从每只基金自己上市那天算起，不从 start 算起，所以在全部历史上选完再截取
    carrier = choose_carriers(eligible, median, CARRIERS, signal.columns).reindex(cal)
    close = close_raw.reindex(cal).ffill()
    open_ = funds["open"].reindex(cal)
    atr = true_range_atr(funds).reindex(cal).ffill()
    base_o, base_c = composite(close[list(ANCHOR_FUNDS)], open_[list(ANCHOR_FUNDS)])
    if insurance:
        bond_c = close[BOND_FUNDS[1]].where(close[BOND_FUNDS[1]].notna(), np.nan)
        use_new = bond_c.notna().shift(1).fillna(False)          # 上市第二天起才换过去
        ret_c = np.where(use_new, close[BOND_FUNDS[1]].pct_change(), close[BOND_FUNDS[0]].pct_change())
        bond_close = pd.Series(np.cumprod(1 + np.nan_to_num(ret_c)), cal)
        o0 = open_[BOND_FUNDS[0]].fillna(close[BOND_FUNDS[0]].shift(1)) / close[BOND_FUNDS[0]].shift(1)
        o1 = open_[BOND_FUNDS[1]].fillna(close[BOND_FUNDS[1]].shift(1)) / close[BOND_FUNDS[1]].shift(1)
        night = pd.Series(np.where(use_new, o1, o0), cal).fillna(1.0)
        bond_open = bond_close.shift(1).fillna(1.0) * night
        anchor_index = np.exp(np.log(signal[list(ANCHOR)]).diff().mean(axis=1).fillna(0).cumsum())
        base_o, base_c = insured(base_o, base_c, bond_open, bond_close, anchor_index.reindex(cal))
    close, open_, atr = close.copy(), open_.copy(), atr.copy()
    close[BASE], open_[BASE], atr[BASE] = base_c, base_o, np.nan
    return Market(close=close, open=open_, atr=atr, carrier=carrier, signal=signal, us=us, tags=sector_tags())


def index_market(panels: dict, lines: pd.DataFrame, start: str = "2005-01-01", end: str = "2015-12-31",
                 insurance: bool = False) -> Market:
    """2016 年以前的一致性检查：标的就是指数本身，下一个交易日收盘成交（开盘 = 收盘）。"""
    signal, us = signal_panel(panels)
    signal = signal.loc[start:end]
    levels = pd.concat([panels["A"], panels["US"]], axis=1).loc[start:end]
    us_half = cm.mix([lines["标普500全收益"], lines["纳指100全收益"]], [.5, .5]).reindex(levels.index).fillna(0.0)
    close = levels.copy()
    base = (1 + us_half).cumprod()
    if insurance:
        bond = panels["bond"].reindex(levels.index)
        safe = pd.Series(np.where(bond.notna(), bond.fillna(0.0), panels["cash"].reindex(levels.index).fillna(0.0)), levels.index)
        bond_level = (1 + safe).cumprod()
        anchor_index = np.exp(np.log(signal[list(ANCHOR)]).diff().mean(axis=1).fillna(0).cumsum())
        # 开盘 = 当天收盘：第 t 天收盘定，第 t+1 天收盘换
        _, base = insured(base, base, bond_level, bond_level, anchor_index)
    close[BASE] = base
    carrier = pd.DataFrame({c: np.where(levels[c].notna(), c, None) for c in signal.columns}, index=levels.index)
    atr = cm.atr_from_close(close)
    return Market(close=close, open=close.copy(), atr=atr, carrier=carrier, signal=signal, us=us, tags=sector_tags())


# ---------- 强弱 ----------

def buyable(carriers: pd.Series, cand: str) -> bool:
    """这个候选当天有没有选定的基金。没有时表里是空值。"""
    return isinstance(carriers.get(cand), str)


def strength(signal: pd.DataFrame) -> dict:
    lg = np.log(signal)
    mom = lg.shift(SKIP) - lg.shift(SLOW)                # 12−1
    slow, fast = lg - lg.shift(SLOW), lg - lg.shift(FAST)
    ok = slow.notna() & fast.notna()
    n = ok.sum(axis=1)
    score = slow.where(ok).rank(axis=1) + fast.where(ok).rank(axis=1)
    rank = score.rank(axis=1, ascending=False)
    third = (n // 3).where(n >= MIN_CANDIDATES)
    return {"mom": mom, "slow": slow, "score": score, "strong": rank.le(third, axis=0) & ok,
            "hurdle_mom": mom[list(ANCHOR)].mean(axis=1, skipna=False),
            "hurdle_slow": slow[list(ANCHOR)].mean(axis=1, skipna=False)}


def pick_a(mom_row: pd.Series, hurdle: float, carriers: pd.Series, tags: dict, *, top: int = TOP_N,
           use_hurdle: bool = True, dedup: bool = True) -> list[str]:
    """A 版月末选人：比底座强、买得到，按 12−1 从高到低，同一市场同一行业只留最强的一个，取前 3。"""
    s = mom_row.dropna()
    s = s[[c for c in s.index if buyable(carriers, c)]]
    if use_hurdle:
        if not np.isfinite(hurdle):
            return []
        s = s[s > hurdle]
    picks, seen = [], set()
    for cand in s.sort_values(ascending=False, kind="stable").index:
        tag = tags.get(cand, ("", ""))
        if dedup and tag[1]:
            if tag in seen:
                continue
            seen.add(tag)
        picks.append(cand)
        if len(picks) == top:
            break
    return picks


# ---------- A 版 ----------

def signal_days(dates: pd.DatetimeIndex, phase) -> np.ndarray:
    """每月出信号的那一天。phase='end' 是月末；整数 k 是每月第 k 个交易日。"""
    months = dates.year.values * 12 + dates.month.values
    if phase == "end":
        # 月末 = 下一个交易日已经是下个月。数据的最后一天后面没有交易日，不算
        return np.flatnonzero(months[1:] != months[:-1])
    first = np.flatnonzero(np.r_[True, months[1:] != months[:-1]])
    days = first + int(phase) - 1
    return days[days < len(dates)]


def run_a(m: Market, start: str, *, active: float = ACTIVE_A, top: int = TOP_N, use_hurdle: bool = True,
          dedup: bool = True, phase="end", extra_lag: int = 0, cost: float = cm.COST, picker=None,
          drop: tuple = ()) -> tuple[pd.Series, pd.DataFrame]:
    """返回（净值、每次换仓的记录）。picker 用于随机对照：传入后用它代替按强弱选人。"""
    st = strength(m.signal.drop(columns=list(drop), errors="ignore"))
    dates = m.dates
    i0 = dates.get_loc(dates[dates >= start][0])
    sig_pos = {int(i) for i in signal_days(dates, phase)}
    C, O = m.close.values, m.open.values
    col = {c: j for j, c in enumerate(m.close.columns)}
    held = {BASE: 1.0 / C[i0, col[BASE]]}
    pending, log, equity = {}, [], []
    for t in range(i0, len(dates)):
        due = pending.pop(t, None)
        if due is not None:
            px = {k: (O[t, col[k]] if np.isfinite(O[t, col[k]]) else C[t - 1, col[k]]) for k in set(held) | set(due)}
            value = sum(sh * px[k] for k, sh in held.items())
            traded = sum(abs(due.get(k, 0.0) * value - held.get(k, 0.0) * px[k]) for k in px)
            value -= cost * traded
            held = {k: w * value / px[k] for k, w in due.items() if w > 0}
        equity.append(sum(sh * C[t, col[k]] for k, sh in held.items()))
        if t in sig_pos:
            day = dates[t]
            carriers = m.carrier.loc[day] if day in m.carrier.index else pd.Series(dtype=object)
            if picker is not None:
                picks = picker(day, carriers)
            else:
                row = st["mom"].loc[day] if day in st["mom"].index else pd.Series(dtype=float)
                picks = pick_a(row, st["hurdle_mom"].get(day, np.nan), carriers, m.tags, top=top,
                               use_hurdle=use_hurdle, dedup=dedup)
            target = {BASE: 1.0 - active * len(picks) / top}
            for cand in picks:
                code = carriers[cand]
                target[code] = target.get(code, 0.0) + active / top
            pending[t + 1 + extra_lag] = target
            log.append({"date": day, "picks": picks, "carriers": [carriers[c] for c in picks]})
    return pd.Series(equity, dates[i0:]), pd.DataFrame(log)


# ---------- B 版的卫星 ----------

def run_satellite(m: Market, start: str, *, offset: int = 0, use_hurdle: bool = True, extra_lag: int = 0,
                  cost: float = cm.COST, risk: float = 0.005, cap: float = 0.25, max_pos: int = 8, step: int = 5,
                  cooldown: int = 20, init: float = 2.0, trail: float = 3.0, rng=None,
                  drop: tuple = ()) -> tuple[pd.Series, pd.DataFrame]:
    """卫星这一块自己的净值。没有用掉的钱放在底座；规则照 V1。rng 用于随机对照：
    每个看盘日从买得到的候选里随机抽同样个数，代替按强弱进场。"""
    st = strength(m.signal.drop(columns=list(drop), errors="ignore"))
    dates = m.dates
    i0 = dates.get_loc(dates[dates >= start][0])
    C, O, A = m.close.values, m.open.values, m.atr.values
    col = {c: j for j, c in enumerate(m.close.columns)}
    b = col[BASE]
    base_units = 1.0 / C[i0, b]
    pos, exits, entries, last_entry = {}, {}, [], {}
    equity, log = [], []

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
                exits[cand] = t + 1 + extra_lag
        equity.append(base_units * C[t, b] + sum(p["sh"] * C[t, p["j"]] for p in pos.values()))
        if (t - i0 - offset) % step == 0:
            day = dates[t]
            if day not in st["strong"].index or day not in m.carrier.index:
                continue
            carriers = m.carrier.loc[day]
            can_buy = [c for c in st["strong"].columns if buyable(carriers, c)]
            strong = st["strong"].loc[day]
            wanted = [c for c in can_buy if strong[c]]
            if use_hurdle:
                h = st["hurdle_slow"].get(day, np.nan)
                wanted = [c for c in wanted if np.isfinite(h) and st["slow"].at[day, c] > h]
            if rng is not None:
                wanted = list(rng.choice(can_buy, size=min(len(wanted), len(can_buy)), replace=False)) if can_buy else []
            for cand in wanted:
                code = carriers[cand]
                a = A[t, col[code]]
                if cand in pos or t - last_entry.get(cand, -cm.NEVER) < cooldown or not np.isfinite(a) or a <= 0:
                    continue
                order = rng.random() if rng is not None else st["score"].at[day, cand]
                entries.append((t + 1 + extra_lag, cand, code, init * a, order))
    return pd.Series(equity, dates[i0:]), pd.DataFrame(log)


def run_b(m: Market, start: str, *, satellite: float = SATELLITE_B, offsets=range(5), **kw):
    """B 版 = 70% 底座 + 30% 卫星，每月回到权重。卫星取一周 5 个换仓日的平均。返回（日收益、各换仓日的日收益、成交）。"""
    runs = [run_satellite(m, start, offset=k, **kw) for k in offsets]
    base = m.close[BASE].pct_change().loc[runs[0][0].index].fillna(0.0)
    each = [cm.mix([base, eq.pct_change().fillna(0.0)], [1 - satellite, satellite]) for eq, _ in runs]
    sat = pd.concat([eq.pct_change() for eq, _ in runs], axis=1).mean(axis=1).fillna(0.0)
    trades = pd.concat([t.assign(offset=k) for k, (_, t) in zip(offsets, runs)], ignore_index=True)
    return cm.mix([base, sat], [1 - satellite, satellite]), each, trades
