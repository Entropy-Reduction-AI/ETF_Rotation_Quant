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


def picks_table(m: an.Market, phase, **rule) -> pd.DataFrame:
    """每个信号日选中的候选（只用强弱、溢价和可不可买，不看之后的价格）。"""
    st = an.strength(m.signal[sx.us_cols(m)])
    rows = []
    for i in an.signal_days(m.dates, phase):
        day = m.dates[i]
        if day < pd.Timestamp(FIRST_SIGNAL):
            continue
        carriers = m.carrier.loc[day]
        picks, k = sx.select(m, st, day, carriers, **rule)
        rows.append({"date": day, "picks": picks, "carriers": [carriers[c] for c in picks], "k": k})
    return pd.DataFrame(rows)


def yearly_turnover(table: pd.DataFrame) -> pd.Series:
    """相邻两次目标权重之差的绝对值之和（买卖合计，不算月内漂移），按年加总。"""
    prev, rows = {sx.BASE: 1.0}, []
    for row in table.itertuples():
        target = {sx.BASE: 1.0 - len(row.carriers) / row.k}
        for code in row.carriers:
            target[code] = target.get(code, 0.0) + 1.0 / row.k
        rows.append((row.date.year, sum(abs(target.get(c, 0.0) - prev.get(c, 0.0)) for c in set(target) | set(prev))))
        prev = target
    return pd.DataFrame(rows, columns=["year", "traded"]).groupby("year").traded.sum()


def main(rules: str = "round1") -> None:
    import sixth_run as run
    panels = cm.load_panels()
    m = sx.build_market(panels)
    us, a = sx.us_cols(m), sx.a_cols(m)
    st = an.strength(m.signal[us])
    judged = m.dates[m.dates >= FIRST_SIGNAL]
    res = {"说明": f"{rules}。只数信号、溢价和可不可买，没有算任何组合收益。窗口 2015-12-31 → 2026-09-30。"}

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

    years = (judged[-1] - judged[0]).days / 365.25
    specs = (("A", run.RULES[rules]["a"]), ("B 的美股部分", {"top": sx.TOP_B, **run.RULES[rules]["core"]}))
    for label, rule in specs:
        tables = [picks_table(m, phase, **rule) for phase in sx.PHASES]
        every = pd.concat(tables, ignore_index=True)
        money = {}
        for row in every.itertuples():
            for cand in row.picks:
                money[cand] = money.get(cand, 0.0) + 1.0 / row.k
        traded = pd.concat([yearly_turnover(t) for t in tables], axis=1).mean(axis=1)
        changes = np.mean([sum(set(x) != set(y) for x, y in zip(t.picks, t.picks[1:])) for t in tables]) / years
        res[label] = {
            "钱落到谁头上%": {k: round(100 * v / len(every), 1) for k, v in sorted(money.items(), key=lambda kv: -kv[1])},
            "留在底座的钱%": round(100 * (1 - sum(money.values()) / len(every)), 1),
            "每次几个名额（占比%）": {int(k): round(100 * v, 1) for k, v in every.k.value_counts(normalize=True).sort_index().items()},
            "每次选中几个（占比%）": {int(k): round(100 * v, 1) for k, v in every.picks.apply(len).value_counts(normalize=True).sort_index().items()},
            "每年换人次数（每份钱）": round(float(changes), 1),
            "每年买卖合计（倍，四份钱平均）": {int(y): round(float(v), 2) for y, v in traded.items()},
            "按单边 0.05% 算每年成本（点）": round(float(traded.mean() * cm.COST * 100), 2),
            "按单边 0.5% 算每年成本（点，含溢价和冲击的上限）": round(float(traded.mean() * 0.005 * 100), 2),
            "选中过的基金": sorted(set(every.carriers.explode().dropna())),
        }
        if rule.get("premium_adjust"):
            plain = pd.concat([picks_table(m, phase, **{**rule, "premium_adjust": False}) for phase in sx.PHASES], ignore_index=True)
            moved = [(set(x) - set(y)) for x, y in zip(plain.picks, every.picks)]
            out = pd.Series([c for s in moved for c in s]).value_counts()
            res[label]["扣溢价以后"] = {"选择变了的信号日%": round(100 * float(np.mean([bool(s) for s in moved])), 1),
                                 "被挤掉的候选（次数）": {k: int(v) for k, v in out.items()}}

    sat = sx.satellite_strength(m.signal, a)
    a_buyable = m.carrier[a].reindex(judged).map(lambda x: isinstance(x, str))
    ready = sat["strong"].reindex(judged) & a_buyable & sat["slow"].reindex(judged).gt(sat["hurdle_slow"].reindex(judged), axis=0)
    weekly = ready.iloc[::5]
    res["A 股卫星（每 5 个交易日看一次）"] = {
        "买得到的 A 股候选（每年日均）": {int(y): round(float(v), 1) for y, v in a_buyable.sum(axis=1).groupby(judged.year).mean().items()},
        "够条件的候选（每次看盘平均个数，按年）": {int(y): round(float(v), 1) for y, v in weekly.sum(axis=1).groupby(weekly.index.year).mean().items()},
        "一个都不够条件的看盘日%": round(100 * float((weekly.sum(axis=1) == 0).mean()), 1)}

    if rules != "round1":
        prem = m.premium.reindex(judged)
        anchor = prem[list(m.anchors)].mean(axis=1)
        extra = prem.sub(anchor, axis=0).drop(columns=list(m.anchors))
        res["溢价（第 t 天收盘价对晚两天的净值，减底座两只的平均；点）"] = {
            "各基金在判定窗口里的中位数": {c: round(float(np.expm1(extra[c].median()) * 100), 1) for c in extra if extra[c].notna().sum() > 60},
            "底座两只基金平均溢价_逐年中位数": {int(y): round(float(np.expm1(v) * 100), 1) for y, v in anchor.groupby(judged.year).median().items()}}

    for k, v in res.items():
        print(f"\n=== {k}")
        if isinstance(v, dict):
            for kk, vv in v.items():
                print(f"  {kk}: {json.dumps(vv, ensure_ascii=False)}")
        else:
            print("  " + v)
    name = "sixth-signals.json" if rules == "round1" else f"sixth-{rules}-signals.json"
    (cm.OUT / name).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "round1")
