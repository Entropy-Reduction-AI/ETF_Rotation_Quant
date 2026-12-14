"""第 6 次尝试的引擎：只在美股族内部按强弱挑，全部仓位都用上；A 股只进 B 版的卫星。
规则见 operations/planning/2026-12-11-d56-v7-attempt6-registration.md，这里不放没有登记的数字。

时间顺序（防未来函数），和 D53 相同，另加一条：
- 第 t 天收盘后出信号，A 股指数用到第 t 天，美股指数用到第 t−1 天，基金净值用到第 t−2 天；
- 第 t+1 天开盘成交；
- 基金在自己第一根 K 线之前不存在，流动性只看当天及以前的成交额。

选人、止损的算法沿用 D53 的 anchor.py。这里新写的只有三处：美股族多出来的 6 个候选的强弱序列、
分批换仓、卫星只在 A 股候选里选。新写的部分在 tests/test_v7_sixth.py 里和 anchor.py 对过。

第 2 轮（operations/planning/2026-12-11-d58-v7-attempt6-round2-registration.md）加了两个开关，默认都关着，
关着的时候结果和第 1 轮逐位相同：premium_adjust（强弱里先扣掉比底座多付的溢价）、top="third"（取最强的三分之一）。
need_rising_base（底座自己在跌就留在底座）只用于只报告的对照，D57 的长历史诊断没有支持把它写进规则。
"""

from __future__ import annotations

import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402
import vehicle as vh  # noqa: E402

BASE = an.BASE
TOP_A, TOP_B = 3, 1
PHASES = ("end", 5, 10, 15)            # 每月四个换仓日，各管四分之一的钱
CORE_B, SATELLITE_B = 0.70, 0.30
INDEX_LAG, NAV_LAG = 1, 2
STALE_LIMIT = 10                       # 强弱序列最多沿用 10 个交易日以前的读数
ACCOUNT = 1_000_000.0                  # 容量对照用：起始 100 万
CAP_SHARE = 0.10                       # 容量对照用：单笔不超过近 5 日成交额中位数的 10%
THIRD = "third"                        # 第 2 轮 A 版：取排得了名、买得到的候选里最强的三分之一，至少 1 个
PREMIUM_STALE = 5                      # 当天没有成交的基金，溢价最多沿用 5 个交易日以前的

# 登记表（config/v3/universe.toml）里跟踪美股指数、v6 附表 A 没有收的 6 个容器。
# index 是库里的指数代码（美元），nav 是指数断了以后用来接续的基金（最早上市的那只）。
EXTRA = {
    "NDXTMC": {"index": "NDXTMC", "nav": None, "funds": ["159509"]},
    "MSCIUSA50": {"index": None, "nav": "513850", "funds": ["513850", "159577"]},
    "SPSIBI": {"index": "SPSIBI", "nav": "161127", "funds": ["161127", "159502"]},
    "SPSIOP": {"index": "SPSIOP", "nav": "162411", "funds": ["162411", "159518", "513350"]},
    "DJSOEP": {"index": "DJSOEP", "nav": "162719", "funds": ["162719"]},
    "IXY": {"index": "IXY", "nav": "162415", "funds": ["162415"]},
}
# sector-tags.toml 里没有的两个：纳指科技按成份归信息技术，MSCI 美国 50 是宽基
EXTRA_TAGS = {"NDXTMC": ("us", "信息技术"), "MSCIUSA50": ("us", "")}


@dataclass
class Market6(an.Market):
    turnover: pd.DataFrame | None = None     # 日期 × 基金：近 5 日成交额中位数（元），容量对照用
    premium: pd.DataFrame | None = None      # 日期 × 基金：第 t 天收盘时算得出的溢价（对数），净值晚两天
    anchors: tuple = an.ANCHOR_FUNDS         # 底座的两只基金


# ---------- 数据 ----------

def carriers() -> dict:
    return {**an.CARRIERS, **{name: spec["funds"] for name, spec in EXTRA.items()}}


