"""第 6 次尝试的跑前检查（设计评审第 3 步）：只数信号，不算任何组合收益。

数什么：每年有几个美股族候选排得了名、买得到；每个名额落到谁头上；一年换几次、按登记的成本值多少点；
A 股卫星每次看盘有几个候选够条件；6 个新候选的强弱序列从哪天起有读数、最后一个读数是哪天的。

用法：python scripts/preflight_v7/sixth_signals.py     输出 results/v7-preflight/sixth-signals.json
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

FIRST_SIGNAL = "2015-12-31"


def picks_table(m: an.Market, top: int, phase) -> pd.DataFrame:
    """每个信号日选中的候选（只用强弱和可不可买，不看之后的价格）。"""
    st = an.strength(m.signal[sx.us_cols(m)])
    rows = []
    for i in an.signal_days(m.dates, phase):
        day = m.dates[i]
        if day < pd.Timestamp(FIRST_SIGNAL):
            continue
        carriers = m.carrier.loc[day]
        picks = an.pick_a(st["mom"].loc[day], st["hurdle_mom"].get(day, np.nan), carriers, m.tags, top=top)
        rows.append({"date": day, "picks": picks, "carriers": [carriers[c] for c in picks]})
    return pd.DataFrame(rows)


def yearly_turnover(table: pd.DataFrame, top: int) -> pd.Series:
    """相邻两次目标权重之差的绝对值之和（买卖合计，不算月内漂移），按年加总。"""
    prev, rows = {sx.BASE: 1.0}, []
    for _, row in table.iterrows():
        target = {sx.BASE: 1.0 - len(row.carriers) / top}
        for code in row.carriers:
            target[code] = target.get(code, 0.0) + 1.0 / top
        rows.append((row.date.year, sum(abs(target.get(k, 0.0) - prev.get(k, 0.0)) for k in set(target) | set(prev))))
        prev = target
    return pd.DataFrame(rows, columns=["year", "traded"]).groupby("year").traded.sum()


def main() -> None:
    panels = cm.load_panels()
    m = sx.build_market(panels)
    us, a = sx.us_cols(m), sx.a_cols(m)
    st = an.strength(m.signal[us])
    judged = m.dates[m.dates >= FIRST_SIGNAL]
    res = {"说明": "只数信号和可不可买，没有算任何组合收益。窗口 2015-12-31 → 2026-09-30。"}

    buyable = m.carrier[us].reindex(judged).map(lambda x: isinstance(x, str))
    scorable = st["mom"].reindex(judged).notna()
    above = st["mom"].reindex(judged).gt(st["hurdle_mom"].reindex(judged), axis=0)
    by_year = lambda f: {int(y): round(float(v), 1) for y, v in f.sum(axis=1).groupby(judged.year).mean().items()}  # noqa: E731
    res["美股族候选（每年日均个数）"] = {"排得了名": by_year(scorable), "买得到": by_year(buyable),
                             "排得了名、买得到、比底座强": by_year(scorable & buyable & above)}

    first = {}
    for name in sx.EXTRA:
        s, c = m.signal[name].dropna(), m.carrier[name].dropna()
        mom = st["mom"][name].dropna()
        first[name] = {"强弱序列第一个读数": str(s.index[0].date()), "第一次有 12−1": str(mom.index[0].date()) if len(mom) else None,
                       "第一次买得到": str(c.index[0].date()) if len(c) else None, "最后一个读数": str(s.index[-1].date()),
                       "判定窗口里缺读数的天数": int(m.signal[name].reindex(judged).loc[s.index[0]:].isna().sum())}
    res["6 个新候选"] = first

    for label, top in (("A（最强 3 个）", sx.TOP_A), ("B 的美股部分（最强 1 个）", sx.TOP_B)):
        tables = [picks_table(m, top, phase) for phase in sx.PHASES]
        every = pd.concat(tables, ignore_index=True)
        slots = every.picks.explode().dropna()
        years = (judged[-1] - judged[0]).days / 365.25
        traded = pd.concat([yearly_turnover(t, top) for t in tables], axis=1).mean(axis=1)
        changes = np.mean([sum(set(x) != set(y) for x, y in zip(t.picks, t.picks[1:])) for t in tables]) / years
        res[label] = {
            "每个名额落到谁头上%": {k: round(100 * v / (len(every) * top), 1) for k, v in slots.value_counts().items()},
            "空着留在底座的名额%": round(100 * (1 - len(slots) / (len(every) * top)), 1),
            "每次选中几个（占比%）": {int(k): round(100 * v, 1) for k, v in every.picks.apply(len).value_counts(normalize=True).sort_index().items()},
            "每年换人次数（每份钱）": round(float(changes), 1),
            "每年买卖合计（倍，四份钱平均）": {int(y): round(float(v), 2) for y, v in traded.items()},
            "按单边 0.05% 算每年成本（点）": round(float(traded.mean() * cm.COST * 100), 2),
            "按单边 0.5% 算每年成本（点，含溢价和冲击的上限）": round(float(traded.mean() * 0.005 * 100), 2),
            "选中过的基金": sorted(set(every.carriers.explode().dropna())),
        }

    sat = sx.satellite_strength(m.signal, a)
    a_buyable = m.carrier[a].reindex(judged).map(lambda x: isinstance(x, str))
    ready = sat["strong"].reindex(judged) & a_buyable & sat["slow"].reindex(judged).gt(sat["hurdle_slow"].reindex(judged), axis=0)
    weekly = ready.iloc[::5]
    res["A 股卫星（每 5 个交易日看一次）"] = {
        "买得到的 A 股候选（每年日均）": {int(y): round(float(v), 1) for y, v in a_buyable.sum(axis=1).groupby(judged.year).mean().items()},
        "够条件的候选（每次看盘平均个数，按年）": {int(y): round(float(v), 1) for y, v in weekly.sum(axis=1).groupby(weekly.index.year).mean().items()},
        "一个都不够条件的看盘日%": round(100 * float((weekly.sum(axis=1) == 0).mean()), 1)}

    for k, v in res.items():
        print(f"\n=== {k}")
        if isinstance(v, dict):
            for kk, vv in v.items():
                print(f"  {kk}: {json.dumps(vv, ensure_ascii=False)}")
        else:
            print("  " + v)
    (cm.OUT / "sixth-signals.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
