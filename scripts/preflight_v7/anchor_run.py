"""D53 登记的 4 次试验和 8 项只报告的检验。规则在 anchor.py，登记在
operations/planning/2026-12-11-d53-v7-design-registration.md。跑完不改规则。

用法：python scripts/preflight_v7/anchor_run.py     输出 results/v7-preflight/anchor.json 等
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

pd.set_option("display.width", 250)
FIRST_SIGNAL = "2015-12-31"        # 这天收盘出第一个信号，2016-01-04 开盘第一次成交
DESIGN_SIGNAL = "2005-12-30"
RANDOM_DRAWS = 200
SEED = 20261211


def show(title: str, obj) -> None:
    print(f"\n=== {title}：", json.dumps(obj, ensure_ascii=False, default=str))


def months_up(r: pd.Series) -> pd.Series:
    return (1 + r).groupby([r.index.year, r.index.month]).prod() - 1


def describe(r: pd.Series, bench: pd.Series) -> dict:
    """r、bench 是同一段日期上的日收益。"""
    ex = r - bench
    m, mb = months_up(r), months_up(bench)
    by_year = (m > 0).groupby(level=0).agg(["sum", "count"])
    nav = (1 + r).cumprod()
    return {"年化%": round(cm.ann(r), 2), "全拿美股年化%": round(cm.ann(bench), 2), "每年多%": round(cm.ann(r) - cm.ann(bench), 2),
            "日超额t值": round(ex.mean() / ex.std(ddof=1) * len(ex) ** .5, 2), "跟踪误差%": round(ex.std(ddof=1) * cm.TDAYS ** .5 * 100, 1),
            "赚钱的月份%": round(100 * (m > 0).mean(), 1), "全拿美股赚钱的月份%": round(100 * (mb > 0).mean(), 1),
            "赚钱月份过半的年份": f"{int((by_year['sum'] * 2 > by_year['count']).sum())}/{len(by_year)}",
            "跑赢全拿美股的月份%": round(100 * (m > mb).mean(), 1),
            "跑赢全拿美股的年份": f"{int((cm.yearly(r) > cm.yearly(bench)).sum())}/{len(by_year)}",
            "最深回撤%": round(100 * (nav / nav.cummax() - 1).min(), 1), "100万到期末（万）": round(100 * nav.iloc[-1])}


def a_ret(m, start, **kw) -> pd.Series:
    return an.run_a(m, start, **kw)[0].pct_change().dropna()


def b_ret(m, start, **kw) -> pd.Series:
    return an.run_b(m, start, **kw)[0].iloc[1:]


def a_contrib(m: an.Market, eq: pd.Series, log: pd.DataFrame) -> pd.Series:
    """A 版每个候选相对底座的贡献（点）：每次持有的那个月，基金收益减底座收益，乘以它的权重。"""
    out = {}
    base = m.close[an.BASE]
    for (_, row), nxt in zip(log.iterrows(), list(log.date[1:]) + [eq.index[-1]]):
        for cand, code in zip(row.picks, row.carriers):
            seg, bseg = m.close[code].loc[row.date:nxt], base.loc[row.date:nxt]
            if len(seg) > 1 and np.isfinite(seg.iloc[0]):
                out[cand] = out.get(cand, 0.0) + an.ACTIVE_A / an.TOP_N * (seg.iloc[-1] / seg.iloc[0] - bseg.iloc[-1] / bseg.iloc[0])
    return (pd.Series(out) * 100).sort_values(ascending=False)


def main() -> None:
    panels, lines = cm.load_panels(), cm.load_lines()
    m = an.tradable_market(panels)
    m_ins = an.tradable_market(panels, insurance=True)
    res = {"说明": "D53 登记的规则原样运行。2016 年起收益只用基金价格；强弱只用指数。数据到 2026-09-30，是已经看过的时段，不是样本外。"}

    base = m.close[an.BASE].pct_change().loc[FIRST_SIGNAL:].iloc[1:]
    us_index = cm.mix([lines["标普500全收益"], lines["纳指100全收益"]], [.5, .5]).reindex(base.index)
    res["全拿美股"] = {"可交易口径年化%（513500、513100 各半）": round(cm.ann(base), 2), "指数口径年化%": round(cm.ann(us_index), 2),
                   "赚钱的月份%": round(100 * (months_up(base) > 0).mean(), 1)}
    show("全拿美股", res["全拿美股"])

    # ---- 登记的 4 次试验 ----
    eq_a, log_a = an.run_a(m, FIRST_SIGNAL)
    ra = eq_a.pct_change().dropna()
    rb, rb_each, trades = an.run_b(m, FIRST_SIGNAL)
    rb, rb_each = rb.iloc[1:], [x.iloc[1:] for x in rb_each]
    ra_ins = a_ret(m_ins, FIRST_SIGNAL)
    rb_ins = b_ret(m_ins, FIRST_SIGNAL)
    runs = {"A": ra, "B": rb, "A 带保险": ra_ins, "B 带保险": rb_ins}
    res["四次试验"] = {k: describe(v, base) for k, v in runs.items()}
    for k, v in runs.items():
        res["四次试验"][k]["比指数口径的全拿美股每年多%"] = round(cm.ann(v) - cm.ann(us_index), 2)
    print("\n=== 四次试验（2016-01-04 → 2026-09-30，可交易池）")
    print(pd.DataFrame(res["四次试验"]).T.to_string())

    b_each_ann = [round(cm.ann(x), 2) for x in rb_each]
    a_stats, b_stats = res["四次试验"]["A"], res["四次试验"]["B"]
    years_ok = int(a_stats["赚钱月份过半的年份"].split("/")[0])
    res["判定"] = {
        "① A 年化高于全拿美股": bool(a_stats["每年多%"] > 0), "① B 年化高于全拿美股": bool(b_stats["每年多%"] > 0),
        "② A 赚钱月份过半的年份 ≥ 9": bool(years_ok >= 9),
        "③ B 日超额 t ≥ 2": bool(b_stats["日超额t值"] >= 2), "③ B 五个换仓日全部高于全拿美股": bool(min(b_each_ann) > cm.ann(base)),
        "B 五个换仓日的年化%": b_each_ann,
    }
    show("判定", res["判定"])

    # ---- 画像：实际买了什么 ----
    n_picks = log_a.picks.map(len)
    flat = pd.Series([c for p in log_a.picks for c in p])
    is_us = flat.isin(m.us)
    res["A 画像"] = {"换仓次数": len(log_a), "选满 3 个的月份%": round(100 * (n_picks == 3).mean()), "一个都没选的月份%": round(100 * (n_picks == 0).mean()),
                   "平均选几个": round(n_picks.mean(), 2), "入选里美股候选占%": round(100 * is_us.mean()),
                   "入选最多的 8 个": flat.value_counts().head(8).to_dict()}
    win = trades.R > 0
    yrs = len(rb) / cm.TDAYS
    res["B 画像"] = {"每年成交笔数（单个换仓日）": round(len(trades) / 5 / yrs, 1), "胜率%": round(100 * win.mean(), 1),
                   "赔率": round(trades.R[win].mean() / -trades.R[~win].mean(), 2), "每笔期望R": round(trades.R.mean(), 3),
                   "最好5%的笔占毛利%": cm.r_stats(trades.R.values)["最好5%的笔占毛利%"],
                   "成交里美股候选占%": round(100 * trades.cand.isin(m.us).mean()), "成交最多的 8 个": trades.cand.value_counts().head(8).to_dict()}
    show("A 画像", res["A 画像"])
    show("B 画像", res["B 画像"])

    # ---- 8 项只报告的检验 ----
    checks = {}
    checks["1 晚一天成交_每年多%"] = {"A": round(cm.ann(a_ret(m, FIRST_SIGNAL, extra_lag=1)) - cm.ann(base), 2),
                              "B": round(cm.ann(b_ret(m, FIRST_SIGNAL, extra_lag=1)) - cm.ann(base), 2)}
    checks["2 成本4倍_每年多%"] = {"A": round(cm.ann(a_ret(m, FIRST_SIGNAL, cost=0.002)) - cm.ann(base), 2),
                             "B": round(cm.ann(b_ret(m, FIRST_SIGNAL, cost=0.002)) - cm.ann(base), 2)}
    rng = np.random.default_rng(SEED)

    def random_picker(day, carriers):
        pool = [c for c in carriers.index if an.buyable(carriers, c)]
        return list(rng.choice(pool, size=min(an.TOP_N, len(pool)), replace=False))

    rand_a = np.array([cm.ann(a_ret(m, FIRST_SIGNAL, picker=random_picker)) for _ in range(RANDOM_DRAWS)])
    b0 = b_ret(m, FIRST_SIGNAL, offsets=[0])
    rand_b = np.array([cm.ann(b_ret(m, FIRST_SIGNAL, offsets=[0], rng=np.random.default_rng(SEED + k))) for k in range(RANDOM_DRAWS)])
    checks["3 随机对照"] = {
        "A": {"实际年化%": round(cm.ann(ra), 2), "随机中位%": round(float(np.median(rand_a)), 2), "随机5%–95%": [round(float(np.percentile(rand_a, q)), 2) for q in (5, 95)],
              "实际排在随机的百分位": round(100 * float((rand_a < cm.ann(ra)).mean()))},
        "B（换仓日 0）": {"实际年化%": round(cm.ann(b0), 2), "随机中位%": round(float(np.median(rand_b)), 2), "随机5%–95%": [round(float(np.percentile(rand_b, q)), 2) for q in (5, 95)],
                     "实际排在随机的百分位": round(100 * float((rand_b < cm.ann(b0)).mean()))}}
    checks["4 去掉门槛_每年多%"] = {"A": round(cm.ann(a_ret(m, FIRST_SIGNAL, use_hurdle=False)) - cm.ann(base), 2),
                             "B": round(cm.ann(b_ret(m, FIRST_SIGNAL, use_hurdle=False)) - cm.ann(base), 2)}
    checks["5 分段_每年多%"] = {k: {seg: round(cm.ann(v[a:b]) - cm.ann(base[a:b]), 2) for seg, (a, b) in
                               {"2016–2020": ("2016", "2020"), "2021–2026": ("2021", "2026")}.items()} for k, v in (("A", ra), ("B", rb))}
    design = {}
    for label, ins in (("不带保险", False), ("带保险", True)):
        mi = an.index_market(panels, lines, insurance=ins)
        plain = an.index_market(panels, lines).close[an.BASE].pct_change().loc[DESIGN_SIGNAL:].iloc[1:]
        da, db = a_ret(mi, DESIGN_SIGNAL), b_ret(mi, DESIGN_SIGNAL)
        design[label] = {"A": {"年化%": round(cm.ann(da), 2), "每年多%": round(cm.ann(da) - cm.ann(plain), 2), "100万最低剩（万）": round(cm.floor_wan(da), 1)},
                         "B": {"年化%": round(cm.ann(db), 2), "每年多%": round(cm.ann(db) - cm.ann(plain), 2), "100万最低剩（万）": round(cm.floor_wan(db), 1)},
                         "全拿美股": {"年化%": round(cm.ann(plain), 2), "100万最低剩（万）": round(cm.floor_wan(plain), 1)}}
    checks["6 一致性检查_指数池2006–2015"] = design
    checks["7 换仓日"] = {"A 每月哪天出信号_每年多%": {str(ph): round(cm.ann(a_ret(m, FIRST_SIGNAL, phase=ph)) - cm.ann(base), 2) for ph in ("end", 5, 10, 15)},
                      "B 一周五个换仓日_每年多%": [round(x - cm.ann(base), 2) for x in b_each_ann]}
    contrib_a = a_contrib(m, eq_a, log_a)
    contrib_b = (trades.R * trades.w).groupby(trades.cand).sum().sort_values(ascending=False)
    top_a = [c for c in contrib_a.index if c not in an.ANCHOR][:3]
    top_b = [c for c in contrib_b.index if c not in an.ANCHOR][:3]
    checks["8 去掉贡献最大的候选_每年多%"] = {
        "A": {"贡献最大的三个（点）": {c: round(contrib_a[c], 1) for c in top_a},
              **{f"去掉 {k} 个": round(cm.ann(a_ret(m, FIRST_SIGNAL, drop=tuple(top_a[:k]))) - cm.ann(base), 2) for k in (1, 2, 3)}},
        "B": {"贡献最大的三个": top_b,
              **{f"去掉 {k} 个": round(cm.ann(b_ret(m, FIRST_SIGNAL, drop=tuple(top_b[:k]))) - cm.ann(base), 2) for k in (1, 2, 3)}}}
    # ---- 补充报告（不是新规则）：保险单独值多少；2006 年接到 2026 年的全程 ----
    base_ins = m_ins.close[an.BASE].pct_change().loc[FIRST_SIGNAL:].iloc[1:]
    checks["补充_上了保险的全拿美股（可交易池2016–2026）"] = {"年化%": round(cm.ann(base_ins), 2), "每年多%": round(cm.ann(base_ins) - cm.ann(base), 2),
                                             "最深回撤%": round(cm.floor_wan(base_ins) - 100, 1), "全拿美股最深回撤%": round(cm.floor_wan(base) - 100, 1)}
    whole = {}
    for label, ins, post in (("A", False, ra), ("B", False, rb), ("A 带保险", True, ra_ins), ("B 带保险", True, rb_ins)):
        mi = an.index_market(panels, lines, insurance=ins)
        pre = (a_ret if label.startswith("A") else b_ret)(mi, DESIGN_SIGNAL)
        chain = pd.concat([pre, post])
        whole[label] = {"年化%": round(cm.ann(chain), 2), "100万最低剩（万）": round(cm.floor_wan(chain), 1), "100万到期末（万）": round(100 * (1 + chain).prod())}
    plain_pre = an.index_market(panels, lines).close[an.BASE].pct_change().loc[DESIGN_SIGNAL:].iloc[1:]
    chain = pd.concat([plain_pre, base])
    whole["全拿美股"] = {"年化%": round(cm.ann(chain), 2), "100万最低剩（万）": round(cm.floor_wan(chain), 1), "100万到期末（万）": round(100 * (1 + chain).prod())}
    checks["补充_全程2006–2026（2016年前指数池，之后可交易池）"] = whole
    st = an.strength(m.signal)
    rng2 = np.random.default_rng(SEED + 1)

    def above_hurdle_picker(day, carriers):
        row, h = st["mom"].loc[day].dropna(), st["hurdle_mom"].get(day, np.nan)
        pool = [c for c in row.index if an.buyable(carriers, c) and np.isfinite(h) and row[c] > h]
        return list(rng2.choice(pool, size=min(an.TOP_N, len(pool)), replace=False)) if pool else []

    rand_h = np.array([cm.ann(a_ret(m, FIRST_SIGNAL, picker=above_hurdle_picker)) for _ in range(RANDOM_DRAWS)])
    checks["补充_A在过了门槛的候选里随机挑3个"] = {"实际年化%": round(cm.ann(ra), 2), "随机中位%": round(float(np.median(rand_h)), 2),
                                    "随机5%–95%": [round(float(np.percentile(rand_h, q)), 2) for q in (5, 95)],
                                    "实际排在随机的百分位": round(100 * float((rand_h < cm.ann(ra)).mean()))}
    mb = months_up(base)
    by_year = (mb > 0).groupby(level=0).agg(["sum", "count"])
    checks["补充_全拿美股自己赚钱月份过半的年份"] = f"{int((by_year['sum'] * 2 > by_year['count']).sum())}/{len(by_year)}"
    is_us_c = contrib_a.index.isin(m.us)
    counts = pd.Series([c for p in log_a.picks for c in p]).value_counts()
    checks["补充_A每个候选对超额的贡献（累计点）"] = {
        "合计": round(float(contrib_a.sum()), 1), "美股候选合计": round(float(contrib_a[is_us_c].sum()), 1),
        "A股候选合计": round(float(contrib_a[~is_us_c].sum()), 1),
        "最多的5个": {c: [int(counts[c]), round(float(v), 1)] for c, v in contrib_a.head(5).items()},
        "最少的5个": {c: [int(counts[c]), round(float(v), 1)] for c, v in contrib_a.tail(5).items()}}
    # 诊断，不是可以实现的收益：假如指数池里的候选 2016 年起都买得到（指数口径，下一个交易日收盘成交）
    mi_all = an.index_market(panels, lines, start="2005-01-01", end=cm.END)
    base_i = mi_all.close[an.BASE].pct_change().loc[FIRST_SIGNAL:].iloc[1:]
    checks["补充_诊断_假如候选都买得到（指数口径2016–2026，不可实现）_每年多%"] = {
        "A": round(cm.ann(a_ret(mi_all, FIRST_SIGNAL)) - cm.ann(base_i), 2), "B": round(cm.ann(b_ret(mi_all, FIRST_SIGNAL)) - cm.ann(base_i), 2)}
    sat_eq, sat_tr = an.run_satellite(m, FIRST_SIGNAL)
    held_days = sat_tr.days.mul(sat_tr.w).sum() / len(sat_eq)
    checks["补充_B的卫星有多少在场"] = {"卫星里平均有多少在基金上%": round(100 * held_days), "其余在底座%": round(100 * (1 - held_days))}
    res["只报告的检验"] = checks
    for k, v in checks.items():
        show(k, v)

    # ---- 自查：把 2021-06-30 之后的数据砍掉，之前的净值必须一样 ----
    cut = "2021-06-30"
    short = an.Market(close=m.close.loc[:cut], open=m.open.loc[:cut], atr=m.atr.loc[:cut], carrier=m.carrier.loc[:cut],
                      signal=m.signal.loc[:cut], us=m.us, tags=m.tags)
    same_a = np.array_equal(an.run_a(short, FIRST_SIGNAL)[0].values, eq_a.loc[:cut].values)
    sat_full, sat_short = an.run_satellite(m, FIRST_SIGNAL)[0], an.run_satellite(short, FIRST_SIGNAL)[0]
    res["自查_砍掉未来数据后过去的净值不变"] = {"A": bool(same_a), "B 的卫星": bool(np.array_equal(sat_short.values, sat_full.loc[:cut].values))}
    show("自查", res["自查_砍掉未来数据后过去的净值不变"])

    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "anchor.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    yearly = pd.DataFrame({**{k: cm.yearly(v) for k, v in runs.items()}, "全拿美股（可交易）": cm.yearly(base), "全拿美股（指数）": cm.yearly(us_index)})
    (yearly * 100).round(1).to_csv(cm.OUT / "anchor-yearly.csv", encoding="utf-8")
    monthly_nav = pd.DataFrame({**{k: (1 + v).cumprod() for k, v in runs.items()}, "全拿美股（可交易）": (1 + base).cumprod()}).resample("ME").last()
    monthly_nav.round(4).to_csv(cm.OUT / "anchor-nav-monthly.csv", encoding="utf-8")
    log_a.assign(picks=log_a.picks.map("|".join), carriers=log_a.carriers.map("|".join)).to_csv(cm.OUT / "anchor-a-picks.csv", index=False, encoding="utf-8")
    trades.assign(R=trades.R.round(4), ret=trades.ret.round(4), w=trades.w.round(4)).to_csv(cm.OUT / "anchor-b-trades.csv", index=False, encoding="utf-8")
    print("\n逐年 %：")
    print((yearly * 100).round(1).T.to_string())


if __name__ == "__main__":
    main()
