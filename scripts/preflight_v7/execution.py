"""D53 试验登记第 5 组：人工执行不到位，两套各亏多少（2026-12-11，Owner 问哪一套利于执行）。

两套各自的指令数，以及指令晚几天、漏几天、只晚一头时，年化和底线变多少。
另看 B 版能不能做成“每周只操作一次”：止损交给券商条件单（盘中触价就卖），进场和上移止损位每周做一次。

用法：python scripts/preflight_v7/execution.py      输出 results/v7-preflight/execution.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
from common import Execution  # noqa: E402

pd.set_option("display.width", 250)
SEEDS = (20261211, 20261212, 20261213, 20261214, 20261215)
SAT = {
    "按计划：每天收盘后判定，次日开盘成交": [Execution()],
    "所有指令晚 1 天": [Execution(entry_delay=1, exit_delay=1)],
    "所有指令晚 2 天": [Execution(entry_delay=2, exit_delay=2)],
    "所有指令晚 5 天": [Execution(entry_delay=5, exit_delay=5)],
    "只有卖出晚 2 天（舍不得止损）": [Execution(exit_delay=2)],
    "只有卖出晚 5 天": [Execution(exit_delay=5)],
    "只有买入晚 2 天（犹豫）": [Execution(entry_delay=2)],
    "只有买入晚 5 天": [Execution(entry_delay=5)],
    "两成的日子没操作，顺延": [Execution(miss_prob=.2, seed=s) for s in SEEDS],
    "一半的日子没操作，顺延": [Execution(miss_prob=.5, seed=s) for s in SEEDS],
    "每周只看一次，不挂条件单": [Execution(check_step=5)],
    "亏着的不止损，等回本才卖": [Execution(hold_losers=True)],
    "止损挂条件单，每天上移止损位": [Execution(cond_stop=True)],
    "止损挂条件单，每周只操作一次": [Execution(cond_stop=True, check_step=5)],
}
LEG = {
    "按计划": dict(),
    "所有指令晚 1 天": dict(delay_down=1, delay_up=1),
    "所有指令晚 3 天": dict(delay_down=3, delay_up=3),
    "所有指令晚 5 天": dict(delay_down=5, delay_up=5),
    "所有指令晚 10 天": dict(delay_down=10, delay_up=10),
    "只有减仓晚 5 天": dict(delay_down=5),
    "只有减仓晚 10 天": dict(delay_down=10),
    "只有加仓晚 5 天": dict(delay_up=5),
    "只有加仓晚 10 天": dict(delay_up=10),
    "只做月末均线，不做每周缩仓": dict(vol_scaling=False),
}


def action_days(trades: pd.DataFrame, years: float, ex: Execution) -> float:
    """每年要人动手的天数。挂了条件单以后卖出不用人管，人只在每个看盘日进场、改止损位。"""
    if ex.cond_stop:
        return cm.TDAYS / ex.check_step if ex.check_step > 1 else len(set(trades.entry) | set(trades.exit)) / years
    return len(set(trades.entry) | set(trades.exit)) / years


def run_satellite(panel, atr, strong, score, start, cash, total=None) -> pd.DataFrame:
    """每种情形在 5 个换仓日上各跑一遍（随机漏单再乘 5 个种子），报平均和范围。"""
    rows = []
    for name, variants in SAT.items():
        runs = []
        for ex in variants:
            for eq, expo, trades in cm.satellite_all_offsets(panel, atr, strong, score, start, cash_ret=cash, ex=ex):
                r = eq.pct_change().dropna()
                years = len(eq) / cm.TDAYS
                row = {"卫星年化%": cm.ann(r), "卫星最低剩万": cm.floor_wan(r), "每年成交笔数": len(trades) / years,
                       "每年要动手的天数": action_days(trades, years, ex), "每笔期望R": trades.R.mean()}
                if total is not None:
                    whole = total(eq)
                    row.update({"B版2006起年化%": cm.ann(whole, "2006"), "B版最低剩万": cm.floor_wan(whole)})
                runs.append(row)
        f = pd.DataFrame(runs)
        avg = f.mean()
        row = {"情形": name, **{k: round(v, 2 if "R" in k else 1) for k, v in avg.items()}}
        row["卫星年化范围"] = f"{f['卫星年化%'].min():.1f} 到 {f['卫星年化%'].max():.1f}"
        row["卫星最低剩_最差"] = round(f["卫星最低剩万"].min(), 1)
        rows.append(row)
    out = pd.DataFrame(rows)
    out["卫星年化比按计划"] = (out["卫星年化%"] - out["卫星年化%"].iloc[0]).round(1)
    return out


def run_leg(df, us, panels) -> pd.DataFrame:
    rows = []
    for name, kw in LEG.items():
        ins, share, orders = cm.insured_leg(df["沪深300全收益"], panels["bond"], panels["cash"], **kw)
        whole = cm.mix([us, ins], [.6, .4])
        years = len(ins) / cm.TDAYS
        flips = ((orders["from"] == 0) | (orders["to"] == 0)).sum()
        rows.append({"情形": name, "保险腿2006起年化%": round(cm.ann(ins, "2006"), 1), "保险腿2009起年化%": round(cm.ann(ins, "2009"), 1),
                     "保险腿最低剩万": round(cm.floor_wan(ins), 1), "A版2006起年化%": round(cm.ann(whole, "2006"), 1),
                     "A版2009起年化%": round(cm.ann(whole, "2009"), 1), "A版最低剩万": round(cm.floor_wan(whole), 1),
                     "每年指令数": round(len(orders) / years, 1), "其中进出场": round(flips / years, 1)})
    out = pd.DataFrame(rows)
    out["A版2006起比按计划"] = (out["A版2006起年化%"] - out["A版2006起年化%"].iloc[0]).round(1)
    return out


def main() -> None:
    panels = cm.load_panels()
    df = cm.load_lines()
    A = panels["A"].loc[:cm.END]
    us = cm.mix([df["标普500全收益"], df["纳指100全收益"]], [.5, .5])
    ins, _, _ = cm.insured_leg(df["沪深300全收益"], panels["bond"], panels["cash"])

    def b_total(eq):
        sat = eq.pct_change().reindex(df.index).fillna(0.0)
        return cm.mix([us, sat, ins], [.6, .3, .1])

    res = {"说明": "粗算，数据到 2026-09-30，不是样本外。随机漏单的情形是 5 个种子的平均。"}
    leg = run_leg(df, us, panels)
    res["A版_保险腿"] = leg.to_dict("records")
    print("=== A 版：上保险的沪深300 这一腿，指令晚了会怎样（2006-01 → 2026-09）"); print(leg.to_string(index=False))

    _, strong, _, score = cm.signals(A, 10)
    idx = run_satellite(cm.close_only(A), cm.atr_from_close(A), strong, score, "2006-03-01", panels["cash"], total=b_total)
    res["B版_卫星_指数口径2006–2026"] = idx.to_dict("records")
    print("\n=== B 版：卫星，指数口径 2006-03 → 2026-09（只有收盘价，条件单按收盘价触发）"); print(idx.to_string(index=False))

    etf = cm.load_etf_ohlc()
    _, strong_e, _, score_e = cm.signals(etf["close"], 12)
    real = run_satellite(etf, cm.atr_from_ohlc(etf), strong_e, score_e, "2021-01-01", panels["cash"])
    res["B版_卫星_ETF实价2021–2026"] = real.to_dict("records")
    print("\n=== B 版：卫星，ETF 实价 2021-01 → 2026-09（条件单按盘中最低价触发，跳空按开盘价）"); print(real.to_string(index=False))

    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "execution.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