def load_extra_inputs(end: str = cm.END) -> dict:
    """6 个新候选要用的原始数：指数（美元）、基金单位净值（人民币）、美元中间价。"""
    con = sqlite3.connect(cm.ROOT / "data" / "market.sqlite")

    def read(sql: str, *params) -> pd.Series:
        frame = pd.read_sql_query(sql, con, params=params)
        return pd.Series(frame.iloc[:, 1].astype(float).values, pd.to_datetime(frame.iloc[:, 0]))

    try:
        index = {name: read("select date, close from bars where code=? and adj='raw' and close>0 and date<=? order by date",
                            spec["index"], end) for name, spec in EXTRA.items() if spec["index"]}
        nav = {name: read("select date, unit_nav from fund_nav where code=? and unit_nav>0 and date<=? order by date",
                          spec["nav"], end) for name, spec in EXTRA.items() if spec["nav"]}
        fx = read("select date, close from bars where code='USDCNY' and adj='raw' and date<=? order by date", end)
    finally:
        con.close()
    return {"index": index, "nav": nav, "fx": fx}


def spliced_level(index_usd: pd.Series | None, nav: pd.Series | None, fx: pd.Series) -> pd.Series:
    """一个候选的人民币点位，按“这个数是哪一天的”排。有指数的日子用指数乘中间价；
    指数最后一天之后，用基金净值的涨跌接下去。"""
    idx = None
    if index_usd is not None and len(index_usd):
        rate = fx.reindex(index_usd.index.union(fx.index)).ffill().reindex(index_usd.index)
        idx = (index_usd * rate).dropna()
    if nav is not None and len(nav):
        nav = vh.undo_splits(nav.to_frame("x"))["x"].dropna()
    if idx is None:
        return nav
    if nav is None or not len(nav):
        return idx
    last = idx.index[-1]
    seen = nav.loc[:last]
    if not len(seen):
        raise ValueError("净值在指数结束之后才开始，接不上")
    tail = nav.loc[nav.index > last] / seen.iloc[-1] * idx.iloc[-1]
    return pd.concat([idx, tail])


def known_at_close(level: pd.Series, cal: pd.DatetimeIndex, lag: int) -> pd.Series:
    """A 股第 t 天收盘时看得到的读数：晚 lag 个交易日。读数太旧（超过 STALE_LIMIT 天）就当没有。"""
    grid = cal.union(level.index)
    return level.reindex(grid).ffill(limit=STALE_LIMIT).reindex(cal).shift(lag)


def extra_signals(inputs: dict, cal: pd.DatetimeIndex) -> pd.DataFrame:
    out = {}
    for name, spec in EXTRA.items():
        level = spliced_level(inputs["index"].get(name), inputs["nav"].get(name), inputs["fx"])
        if level is None or not len(level):
            out[name] = pd.Series(np.nan, index=cal)          # 这个候选到这一天为止还没有任何读数
        else:
            out[name] = known_at_close(level, cal, NAV_LAG if spec["nav"] else INDEX_LAG)
    return pd.DataFrame(out)


def load_premium_inputs(codes: list[str], end: str = cm.END) -> dict:
    """算溢价要用的原始数：基金不复权收盘价和单位净值。"""
    con = sqlite3.connect(cm.ROOT / "data" / "market.sqlite")
    marks = ",".join("?" * len(codes))
    try:
        px = pd.read_sql_query(f"select code, date, close from bars where adj='raw' and close>0 and date<=? and code in ({marks})",
                               con, params=[end, *codes])
        nav = pd.read_sql_query(f"select code, date, unit_nav from fund_nav where unit_nav>0 and date<=? and code in ({marks})",
                                con, params=[end, *codes])
    finally:
        con.close()
    px["date"], nav["date"] = pd.to_datetime(px["date"]), pd.to_datetime(nav["date"])
    return {"close": px.pivot(index="date", columns="code", values="close"),
            "nav": nav.pivot(index="date", columns="code", values="unit_nav")}


