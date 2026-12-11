"""第 6 次尝试第 1 轮跑完之后的拆解（事后诊断，不是登记的检验，不改判定）。

看三件事：钱是哪几年、哪几个候选赚的和亏的；价格涨幅里有多少是溢价的涨落；期末手里的基金比底座多带了多少溢价，
如果这部分溢价消失，结果是多少。溢价用当天收盘价对当天净值（事后口径）。

用法：python scripts/preflight_v7/sixth_diag.py [rules]     rules 省略是第 1 轮；输出 results/v7-preflight/sixth-diag.json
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
import sixth_run as run  # noqa: E402

pd.set_option("display.width", 250)


def segments(runs: list):
    """每份钱的每一段持有：（候选、基金、起、止、这份钱的份数）。起止是出信号那天。"""
    for eq, log in runs:
        stops = list(log.date[1:]) + [eq.index[-1]]
        for (_, row), nxt in zip(log.iterrows(), stops):
            for cand, code in zip(row.picks, row.carriers):
                yield cand, code, row.date, nxt, len(row.picks)


def by_candidate_and_year(m, runs: list, top) -> pd.DataFrame:
    """每个候选每年对超额的贡献（点，各份钱平均）：基金收益减底座收益，乘权重，记在这一段结束的那一年。"""
    rows, base = [], m.close[sx.BASE]
    for cand, code, a, z, k in segments(runs):
        seg, bseg = m.close[code].loc[a:z], base.loc[a:z]
        if len(seg) > 1 and np.isfinite(seg.iloc[0]):
            w = 1.0 / (top if isinstance(top, int) else k)
            rows.append((z.year, cand, w * (seg.iloc[-1] / seg.iloc[0] - bseg.iloc[-1] / bseg.iloc[0]) / len(runs) * 100))
    frame = pd.DataFrame(rows, columns=["year", "cand", "pts"])
    return frame.pivot_table(index="cand", columns="year", values="pts", aggfunc="sum").fillna(0.0)


def premium_drift(m, runs: list, top, prem: pd.DataFrame) -> pd.DataFrame:
    """同一张表，只算溢价的涨落：这一段里基金的溢价变了多少，减去底座两只基金的溢价变了多少。"""
    anchor = prem[list(an.ANCHOR_FUNDS)].mean(axis=1)
    rows = []
    for cand, code, a, z, k in segments(runs):
        vals = [prem.at[a, code], prem.at[z, code], anchor[a], anchor[z]]
        if np.isfinite(vals).all():
            w = 1.0 / (top if isinstance(top, int) else k)
            rows.append((z.year, cand, w * ((1 + vals[1]) / (1 + vals[0]) - (1 + vals[3]) / (1 + vals[2])) / len(runs) * 100))
    frame = pd.DataFrame(rows, columns=["year", "cand", "pts"])
    return frame.pivot_table(index="cand", columns="year", values="pts", aggfunc="sum").fillna(0.0)


def ending(m, runs: list, top, prem: pd.DataFrame, share: float, years: float) -> dict:
    """期末手里的基金比底座多带的溢价；这部分消失时，年化少多少。"""
    anchor = prem[list(an.ANCHOR_FUNDS)].mean(axis=1)
    last = m.dates[-1]
    held = {}
    for _, log in runs:
        row = log.iloc[-1]
        for code in row.carriers:
            held[code] = held.get(code, 0.0) + 1.0 / (top if isinstance(top, int) else len(row.carriers)) / len(runs)
    factor = 1.0
    for code, w in held.items():
        factor -= share * w * (1 - (1 + anchor[last]) / (1 + prem.at[last, code]))
    return {"期末持有（占这一块）": {k: round(v, 2) for k, v in held.items()},
            "期末溢价%": {k: round(float(prem.at[last, k]) * 100, 1) for k in held}, "底座两只基金平均溢价%": round(float(anchor[last]) * 100, 1),
            "多带的溢价消失时账户少%": round((1 - factor) * 100, 1), "折成每年少（点）": round((factor ** (1 / years) - 1) * 100, 2)}


def diagnose(m, label: str, runs: list, top, share: float, r: pd.Series, base: pd.Series) -> dict:
    codes = sorted({code for _, code, *_ in segments(runs)} | set(an.ANCHOR_FUNDS))
    prem = run.premium_panel(codes).reindex(m.dates).ffill(limit=5)
    contrib, drift = by_candidate_and_year(m, runs, top), premium_drift(m, runs, top, prem)
    years = len(base) / cm.TDAYS
    end = ending(m, runs, top, prem, share, years)
    print(f"\n=== {label}：各候选逐年的贡献（点，按这一块 100% 算）")
    print(contrib.round(1).assign(合计=contrib.sum(axis=1).round(1)).sort_values("合计", ascending=False).to_string())
    print(f"--- 其中溢价涨落的部分：合计 {drift.values.sum():.1f} 点；按年 {drift.sum().round(1).to_dict()}")
    print("--- 期末：", json.dumps(end, ensure_ascii=False))
    return {"各候选逐年的贡献（点）": {c: {int(y): round(float(v), 1) for y, v in row.items() if abs(v) >= 0.05} for c, row in contrib.iterrows()},
            "各候选合计（点）": {c: round(float(v), 1) for c, v in contrib.sum(axis=1).sort_values(ascending=False).items()},
            "逐年合计（点）": {int(y): round(float(v), 1) for y, v in contrib.sum().items()},
            "溢价涨落的部分_合计（点）": round(float(drift.values.sum()), 1),
            "溢价涨落的部分_按候选（点）": {c: round(float(v), 1) for c, v in drift.sum(axis=1).sort_values().items()},
            "溢价涨落的部分_按年（点）": {int(y): round(float(v), 1) for y, v in drift.sum().items()},
            "期末": end, "每年多%": run.gap(r, base), "扣掉期末多带的溢价后每年多%": round(run.gap(r, base) + end["折成每年少（点）"], 2)}


def main() -> None:
    rules = sys.argv[1] if len(sys.argv) > 1 else "round1"
    panels = cm.load_panels()
    m = sx.build_market(panels)
    j = run.judged(m) if rules == "round1" else run.judged(m, rules)
    out = {"说明": f"{rules} 的事后拆解。溢价是当天收盘价对当天净值，事后口径。",
           "A": diagnose(m, "A", j["runs_a"], j.get("top_a", sx.TOP_A), 1.0, j["A"], j["base"]),
           "B 的美股部分": diagnose(m, "B 的美股部分", j["parts"]["runs"], sx.TOP_B, sx.CORE_B, j["B"], j["base"])}
    name = "sixth-diag.json" if rules == "round1" else f"sixth-{rules}-diag.json"
    (cm.OUT / name).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
