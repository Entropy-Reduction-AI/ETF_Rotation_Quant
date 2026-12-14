"""D64 的合成行情仿真：三份钱先在造出来的行情上跑，不碰历史数据。

造法沿用 sixth_sim：美股一直慢牛；A 股 18 个主题，日收益 = 自己的 β × A 股大盘 + 自己的噪音。
两处补充（登记第 3 节）：主题的 β 从 0.7 到 1.3 排开；ATR 取“只有收盘价的算法 × 2”。
A 股大盘的路径按八种行情写死，只有噪音是随机的，每种行情 30 个随机种子。

事前画像和事先的线写在登记文件第 4 节，是跑这个脚本之前写的。这里只负责把数字跑出来、按线判定。

用法：python scripts/preflight_v7/tranches_sim.py     输出 results/v7-preflight/tranches-sim.json
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import common as cm  # noqa: E402
import sixth_sim as sim  # noqa: E402
import tranches as tr  # noqa: E402

YEAR = sim.YEAR
SEEDS = 30
WARMUP = sim.WARMUP
THEMES = sim.THEMES
BETAS = dict(zip(THEMES, np.linspace(0.7, 1.3, len(THEMES))))
A_IDIO = sim.A_IDIO
ATR_SCALE = 2.0
FLAT2 = (2 * YEAR, 0.0, 0.22)

# 每种行情：A 股大盘的路径（交易日数、这一段总共涨跌、年波动），和要单独量的几段（从第几段到第几段）
SCENARIOS = {
    "1 深跌后尖底": dict(path=[FLAT2, (250, -0.65, 0.40), (180, 1.00, 0.35), (20, -0.20, 0.45), (YEAR, 0.10, 0.25)],
                   spans={"下跌段": (1, 2), "反弹段": (2, 3), "回落段": (3, 4)}, bottom=2, top=3),
    "2 熊市里的反弹": dict(path=[FLAT2, (120, -0.25, 0.30), (30, 0.25, 0.35), (120, -0.30, 0.30), (30, 0.25, 0.35),
                          (120, -0.30, 0.30), (30, 0.20, 0.35), (36, -0.15, 0.30), (YEAR, 0.0, 0.25)],
                    spans={"熊市那两年": (1, 8)}),
    "3 两年大牛市后尖顶": dict(path=[FLAT2, (2 * YEAR, 4.00, 0.30), (60, -0.35, 0.45), (YEAR, -0.30, 0.35)],
                      spans={"牛市段": (1, 2), "见顶后": (2, 3)}, top=2),
    "4 一年牛市后尖顶": dict(path=[FLAT2, (250, 1.50, 0.30), (40, -0.40, 0.55), (YEAR, 0.0, 0.30)],
                     spans={"牛市段": (1, 2), "见顶后": (2, 3)}, top=2),
    "5 慢牛，但跑不过美股": dict(path=[(5 * YEAR, 1.08 ** 5 - 1, 0.20)], spans={}),
    "6 没有方向": dict(path=[(5 * YEAR, 0.0, 0.25)], spans={}),
    "7 十天急涨后回落": dict(path=[(2 * YEAR, 0.90 ** 2 - 1, 0.22), (9, 0.35, 0.60), (60, -0.12, 0.30), (int(1.5 * YEAR), 0.0, 0.25)],
                     spans={"急涨加回落": (1, 3)}),
    "8 主题接力，大盘不动": dict(path=[(5 * YEAR, 0.0, 0.22)], spans={}, relay=(120, 3, 0.60)),
}


def a_levels(market: np.ndarray, rng, relay: tuple | None = None) -> pd.DataFrame:
    n = len(market)
    hot = pd.DataFrame(0.0, index=range(n), columns=THEMES)
    if relay:
        days, k, drift = relay
        for block in range(n // days + 1):
            names = [THEMES[(block * k + j) % len(THEMES)] for j in range(k)]
            hot.loc[block * days:(block + 1) * days - 1, names] = drift
    lr = {c: BETAS[c] * market + hot[c].values / YEAR + rng.normal(0, A_IDIO, n) for c in THEMES}
    return np.exp(pd.DataFrame(lr).cumsum())


def make_market(us: pd.DataFrame, a: pd.DataFrame) -> an.Market:
    m = sim.make_market(us, a)
    return an.Market(close=m.close, open=m.open, atr=m.atr * ATR_SCALE, carrier=m.carrier, signal=m.signal, us=m.us, tags={})


def scenario(name: str, seed: int) -> tuple[an.Market, dict]:
    spec = SCENARIOS[name]
    rng = np.random.default_rng(seed)
    a_market = sim.path(spec["path"], rng)
    n = len(a_market)
    us_market = sim.path([(n, 1.12 ** (n / YEAR) - 1, 0.14)], rng)
    us = sim.us_levels(us_market, sim.leaders(n, [(0, {})]), rng)
    edges = np.r_[0, np.cumsum([d for d, _, _ in spec["path"]])]
    marks = {"spans": {k: (int(edges[a]), int(edges[b])) for k, (a, b) in spec["spans"].items()}}
    for key in ("bottom", "top"):
        if key in spec:
            marks[key] = int(edges[spec[key]])
    return make_market(us, a_levels(a_market, rng, spec.get("relay"))), marks


def span_points(frame: pd.DataFrame, a: int, b: int) -> float:
    """组合在第 a 到第 b 天（整条路径上的位置）比全拿美股多几点。frame 的第 0 行是第 WARMUP+1 天。"""
    part = frame.iloc[max(a - WARMUP - 1, 0):b - WARMUP - 1]
    return float(((1 + part["组合"]).prod() - (1 + part["底座"]).prod()) * 100)


def held_at(frame: pd.DataFrame, day: int) -> float:
    return float(frame["在候选上的仓位"].iloc[min(day - WARMUP - 1, len(frame) - 1)] * 100)


def one(args: tuple) -> dict:
    name, seed = args
    m, marks = scenario(name, seed)
    parts = tr.build(m, str(m.dates[WARMUP].date()))
    years = (len(parts.base) - 1) / YEAR
    out = {}
    for label, kw in tr.VARIANTS.items():
        for trim in (False, True):
            frame = tr.structure(parts, trim=trim, **kw)
            row = {"每年比全拿美股多（点）": tr.excess_per_year(frame)}
            row.update({f"其中{k}": v for k, v in tr.contributions(frame).items()})
            for span, (a, b) in marks["spans"].items():
                row[f"{span}（点）"] = span_points(frame, a, b)
            if "bottom" in marks:
                for d in (20, 60, 120):
                    row[f"见底后 {d} 天在 A 股上的仓位%"] = held_at(frame, marks["bottom"] + d)
            if "top" in marks:
                row["见顶当天在 A 股上的仓位%"] = held_at(frame, marks["top"])
            row["平均在 A 股上的仓位%"] = float(frame["在候选上的仓位"].mean() * 100)
            out[label + ("＋波动缩仓" if trim else "")] = row
    out["成交"] = {"试探仓每年成交笔数（单个换仓日）": len(parts.pilot.trades) / 5 / years,
                 "主仓每年成交笔数（单个换仓日）": len(parts.core.trades) / 5 / years,
                 "试探仓赚钱的笔%": 100 * float((parts.pilot.trades.ret > 0).mean()) if len(parts.pilot.trades) else np.nan,
                 "主仓赚钱的笔%": 100 * float((parts.core.trades.ret > 0).mean()) if len(parts.core.trades) else np.nan,
                 "试探仓自己每年比底座（%）": cm.ann(parts.pilot.ret.iloc[1:]) - cm.ann(parts.base.iloc[1:]),
                 "主仓自己每年比底座（%）": cm.ann(parts.core.ret.iloc[1:]) - cm.ann(parts.base.iloc[1:]),
                 "确认的日子占比%·看市场": 100 * float(parts.confirm["看市场"].mean()),
                 "确认的日子占比%·看盈利": 100 * float(parts.confirm["看盈利"].mean())}
    return out


def summarize(rows: list[dict]) -> dict:
    out = {}
    for label in rows[0]:
        frame = pd.DataFrame([r[label] for r in rows])
        out[label] = {k: round(float(frame[k].median()), 2) for k in frame}
        if label != "成交":
            first = frame.iloc[:, 0]
            out[label]["每年多（点）10 到 90 分位"] = [round(float(first.quantile(q)), 2) for q in (.1, .9)]
    return out


def lines(res: dict) -> dict:
    """登记第 4 节事先的线，两种确认各自判。"""
    control = "对照（主仓 30%）"
    out = {}
    for label in ("三份钱·看市场", "三份钱·看盈利"):
        get = lambda sc, key, who=label: res[sc][who][key]  # noqa: E731
        first = get("1 深跌后尖底", "反弹段（点）") - get("1 深跌后尖底", "反弹段（点）", control)
        quiet = [get(sc, "每年比全拿美股多（点）") for sc in ("5 慢牛，但跑不过美股", "6 没有方向")]
        bear = get("2 熊市里的反弹", "熊市那两年（点）")
        bull = [get(sc, "每年比全拿美股多（点）") - get(sc, "每年比全拿美股多（点）", control)
                for sc in ("3 两年大牛市后尖顶", "4 一年牛市后尖顶")]
        checks = {"1 尖底的反弹段比对照至少多 1.5 点": (round(first, 2), first >= 1.5),
                  "2 行情 5、6 每年亏的不超过 1.5 点": ([round(q, 2) for q in quiet], min(quiet) >= -1.5),
                  "3 熊市那两年合计亏的不超过 5 点": (round(bear, 2), bear >= -5.0),
                  "4 行情 3、4 整段不比对照差": ([round(b, 2) for b in bull], min(bull) >= 0.0)}
        out[label] = {k: {"数": v, "满足": bool(ok)} for k, (v, ok) in checks.items()}
        out[label]["四条都满足"] = all(ok for _, ok in checks.values())
    return out


def main() -> None:
    res = {"说明": f"合成行情，每种 {SEEDS} 个随机种子，报中位数。不含任何历史数据。单位是组合的点。"}
    jobs = [(name, 3000 + 100 * i + seed) for i, name in enumerate(SCENARIOS) for seed in range(SEEDS)]
    with ProcessPoolExecutor() as pool:
        done = list(pool.map(one, jobs, chunksize=4))
    for i, name in enumerate(SCENARIOS):
        res[name] = summarize(done[i * SEEDS:(i + 1) * SEEDS])
        print(f"\n=== {name}")
        print(pd.DataFrame({k: v for k, v in res[name].items() if k != "成交"}).T.to_string())
        print(json.dumps(res[name]["成交"], ensure_ascii=False))
    res["事先的线"] = lines(res)
    print("\n=== 事先的线")
    print(json.dumps(res["事先的线"], ensure_ascii=False, indent=1))
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "tranches-sim.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pd.set_option("display.width", 320)
    main()