def stale_premium(close: pd.DataFrame, nav: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """第 t 天收盘时算得出的溢价（对数）：第 t 天收盘价 ÷ 第 t−2 个交易日及以前最近一次公布的单位净值。
    价格和净值都先还原份额拆分。没有净值的基金没有读数；当天没成交的最多沿用 PREMIUM_STALE 天以前的。"""
    codes = [c for c in close.columns if c in nav.columns]
    price = vh.undo_splits(close[codes]).reindex(cal)
    value, _ = vh.known_nav(vh.undo_splits(nav[codes]), cal, NAV_LAG)
    return np.log(price / value[codes]).ffill(limit=PREMIUM_STALE)


def assemble(signal: pd.DataFrame, mapping: dict, funds: dict, us: tuple, start: str, tags: dict,
             anchors: tuple = an.ANCHOR_FUNDS) -> Market6:
    """和 anchor.tradable_market 同样的拼法（不带保险），多带一张成交额中位数的表。"""
    cal = signal.index[signal.index >= start]
    close_raw = funds["close"]
    eligible, median = an.eligibility(close_raw, funds["amount"].reindex(close_raw.index))
    carrier = an.choose_carriers(eligible, median, mapping, signal.columns).reindex(cal)
    close = close_raw.reindex(cal).ffill()
    open_ = funds["open"].reindex(cal)
    atr = an.true_range_atr(funds).reindex(cal).ffill()
    base_o, base_c = an.composite(close[list(anchors)], open_[list(anchors)])
    close, open_, atr = close.copy(), open_.copy(), atr.copy()
    close[BASE], open_[BASE], atr[BASE] = base_c, base_o, np.nan
    return Market6(close=close, open=open_, atr=atr, carrier=carrier, signal=signal, us=us, tags=tags,
                   turnover=median.reindex(cal), anchors=tuple(anchors))


def build_market(panels: dict, start: str = "2014-02-01", end: str = cm.END, inputs: dict | None = None) -> Market6:
    """2016 年起用的市场：v6 附表 A 的 54 个候选，加美股族的 6 个新候选。收益只来自基金自己的价格。"""
    signal, us = an.signal_panel(panels, end)
    extra = extra_signals(inputs or load_extra_inputs(end), signal.index)
    signal = pd.concat([signal, extra], axis=1)
    mapping = carriers()
    funds = an.load_funds(sorted({f for v in mapping.values() for f in v}), end)
    m = assemble(signal, mapping, funds, tuple(us) + tuple(EXTRA), start, {**an.sector_tags(), **EXTRA_TAGS})
    us_funds = sorted({f for c in m.us for f in mapping.get(c, [])} | set(an.ANCHOR_FUNDS))
    raw = load_premium_inputs(us_funds, end)
    m.premium = stale_premium(raw["close"], raw["nav"], m.dates)
    return m


def us_cols(m: an.Market) -> list[str]:
    return [c for c in m.signal.columns if c in m.us]


def a_cols(m: an.Market) -> list[str]:
    return [c for c in m.signal.columns if c not in m.us]


# ---------- 美股族这一块 ----------

def capped(target: dict, room: dict, value: float, cap: float, account: float = ACCOUNT) -> dict:
    """容量对照：每只基金的仓位不超过成交额中位数的 cap 倍除以这份钱的市值，多出来的留在底座。
    account 是这份钱起始有多少元，value 是它现在的净值。"""
    out = {BASE: target.get(BASE, 0.0)}
    for code, w in target.items():
        if code == BASE:
            continue
        limit = cap * (room.get(code) or 0.0) / (account * value)
        out[code] = min(w, limit) if np.isfinite(limit) else 0.0
        out[BASE] += w - out[code]
    return out


def less_premium(row: pd.Series, carriers_: pd.Series, premium_row: pd.Series, anchors: tuple = an.ANCHOR_FUNDS) -> pd.Series:
    """强弱里扣掉多付的溢价：候选当天要买的那只基金的溢价，减去底座两只基金溢价的平均。
    都是对数，和 12−1 同一个单位。算不出溢价的候选没有读数（当天不选）。"""
    anchor = float(np.mean([premium_row.get(f, np.nan) for f in anchors]))
    out = row.copy()
    for cand in row.index:
        code = carriers_.get(cand)
        if isinstance(code, str):
            out[cand] = row[cand] - (premium_row.get(code, np.nan) - anchor)
    return out


def select(m: an.Market, st: dict, day, carriers_: pd.Series, *, top, use_hurdle: bool = True, dedup: bool = True,
           premium_adjust: bool = False, need_rising_base: bool = False, picker=None) -> tuple[list, int]:
    """一个信号日选谁。返回（选中的候选、这次一共几个名额）。"""
    row = st["mom"].loc[day] if day in st["mom"].index else pd.Series(dtype=float)
    hurdle = st["hurdle_mom"].get(day, np.nan)
    ready = sum(an.buyable(carriers_, c) for c in row.dropna().index)
    k = max(1, ready // 3) if top == THIRD else int(top)
    if premium_adjust and getattr(m, "premium", None) is not None and day in m.premium.index:
        row = less_premium(row, carriers_, m.premium.loc[day], getattr(m, "anchors", an.ANCHOR_FUNDS))
    if need_rising_base and not (np.isfinite(hurdle) and hurdle >= 0):
        return [], k
    if picker is not None:
        return picker(day, carriers_, k, row, hurdle), k
    return an.pick_a(row, hurdle, carriers_, m.tags, top=k, use_hurdle=use_hurdle, dedup=dedup), k


def run_sleeve(m: an.Market, start: str, *, top, cols: list[str], phase="end", use_hurdle: bool = True,
               dedup: bool = True, extra_lag: int = 0, cost: float = cm.COST, cap: float | None = None,
               account: float = ACCOUNT, picker=None, skip: tuple = (), premium_adjust: bool = False,
               need_rising_base: bool = False) -> tuple[pd.Series, pd.DataFrame]:
    """每月一次：cols 里比底座强、买得到的候选，按 12−1 取前 top 个，各占 1/top；不足的份额留在底座。
    返回（净值、每次换仓的记录）。算法和 anchor.run_a 在 active=1 时相同。
    cap、account 只用于容量对照；skip 里的候选照样参加排名和门槛的计算，但不买（“去掉某个候选”的对照用）。
    premium_adjust、top="third"、need_rising_base 见文件开头。"""
    st = an.strength(m.signal[list(cols)])
    dates = m.dates
    i0 = dates.get_loc(dates[dates >= start][0])
    sig_pos = {int(i) for i in an.signal_days(dates, phase)}
    C, O = m.close.values, m.open.values
    col = {c: j for j, c in enumerate(m.close.columns)}
    held = {BASE: 1.0 / C[i0, col[BASE]]}
    pending, log, equity = {}, [], []
    for t in range(i0, len(dates)):
        due = pending.pop(t, None)
        if due is not None:
            target, room = due
            px = {k: (O[t, col[k]] if np.isfinite(O[t, col[k]]) else C[t - 1, col[k]]) for k in set(held) | set(target)}
            value = sum(sh * px[k] for k, sh in held.items())
            if cap is not None:
                target = capped(target, room, value, cap, account)
            traded = sum(abs(target.get(k, 0.0) * value - held.get(k, 0.0) * px[k]) for k in px)
            value -= cost * traded
            held = {k: w * value / px[k] for k, w in target.items() if w > 0}
        equity.append(sum(sh * C[t, col[k]] for k, sh in held.items()))
        if t in sig_pos:
            day = dates[t]
            carriers_ = m.carrier.loc[day] if day in m.carrier.index else pd.Series(dtype=object)
            if skip:
                carriers_ = carriers_.copy()
                carriers_[[c for c in skip if c in carriers_.index]] = np.nan
            picks, k = select(m, st, day, carriers_, top=top, use_hurdle=use_hurdle, dedup=dedup,
                              premium_adjust=premium_adjust, need_rising_base=need_rising_base, picker=picker)
            target = {BASE: 1.0 - 1.0 * len(picks) / k}
            for cand in picks:
                code = carriers_[cand]
                target[code] = target.get(code, 0.0) + 1.0 / k
            room = None
            if cap is not None:
                room = {code: float(m.turnover.at[day, code]) for code in target if code != BASE}
            pending[t + 1 + extra_lag] = (target, room)
            log.append({"date": day, "picks": picks, "carriers": [carriers_[c] for c in picks], "k": k})
    return pd.Series(equity, dates[i0:]), pd.DataFrame(log, columns=["date", "picks", "carriers", "k"])


def pooled(equities: list[pd.Series]) -> pd.Series:
    """几份钱各管各的、互相不调：合起来的净值是各份净值的平均。"""
    return pd.concat([eq / eq.iloc[0] for eq in equities], axis=1).mean(axis=1)


def run_core(m: an.Market, start: str, *, top, phases=PHASES, share: float = 1.0, **kw) -> tuple[pd.Series, list]:
    """美股族这一块：钱分成几份，每份在一个月里不同的日子换仓。返回（净值、各份的（净值、记录））。
    share 是这一块占整个账户的比例，只在容量对照里用来算每份钱有多少元。"""
    kw.setdefault("account", ACCOUNT * share / len(phases))
    runs = [run_sleeve(m, start, top=top, cols=us_cols(m), phase=p, **kw) for p in phases]
    return pooled([eq for eq, _ in runs]), runs


# ---------- A 股卫星 ----------

def satellite_strength(signal: pd.DataFrame, universe: list[str]) -> dict:
    """两把尺子只在 universe 里排名；门槛仍是标普、纳指 250 天涨幅的平均。universe 是全部候选时和 anchor.strength 相同。"""
    lg = np.log(signal)
    slow, fast = lg - lg.shift(an.SLOW), lg - lg.shift(an.FAST)
    u = list(universe)
    ok = slow[u].notna() & fast[u].notna()
    n = ok.sum(axis=1)
    score = slow[u].where(ok).rank(axis=1) + fast[u].where(ok).rank(axis=1)
    rank = score.rank(axis=1, ascending=False)
    third = (n // 3).where(n >= an.MIN_CANDIDATES)
    return {"slow": slow[u], "score": score, "strong": rank.le(third, axis=0) & ok,
            "hurdle_slow": slow[list(an.ANCHOR)].mean(axis=1, skipna=False)}


def run_satellite(m: an.Market, start: str, *, universe: list[str], offset: int = 0, use_hurdle: bool = True,
                  extra_lag: int = 0, cost: float = cm.COST, risk: float = 0.005, cap: float = 0.25, max_pos: int = 8,
                  step: int = 5, cooldown: int = 20, init: float = 2.0, trail: float = 3.0,
                  rng=None) -> tuple[pd.Series, pd.DataFrame]:
    """anchor.run_satellite 的同一套规则（V1 的止损和仓位），只在 universe 里的候选进场。没有用掉的钱放在底座。"""
    st = satellite_strength(m.signal, universe)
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
            carriers_ = m.carrier.loc[day]
            can_buy = [c for c in st["strong"].columns if an.buyable(carriers_, c)]
            strong = st["strong"].loc[day]
            wanted = [c for c in can_buy if strong[c]]
            if use_hurdle:
                h = st["hurdle_slow"].get(day, np.nan)
                wanted = [c for c in wanted if np.isfinite(h) and st["slow"].at[day, c] > h]
            if rng is not None:
                wanted = list(rng.choice(can_buy, size=min(len(wanted), len(can_buy)), replace=False)) if can_buy else []
            for cand in wanted:
                code = carriers_[cand]
                a = A[t, col[code]]
                if cand in pos or t - last_entry.get(cand, -cm.NEVER) < cooldown or not np.isfinite(a) or a <= 0:
                    continue
                order = rng.random() if rng is not None else st["score"].at[day, cand]
                entries.append((t + 1 + extra_lag, cand, code, init * a, order))
    return pd.Series(equity, dates[i0:]), pd.DataFrame(log, columns=["cand", "code", "entry", "exit", "R", "ret", "days", "w"])


def run_a_share_satellite(m: an.Market, start: str, *, offsets=range(5), **kw) -> tuple[pd.Series, pd.DataFrame]:
    """卫星：一周五个换仓日各管五分之一的钱。返回（净值、全部成交）。"""
    runs = [run_satellite(m, start, universe=a_cols(m), offset=k, **kw) for k in offsets]
    trades = pd.concat([t.assign(offset=k) for k, (_, t) in zip(offsets, runs)], ignore_index=True)
    return pooled([eq for eq, _ in runs]), trades


# ---------- 两个版本 ----------

def returns(nav: pd.Series) -> pd.Series:
    return nav.pct_change().iloc[1:]


def run_a(m: an.Market, start: str, *, top=TOP_A, **kw) -> tuple[pd.Series, list]:
    """A 版：全部在美股族。第 1 轮取最强 3 个，第 2 轮取最强的三分之一。返回（日收益、各份的记录）。"""
    nav, runs = run_core(m, start, top=top, **kw)
    return returns(nav), runs


def run_b(m: an.Market, start: str, *, core_kw: dict | None = None, sat_kw: dict | None = None) -> tuple[pd.Series, dict]:
    """B 版：七成在美股族最强的 1 个，三成是 A 股卫星，每月回到七三。返回（日收益、各部分）。"""
    core, runs = run_core(m, start, **{"top": TOP_B, "share": CORE_B, **(core_kw or {})})
    sat, trades = run_a_share_satellite(m, start, **(sat_kw or {}))
    core_r, sat_r = returns(core), returns(sat)
    return cm.mix([core_r, sat_r], [CORE_B, SATELLITE_B]), {"core": core_r, "satellite": sat_r, "runs": runs, "trades": trades}
