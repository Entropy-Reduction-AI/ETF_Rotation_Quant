"""D53 试验登记第 4 组：Owner 2026-12-11 选的两套 v7，历史上是什么样（粗算，指数口径）。

A 高胜率版：美股 60% + 上保险的沪深300 40%。
B 高赔率版：美股 60% + 卫星 30% + 上保险的沪深300 10%。卫星 = 两把尺子最强三分之一进场 + V1 的止损、跟踪、仓位。
美股 = 标普500、纳指100 各半。每月第一个交易日回到权重。

另算：几种配比的底线；2000–2002 年美股腿的压力；Owner 的两条标准（多数年份赚钱；多数时候并且累计跑赢标普）。

用法：python scripts/preflight_v7/two_versions.py     输出 results/v7-preflight/two-versions.json、two-versions-yearly.csv
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

pd.set_option("display.width", 250)


def show(title: str, obj) -> None:
    print(f"\n=== {title}：", json.dumps(obj, ensure_ascii=False))
SAT_START = "2006-03-01"
# 2009 年以前能参选的候选只有十几个（一级行业和宽基），门槛从 15 个降到 10 个，只为看卫星在 2008 年的样子
SAT_MIN_N = 10


def build_legs():
    panels = cm.load_panels()
    df = cm.load_lines()
    A = panels["A"].loc[:cm.END]
    us = cm.mix([df["标普500全收益"], df["纳指100全收益"]], [.5, .5])
    ins, share, orders = cm.insured_leg(df["沪深300全收益"], panels["bond"], panels["cash"])
    _, strong, _, score = cm.signals(A, SAT_MIN_N)
    runs = cm.satellite_all_offsets(cm.close_only(A), cm.atr_from_close(A), strong, score, SAT_START, cash_ret=panels["cash"])
    # 卫星的收益取 5 个换仓日的平均：相当于把这块钱分成 5 份、错开一天执行
    sat = pd.concat([eq.pct_change() for eq, _, _ in runs], axis=1).mean(axis=1).reindex(df.index).fillna(0.0)
    return df, us, ins, sat, dict(runs=runs, share=share, orders=orders)


def summary(r: pd.Series, y: pd.DataFrame) -> dict:
    mine = cm.yearly(r)
    return {"2006起%": round(cm.ann(r, "2006"), 1), "2009起%": round(cm.ann(r, "2009"), 1), "2016起%": round(cm.ann(r, "2016"), 1),
            "最低剩万（按日）": round(cm.floor_wan(r), 1), "赚钱的年份": f"{int((mine > 0).sum())}/{len(mine)}",
            "最差一年%": round(100 * mine.min()), "跑赢标普的年份": f"{int((mine > y['标普500']).sum())}/{len(mine)}",
            "2016年以后跑赢标普": f"{int((mine[mine.index >= 2016] > y['标普500'][y.index >= 2016]).sum())}/11",
            "跑赢纳指的年份": f"{int((mine > y['纳指100']).sum())}/{len(mine)}"}


def dotcom(weights=(.5, .6, .7, .8)) -> dict:
    """2006 年以后的样本里没有 2000–2002。那一次美股腿（标普、纳指各半）跌了多少，各种美股比例还剩多少。"""
    px = cm.us_long_history().loc["2000-01-01":"2005-12-31"]
    half = cm.mix([px["标普500"].pct_change().fillna(0), px["纳指100"].pct_change().fillna(0)], [.5, .5])
    nav = (1 + half).cumprod()
    dd = nav / nav.cummax() - 1
    low = 1 + dd.min()
    out = {"纳指100最深回撤%": round(100 * (px["纳指100"] / px["纳指100"].cummax() - 1).min()),
           "标普500全收益最深回撤%": round(100 * (px["标普500"] / px["标普500"].cummax() - 1).min()),
           "各半最深回撤%": round(100 * dd.min()), "区间": f"{nav.loc[:dd.idxmin()].idxmax().date()} → {dd.idxmin().date()}"}
    for w in weights:
        out[f"美股{int(w * 100)}%"] = {"A股部分不涨不跌_剩万": round(100 * (w * low + 1 - w)),
                                     "A股部分亏20%_剩万": round(100 * (w * low + (1 - w) * .8))}
    return out


def main() -> None:
    df, us, ins, sat, extra = build_legs()
    c, s, n = df["沪深300全收益"], df["标普500全收益"], df["纳指100全收益"]
    lines = {"A 高胜率版（美股60 + 保险沪深300 40）": cm.mix([us, ins], [.6, .4]),
             "B 高赔率版（美股60 + 卫星30 + 保险沪深300 10）": cm.mix([us, sat, ins], [.6, .3, .1]),
             "同仓位不防（美股60 + 沪深300 40）": cm.mix([us, c], [.6, .4]),
             "全拿美股（标普、纳指各半）": us, "标普500": s, "纳指100": n, "BM-主": df["BM-主"]}
    Y = pd.DataFrame({k: cm.yearly(v) for k, v in lines.items()})
    res = {"说明": "粗算，指数口径，数据到 2026-09-30，不是样本外。年化按每年 243 个交易日。",
           "核对": {"纳指2016起年化%（按252天）": round(((1 + n["2016":]).prod() ** (252 / len(n["2016":])) - 1) * 100, 1),
                  "50%美股+50%保险腿_年化%": round(cm.ann(cm.mix([us, ins], [.5, .5])), 2), "库里的K2A_年化%": round(cm.ann(df["K2A"]), 2)}}
    table = pd.DataFrame({k: summary(v, Y) for k, v in lines.items()}).T
    res["两套和对照"] = table.to_dict("index")
    show("核对", res["核对"])
    print("\n=== 两套和对照")
    print(table.to_string())

    runs = extra["runs"]
    sat_only = sat[SAT_START:]
    expo = pd.concat([x for _, x, _ in runs], axis=1).mean(axis=1)
    trades = pd.concat([t for _, _, t in runs])
    years = len(runs[0][0]) / cm.TDAYS
    win = trades.R > 0
    each = [cm.ann(eq.pct_change().dropna()) for eq, _, _ in runs]
    floors = [cm.floor_wan(eq.pct_change().dropna()) for eq, _, _ in runs]
    y2008 = [100 * cm.yearly(eq.pct_change().dropna())[2008] for eq, _, _ in runs]
    res["卫星单看"] = {"年化%（5个换仓日平均）": round(cm.ann(sat_only), 1), "年化%（5个换仓日各自）": [round(x, 1) for x in each],
                   "最低剩万（各自）": [round(x, 1) for x in floors], "平均仓位%": round(100 * expo.mean()),
                   "每年成交笔数": round(len(trades) / len(runs) / years), "胜率%": round(100 * win.mean()),
                   "赔率": round(trades.R[win].mean() / -trades.R[~win].mean(), 2), "期望R": round(trades.R.mean(), 2),
                   "单边换手倍/年": round(trades.w.sum() / len(runs) / years, 1),
                   "2008年%（各自）": [round(x) for x in y2008], "2008年平均仓位%": round(100 * expo["2008"].mean())}
    blocks = {"美股各半": us, "上保险的沪深300": ins, "卫星": sat, "沪深300": c}
    res["各块年化%"] = {k: {a + "起": round(cm.ann(r, a), 1) for a in ("2006", "2009", "2016")} for k, r in blocks.items()}
    show("卫星单看", res["卫星单看"])
    show("各块年化%", res["各块年化%"])

    rows = []
    for w in ((.6, 0, .4), (.6, .3, .1), (.6, .4, 0), (.7, 0, .3), (.7, .3, 0), (.5, .3, .2), (.8, 0, .2)):
        r = cm.mix([us, sat, ins], list(w))
        rows.append({"美股/卫星/保险沪深300": "/".join(str(int(x * 100)) for x in w), **summary(r, Y)})
    grid = pd.DataFrame(rows)
    res["几种配比"] = grid.to_dict("records")
    print("\n=== 几种配比")
    print(grid.to_string(index=False))

    b_each = [cm.mix([us, eq.pct_change().reindex(df.index).fillna(0.0), ins], [.6, .3, .1]) for eq, _, _ in runs]
    res["B版_换仓日不同的范围"] = {"2006起%": [round(cm.ann(r, "2006"), 1) for r in b_each], "2009起%": [round(cm.ann(r, "2009"), 1) for r in b_each],
                           "2016起%": [round(cm.ann(r, "2016"), 1) for r in b_each], "最低剩万": [round(cm.floor_wan(r), 1) for r in b_each]}
    show("B 版：只换每周哪一天出信号", res["B版_换仓日不同的范围"])

    res["2000–2002压力"] = dotcom()
    show("2000–2002 压力", res["2000–2002压力"])

    a, b = list(lines)[:2]
    diff = lines[b] - lines[a]
    te = diff.std() * cm.TDAYS ** .5 * 100
    m = pd.DataFrame({k: (1 + v).groupby([v.index.year, v.index.month]).prod() - 1 for k, v in lines.items()})
    five = np.log1p(m).rolling(60).sum().dropna()
    res["两套的差"] = {"B减A逐年（点）": {int(y): round(100 * v) for y, v in (Y[b] - Y[a]).items()},
                   "B减A年跟踪误差%": round(te, 1), "确认每年1点的差需要多少年": round((2 * te) ** 2)}
    res["Owner的标准"] = {
        "任意连续5年跑赢标普的比例%": {k: round(100 * (five[k] > five["标普500"]).mean()) for k in (a, b)},
        "任意连续5年赚钱的比例%": {k: round(100 * (five[k] > 0).mean()) for k in (a, b)},
        "累计跑赢标普要满足": "A 股那四成的年化 > 标普 − 0.75 ×（纳指 − 标普）",
        "纳指减标普_年化点": {a_ + "起": round(cm.ann(n, a_) - cm.ann(s, a_), 1) for a_ in ("2006", "2009", "2016")},
    }
    show("两套的差", res["两套的差"])
    show("Owner 的标准", res["Owner的标准"])

    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "two-versions.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (Y * 100).round(1).to_csv(cm.OUT / "two-versions-yearly.csv", encoding="utf-8")


if __name__ == "__main__":
    main()
