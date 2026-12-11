"""第 6 次尝试：每一轮登记的 2 次试验（A、B）和只报告的检验。规则在 sixth.py。
第 1 轮登记在 operations/planning/2026-12-11-d56-v7-attempt6-registration.md，
第 2 轮登记在 operations/planning/2026-12-11-d58-v7-attempt6-round2-registration.md。跑完不改规则。

先算判定用的数并写盘，再算只报告的检验，这样后面的检验出错也不影响判定。

用法：python scripts/preflight_v7/sixth_run.py [round1|round2] [输出目录]
     round1 输出 results/v7-preflight/sixth.json 等；round2 输出 sixth-round2.json 等
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import anchor_run as ar  # noqa: E402
import common as cm  # noqa: E402
import industry as ind  # noqa: E402
import sixth as sx  # noqa: E402

pd.set_option("display.width", 250)
FIRST_SIGNAL = "2015-12-31"        # 这天收盘出第一个信号，2016-01-04 开盘第一次成交
DESIGN_SIGNAL = "2005-12-30"
CUT = "2021-06-30"
RANDOM_DRAWS = 200
SEED = 20261212
TECH = ("NDX", "NDXTMC", "SOX", "XLK", "MSCIUSA50")     # 只用来描述“集中在哪”，不是规则
ENERGY = ("SPSIOP", "DJSOEP", "XLE")
RULES = {
    "round1": {"a": {"top": sx.TOP_A}, "core": {}},
    "round2": {"a": {"top": sx.THIRD, "premium_adjust": True}, "core": {"premium_adjust": True}},
}
PREFIX = {"round1": "sixth", "round2": "sixth-round2"}
NOTE = {"round1": "D56 登记的规则原样运行。", "round2": "D58 登记的规则原样运行（第 2 轮，看过第 1 轮的结果之后做的）。"}


class Rules:
    """一轮的规则：A 怎么跑、B 的美股部分怎么跑。对照用的改动通过 kw 盖在上面。"""

    def __init__(self, name: str):
        self.name, self.a, self.core = name, RULES[name]["a"], RULES[name]["core"]

    def run_a(self, m, start, **kw):
        return sx.run_a(m, start, **{**self.a, **kw})

    def run_b(self, m, start, core_kw: dict | None = None, sat_kw: dict | None = None):
        return sx.run_b(m, start, core_kw={**self.core, **(core_kw or {})}, sat_kw=sat_kw)

    def core_alone(self, m, start, **kw):
        """美股族这一块单独占 100% 时的日收益。flags 取 B 的美股部分的设定，top 由调用方给。"""
        return sx.returns(sx.run_core(m, start, **{**self.core, **kw})[0])


# ---------- 描述用的小工具 ----------

def gap(r: pd.Series, base: pd.Series) -> float:
    return round(cm.ann(r) - cm.ann(base.reindex(r.index)), 2)


def relative_underwater(r: pd.Series, base: pd.Series) -> dict:
    """相对全拿美股的净值比。最深落后多少，最长连续多少个月没有回到之前的高点。"""
    ratio = ((1 + r).cumprod() / (1 + base).cumprod()).resample("ME").last()
    peak = ratio.cummax()
    below = (ratio < peak).astype(int)
    longest = int(below.groupby((below == 0).cumsum()).sum().max())
    return {"相对全拿美股最深落后%": round(float((ratio / peak - 1).min() * 100), 1), "最长连续落后（月）": longest}


def cost_sheet(r: pd.Series, base: pd.Series) -> dict:
    yearly = (cm.yearly(r) - cm.yearly(base)) * 100
    worst = yearly.sort_values().head(3)
    best = yearly.sort_values(ascending=False)
    return {"最深回撤%": round(cm.floor_wan(r) - 100, 1), "全拿美股最深回撤%": round(cm.floor_wan(base) - 100, 1),
            "100万最低剩（万）": round(cm.floor_wan(r), 1), "全拿美股100万最低剩（万）": round(cm.floor_wan(base), 1),
            "最差的3年比全拿美股（点）": {int(y): round(float(v), 1) for y, v in worst.items()},
            "逐年差的平均（点）": round(float(yearly.mean()), 2),
            "去掉最好的1、2、3年后逐年差的平均（点）": [round(float(best.iloc[k:].mean()), 2) for k in (1, 2, 3)],
            **relative_underwater(r, base)}


def contributions(m: an.Market, runs: list) -> pd.Series:
    """每个候选对超额的贡献（累计点，各份钱平均）：持有的那一段，基金收益减底座收益，乘以它的权重。"""
    out, base = {}, m.close[sx.BASE]
    for eq, log in runs:
        stops = list(log.date[1:]) + [eq.index[-1]]
        for (_, row), nxt in zip(log.iterrows(), stops):
            for cand, code in zip(row.picks, row.carriers):
                seg, bseg = m.close[code].loc[row.date:nxt], base.loc[row.date:nxt]
                if len(seg) > 1 and np.isfinite(seg.iloc[0]):
                    out[cand] = out.get(cand, 0.0) + (seg.iloc[-1] / seg.iloc[0] - bseg.iloc[-1] / bseg.iloc[0]) / row.k / len(runs)
    return (pd.Series(out, dtype=float) * 100).sort_values(ascending=False)


def weight_panel(m: an.Market, runs: list) -> pd.DataFrame:
    """按候选看的目标仓位（各份钱平均，不算月内漂移）。换仓日的下一个交易日起生效，之前全在底座。"""
    dates = runs[0][0].index
    total = None
    for _, log in runs:
        rows = {}
        for row in log.itertuples():
            pos = dates.get_indexer([row.date])[0] + 1
            if 0 < pos < len(dates):
                w = {sx.BASE: 1.0 - len(row.picks) / row.k}
                for cand in row.picks:
                    w[cand] = w.get(cand, 0.0) + 1.0 / row.k
                rows[dates[pos]] = w
        frame = pd.DataFrame.from_dict(rows, orient="index").reindex(columns=[sx.BASE] + sorted({c for w in rows.values() for c in w} - {sx.BASE}))
        frame = frame.fillna(0.0).reindex(dates).ffill()
        frame[sx.BASE] = frame[sx.BASE].fillna(1.0)
        frame = frame.fillna(0.0)
        total = frame if total is None else total.add(frame, fill_value=0.0)
    return total / len(runs)


def concentration(weights: pd.DataFrame, scale: float = 1.0) -> dict:
    """集中在哪：纳指和科技类、能源类各占多少（底座里的纳指那一半也算进纳指和科技）。scale 是这一块占账户的比例。"""
    w = weights * scale
    tech = w[[c for c in TECH if c in w]].sum(axis=1) + 0.5 * w[sx.BASE] + 0.5 * (1 - scale)
    energy = w[[c for c in ENERGY if c in w]].sum(axis=1)
    single = w.drop(columns=[sx.BASE]).max(axis=1)
    by_year = lambda s: {int(y): round(float(v) * 100) for y, v in s.groupby(s.index.year).mean().items()}  # noqa: E731
    return {"纳指和科技类平均占账户%": round(float(tech.mean() * 100)), "逐年": by_year(tech),
            "能源类平均占账户%": round(float(energy.mean() * 100)), "能源类逐年": by_year(energy),
            "最大的一个主动持仓平均占账户%": round(float(single.mean() * 100)), "最大的一个主动持仓最高占账户%": round(float(single.max() * 100))}


def traded_per_year(runs: list) -> pd.Series:
    """买卖合计（倍），各份钱平均，不算月内漂移。"""
    out = []
    for _, log in runs:
        prev, rows = {sx.BASE: 1.0}, []
        for _, row in log.iterrows():
            target = {sx.BASE: 1.0 - len(row.carriers) / row.k}
            for code in row.carriers:
                target[code] = target.get(code, 0.0) + 1.0 / row.k
            rows.append((row.date.year, sum(abs(target.get(c, 0.0) - prev.get(c, 0.0)) for c in set(target) | set(prev))))
            prev = target
        out.append(pd.DataFrame(rows, columns=["year", "traded"]).groupby("year").traded.sum())
    return pd.concat(out, axis=1).fillna(0.0).mean(axis=1)


def action_days(runs: list, trades: pd.DataFrame | None, years: float) -> float:
    """一年里有几天要下单：换仓后持仓有变化的日子，加上卫星进出的日子（卫星只数一个换仓日的）。"""
    days = set()
    for _, log in runs:
        for prev, row in zip([None] + list(log.carriers), log.itertuples()):
            if prev is None or set(prev) != set(row.carriers):
                days.add(row.date)
    if trades is not None and len(trades):
        one = trades[trades.offset == 0]
        days |= set(one.entry) | set(one.exit)
    return round(len(days) / years, 1)


def premium_panel(codes: list[str]) -> pd.DataFrame:
    """基金当天收盘价比当天净值高多少（事后口径，只用来描述买入时付了多少溢价）。"""
    con = sqlite3.connect(cm.ROOT / "data" / "market.sqlite")
    marks = ",".join("?" * len(codes))
    try:
        px = pd.read_sql_query(f"select code, date, close from bars where adj='raw' and close>0 and code in ({marks})", con, params=codes)
        nav = pd.read_sql_query(f"select code, date, unit_nav from fund_nav where unit_nav>0 and code in ({marks})", con, params=codes)
    finally:
        con.close()
    px["date"], nav["date"] = pd.to_datetime(px["date"]), pd.to_datetime(nav["date"])
    p = px.pivot(index="date", columns="code", values="close")
    n = nav.pivot(index="date", columns="code", values="unit_nav").reindex(p.index)
    prem = p / n.reindex(columns=p.columns) - 1
    return prem.where(prem.abs() < 0.6)             # 份额拆分前后一两天净值和价格不在同一个口径上，去掉


def premium_paid(m: an.Market, runs: list, prem: pd.DataFrame) -> dict:
    """每次新买进一只基金的那天，它的溢价比底座两只基金的平均溢价高多少；卖出那天又高多少。"""
    anchor = prem[list(an.ANCHOR_FUNDS)].mean(axis=1)
    dates = m.dates
    entry, exit_ = [], []
    for _, log in runs:
        prev = set()
        for row in log.itertuples():
            pos = dates.get_indexer([row.date])[0] + 1
            if pos >= len(dates):
                continue
            day = dates[pos]
            now = set(row.carriers)
            for code in now - prev:
                if day in prem.index and np.isfinite(prem.at[day, code]) and np.isfinite(anchor.get(day, np.nan)):
                    entry.append((code, day, prem.at[day, code] - anchor[day]))
            for code in prev - now:
                if day in prem.index and np.isfinite(prem.at[day, code]) and np.isfinite(anchor.get(day, np.nan)):
                    exit_.append((code, day, prem.at[day, code] - anchor[day]))
            prev = now
    e = pd.DataFrame(entry, columns=["code", "day", "extra"])
    x = pd.DataFrame(exit_, columns=["code", "day", "extra"])
    worst = e.sort_values("extra", ascending=False).head(5)
    return {"买入次数": int(len(e)), "买入那天比底座多付的溢价（平均，点）": round(float(e.extra.mean() * 100), 2) if len(e) else None,
            "卖出那天比底座多出的溢价（平均，点）": round(float(x.extra.mean() * 100), 2) if len(x) else None,
            "多付 3 点以上的买入占%": round(float((e.extra > 0.03).mean() * 100), 1) if len(e) else None,
            "多付最多的 5 次": [(r.code, str(r.day.date()), round(float(r.extra * 100), 1)) for r in worst.itertuples()]}


def end_premium(m: an.Market, runs: list, prem: pd.DataFrame, share: float, years: float) -> dict:
    """期末手里的基金比底座多带的溢价；这部分消失时，年化少多少。share 是这一块占账户的比例。"""
    p = prem.reindex(m.dates).ffill(limit=5)
    anchor = p[list(an.ANCHOR_FUNDS)].mean(axis=1)
    last = m.dates[-1]
    held = {}
    for _, log in runs:
        row = log.iloc[-1]
        for code in row.carriers:
            held[code] = held.get(code, 0.0) + 1.0 / row.k / len(runs)
    factor = 1.0
    for code, w in held.items():
        factor -= share * w * (1 - (1 + anchor[last]) / (1 + p.at[last, code]))
    return {"期末持有（占这一块）": {c: round(v, 2) for c, v in held.items()},
            "期末溢价%": {c: round(float(p.at[last, c]) * 100, 1) for c in held}, "底座两只基金平均溢价%": round(float(anchor[last]) * 100, 1),
            "多带的溢价消失时账户少%": round((1 - factor) * 100, 1), "折成每年少（点）": round((factor ** (1 / years) - 1) * 100, 2)}


def random_control(m: an.Market, top, actual: float, rng, qualified: bool, **flags) -> dict:
    """同样的结构（月末那一份），每次随机挑同样多的个数。qualified=True 只在比底座强的候选里挑。
    flags 是这一轮规则的开关（例如扣不扣溢价），“比底座强”按同样的口径算。"""
    cols = sx.us_cols(m)

    def picker(day, carriers, k, row, hurdle):
        row = row.dropna()
        pool = [c for c in row.index if an.buyable(carriers, c) and (not qualified or (np.isfinite(hurdle) and row[c] > hurdle))]
        return list(rng.choice(pool, size=min(k, len(pool)), replace=False)) if pool else []

    draws = np.array([cm.ann(sx.returns(sx.run_sleeve(m, FIRST_SIGNAL, top=top, cols=cols, picker=picker, **flags)[0]))
                      for _ in range(RANDOM_DRAWS)])
    return {"实际年化%（月末那一份）": round(actual, 2), "随机中位%": round(float(np.median(draws)), 2),
            "随机5%–95%": [round(float(np.percentile(draws, q)), 2) for q in (5, 95)],
            "实际排在随机的百分位": round(100 * float((draws < actual).mean()))}


def french_2000_2002() -> dict:
    """集中在强势行业的代价：同一条规则在 French 10 个行业上，2000-01 → 2002-12 的累计收益。"""
    data = ind.load()
    out = {}
    for label, top in (("最强 3 个", 3), ("最强 1 个", 1)):
        frame = ind.run(data["ind10"], data["market"], top=top).loc["2000-01":"2002-12"]
        nav = (1 + frame["策略"]).cumprod()
        out[label] = {"累计%": round(float((nav.iloc[-1] - 1) * 100), 1), "最深回撤%": round(float((nav / nav.cummax() - 1).min() * 100), 1)}
    market = (1 + data["market"].loc["2000-01":"2002-12"]).cumprod()
    hitec = (1 + data["ind10"]["HiTec"].loc["2000-01":"2002-12"]).cumprod()
    out["大盘"] = {"累计%": round(float((market.iloc[-1] - 1) * 100), 1), "最深回撤%": round(float((market / market.cummax() - 1).min() * 100), 1)}
    out["科技行业自己"] = {"累计%": round(float((hitec.iloc[-1] - 1) * 100), 1), "最深回撤%": round(float((hitec / hitec.cummax() - 1).min() * 100), 1)}
    return out


# ---------- 主流程 ----------

def judged(m: an.Market, rules: str = "round1") -> dict:
    """登记的 2 次试验。返回原始结果，后面的检验都从这里取。"""
    rule = Rules(rules)
    base = m.close[sx.BASE].pct_change().loc[FIRST_SIGNAL:].iloc[1:]
    ra, runs_a = rule.run_a(m, FIRST_SIGNAL)
    rb, parts = rule.run_b(m, FIRST_SIGNAL)
    return {"base": base, "A": ra, "B": rb, "runs_a": runs_a, "parts": parts, "rule": rule}


def b_by_phase(parts: dict) -> list[pd.Series]:
    return [cm.mix([sx.returns(eq), parts["satellite"]], [sx.CORE_B, sx.SATELLITE_B]) for eq, _ in parts["runs"]]


def verdict(j: dict) -> dict:
    base = j["base"]
    stats = {"A": ar.describe(j["A"], base), "B": ar.describe(j["B"], base)}
    a, b = stats["A"], stats["B"]
    split = lambda s: int(s.split("/")[0])  # noqa: E731
    each_b = [round(cm.ann(x), 2) for x in b_by_phase(j["parts"])]
    return {"两次试验": stats, "判定": {
        "① A 年化高于全拿美股": bool(a["每年多%"] > 0), "① B 年化高于全拿美股": bool(b["每年多%"] > 0),
        "② A 每年多 2 点以上": bool(a["每年多%"] >= 2), "② B 每年多 2 点以上": bool(b["每年多%"] >= 2),
        "③ A 赚钱月份过半的年份 ≥ 9": bool(split(a["赚钱月份过半的年份"]) >= 9),
        "③ A 跑赢全拿美股的年份 ≥ 6": bool(split(a["跑赢全拿美股的年份"]) >= 6),
        "④ B 日超额 t ≥ 2": bool(b["日超额t值"] >= 2), "④ B 四个换仓日全部高于全拿美股": bool(min(each_b) > cm.ann(base)),
        "B 四个换仓日的年化%": each_b}}


def main(rules: str = "round1", out: Path | None = None) -> None:
    out = out or cm.OUT
    prefix = PREFIX[rules]
    panels, lines = cm.load_panels(), cm.load_lines()
    m = sx.build_market(panels)
    res = {"说明": NOTE[rules] + "2016 年起收益只用基金价格；强弱只用指数和晚两天的净值。"
                 "数据到 2026-09-30，是已经看过的时段，不是样本外。"}
    j = judged(m, rules)
    rule, base, ra, rb, runs_a, parts = j["rule"], j["base"], j["A"], j["B"], j["runs_a"], j["parts"]
    us_index = cm.mix([lines["标普500全收益"], lines["纳指100全收益"]], [.5, .5]).reindex(base.index)
    res["全拿美股"] = {"可交易口径年化%（513500、513100 各半）": round(cm.ann(base), 2), "指数口径年化%": round(cm.ann(us_index), 2)}
    res.update(verdict(j))
    yearly = pd.DataFrame({"A": cm.yearly(ra), "B": cm.yearly(rb), "全拿美股": cm.yearly(base)}) * 100
    res["逐年比全拿美股（点）"] = {int(y): {"A": round(float(r.A - r["全拿美股"]), 1), "B": round(float(r.B - r["全拿美股"]), 1)} for y, r in yearly.iterrows()}
    for k in ("全拿美股", "两次试验", "判定"):
        ar.show(k, res[k])
    print((yearly.assign(**{"A−美": yearly.A - yearly["全拿美股"], "B−美": yearly.B - yearly["全拿美股"]})).round(1).T.to_string())
    out.mkdir(parents=True, exist_ok=True)
    dump = lambda: (out / f"{prefix}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")  # noqa: E731
    dump()
    (yearly.round(1)).to_csv(out / f"{prefix}-yearly.csv", encoding="utf-8")
    nav = pd.DataFrame({"A": (1 + ra).cumprod(), "B": (1 + rb).cumprod(), "全拿美股": (1 + base).cumprod()}).resample("ME").last()
    nav.round(4).to_csv(out / f"{prefix}-nav-monthly.csv", encoding="utf-8")
    for name, runs in (("a", runs_a), ("b-core", parts["runs"])):
        logs = pd.concat([log.assign(phase=str(p)) for (_, log), p in zip(runs, sx.PHASES)])
        cols = ["date", "picks", "carriers", "phase"] if rules == "round1" else ["date", "picks", "carriers", "k", "phase"]
        logs.assign(picks=logs.picks.map("|".join), carriers=logs.carriers.map("|".join))[cols].to_csv(out / f"{prefix}-{name}-picks.csv", index=False, encoding="utf-8")
    trades = parts["trades"]
    trades.assign(R=trades.R.round(4), ret=trades.ret.round(4), w=trades.w.round(4)).to_csv(out / f"{prefix}-b-trades.csv", index=False, encoding="utf-8")

    # ---------- 代价 ----------
    years = len(base) / cm.TDAYS
    core_b = parts["core"]
    wa, wb = weight_panel(m, runs_a), weight_panel(m, parts["runs"])
    prem = premium_panel(sorted({c for _, log in runs_a + parts["runs"] for cs in log.carriers for c in cs} | set(an.ANCHOR_FUNDS)))
    ta, tb = traded_per_year(runs_a), traded_per_year(parts["runs"])
    res["代价"] = {
        "A": {**cost_sheet(ra, base), "每年买卖合计（倍）": round(float(ta.loc[2016:].mean()), 2), "每年要下单的天数": action_days(runs_a, None, years),
              "集中在哪": concentration(wa), "溢价": premium_paid(m, runs_a, prem)},
        "B": {**cost_sheet(rb, base), "美股部分每年买卖合计（倍）": round(float(tb.loc[2016:].mean()), 2),
              "每年要下单的天数": action_days(parts["runs"], trades, years),
              "集中在哪": concentration(wb, sx.CORE_B), "溢价": premium_paid(m, parts["runs"], prem)},
        "同一条规则在 2000–2002 年（French 10 个行业，美元）": french_2000_2002()}
    if rules != "round1":
        ea, eb = end_premium(m, runs_a, prem, 1.0, years), end_premium(m, parts["runs"], prem, sx.CORE_B, years)
        res["代价"]["A"]["期末溢价"] = {**ea, "扣掉期末多带的溢价后每年多%": round(gap(ra, base) + ea["折成每年少（点）"], 2)}
        res["代价"]["B"]["期末溢价"] = {**eb, "扣掉期末多带的溢价后每年多%": round(gap(rb, base) + eb["折成每年少（点）"], 2)}
        res["代价"]["A"]["每次几个名额（占比%）"] = {int(k): round(100 * v, 1) for k, v in pd.concat([log.k for _, log in runs_a]).value_counts(normalize=True).sort_index().items()}
    ar.show("代价", res["代价"])

    # ---------- 只报告的检验 ----------
    checks = {}
    fund = lambda code: m.close[code].pct_change().reindex(base.index).fillna(0.0)  # noqa: E731
    ndx, spx = fund("513100"), fund("513500")
    checks["0 固定拿法对照_每年多%"] = {"全拿纳指（513100）": gap(ndx, base), "纳指四分之三、标普四分之一": gap(cm.mix([ndx, spx], [.75, .25]), base),
                                 "全拿纳指的最深回撤%": round(cm.floor_wan(ndx) - 100, 1)}
    late_a = rule.run_a(m, FIRST_SIGNAL, extra_lag=1)[0]
    late_b = rule.run_b(m, FIRST_SIGNAL, core_kw={"extra_lag": 1}, sat_kw={"extra_lag": 1})[0]
    checks["1 晚一天成交_每年多%"] = {"A": gap(late_a, base), "B": gap(late_b, base)}
    checks["2 成本_每年多%"] = {
        "4 倍（单边 0.2%）": {"A": gap(rule.run_a(m, FIRST_SIGNAL, cost=0.002)[0], base),
                          "B": gap(rule.run_b(m, FIRST_SIGNAL, core_kw={"cost": 0.002}, sat_kw={"cost": 0.002})[0], base)},
        "美股部分 10 倍（单边 0.5%）": {"A": gap(rule.run_a(m, FIRST_SIGNAL, cost=0.005)[0], base),
                               "B": gap(rule.run_b(m, FIRST_SIGNAL, core_kw={"cost": 0.005})[0], base)}}
    rng = np.random.default_rng(SEED)
    end_a = cm.ann(sx.returns(runs_a[0][0]))
    end_b = cm.ann(sx.returns(parts["runs"][0][0]))
    flags_a = {k: v for k, v in rule.a.items() if k != "top"}
    name_a = "最强 3 个" if rule.a["top"] == sx.TOP_A else "最强的三分之一"
    checks["3 随机对照"] = {
        f"{name_a} 对 随机挑买得到的美股族候选": random_control(m, rule.a["top"], end_a, rng, qualified=False, **flags_a),
        f"{name_a} 对 在比底座强的候选里随机挑": random_control(m, rule.a["top"], end_a, rng, qualified=True, **flags_a),
        "最强 1 个 对 随机挑买得到的美股族候选": random_control(m, sx.TOP_B, end_b, rng, qualified=False, **rule.core),
        "最强 1 个 对 在比底座强的候选里随机挑": random_control(m, sx.TOP_B, end_b, rng, qualified=True, **rule.core)}
    core = lambda **kw: gap(rule.core_alone(m, FIRST_SIGNAL, **kw), base)  # noqa: E731
    checks["4 换一种做法_美股族这一块单独每年多%"] = {
        "最强 1 个": core(top=1), "最强 2 个": core(top=2), "最强 3 个": core(top=3),
        "最强 3 个，不设门槛": core(top=3, use_hurdle=False), "最强 3 个，不去重": core(top=3, dedup=False),
        "最强 1 个，不设门槛": core(top=1, use_hurdle=False)}
    if rules != "round1":
        checks["4 换一种做法_美股族这一块单独每年多%"] |= {
            "最强的三分之一": core(top=sx.THIRD), "最强的三分之一，不扣溢价": core(top=sx.THIRD, premium_adjust=False),
            "最强 1 个，不扣溢价": core(top=1, premium_adjust=False)}
        rising_a = rule.run_a(m, FIRST_SIGNAL, need_rising_base=True)[0]
        rising_b = rule.run_b(m, FIRST_SIGNAL, core_kw={"need_rising_base": True})[0]
        worst = lambda r: round(float(((cm.yearly(r) - cm.yearly(base)) * 100).min()), 1)  # noqa: E731
        checks["4b 没有采用的做法：底座自己在跌就留在底座"] = {
            "A": {"每年多%": gap(rising_a, base), "最差的一年比全拿美股（点）": worst(rising_a), "不这样做时最差的一年（点）": worst(ra)},
            "B": {"每年多%": gap(rising_b, base), "最差的一年比全拿美股（点）": worst(rising_b), "不这样做时最差的一年（点）": worst(rb)}}
    checks["5 分段_每年多%"] = {k: {seg: gap(v[a:b], base[a:b]) for seg, (a, b) in
                               {"2016–2020": ("2016", "2020"), "2021–2026": ("2021", "2026")}.items()} for k, v in (("A", ra), ("B", rb))}
    mi = an.index_market(panels, lines)
    plain = mi.close[sx.BASE].pct_change().loc[DESIGN_SIGNAL:].iloc[1:]
    da, db_ = rule.run_a(mi, DESIGN_SIGNAL)[0], rule.run_b(mi, DESIGN_SIGNAL)[0]
    checks["6 一致性检查_指数池2006–2015_每年多%"] = {
        k: {"2006–2015": gap(v, plain), "2006–2007": gap(v["2006":"2007"], plain["2006":"2007"]),
            "2008–2015": gap(v["2008":"2015"], plain["2008":"2015"]), "100万最低剩（万）": round(cm.floor_wan(v), 1)}
        for k, v in (("A", da), ("B", db_))} | {"全拿美股": {"年化%": round(cm.ann(plain), 2), "100万最低剩（万）": round(cm.floor_wan(plain), 1)}}
    checks["7 换仓日_每年多%"] = {"A 四个换仓日各自": {str(p): gap(sx.returns(eq), base) for (eq, _), p in zip(runs_a, sx.PHASES)},
                           "B 四个换仓日各自": {str(p): gap(r, base) for r, p in zip(b_by_phase(parts), sx.PHASES)}}
    ca, cb = contributions(m, runs_a), contributions(m, parts["runs"])
    top_a, top_b = list(ca.index[:3]), list(cb.index[:3])
    checks["8 去掉贡献最大的候选_每年多%"] = {
        "A": {"各候选的贡献（累计点）": {c: round(float(v), 1) for c, v in ca.items()},
              **{f"去掉 {k} 个": gap(rule.run_a(m, FIRST_SIGNAL, skip=tuple(top_a[:k]))[0], base) for k in (1, 2, 3)}},
        "B": {"美股部分各候选的贡献（累计点，按 100% 算）": {c: round(float(v), 1) for c, v in cb.items()},
              **{f"去掉 {k} 个": gap(rule.run_b(m, FIRST_SIGNAL, core_kw={"skip": tuple(top_b[:k])})[0], base) for k in (1, 2, 3)}}}
    cap_a = rule.run_a(m, FIRST_SIGNAL, cap=sx.CAP_SHARE)[0]
    cap_b = rule.run_b(m, FIRST_SIGNAL, core_kw={"cap": sx.CAP_SHARE})[0]
    checks["9 容量对照（100 万起步，每笔不超过近 5 日成交额中位数的 10%）_每年多%"] = {"A": gap(cap_a, base), "B": gap(cap_b, base)}
    sat = parts["satellite"]
    win = trades.ret > 0
    checks["10 B 拆开看"] = {
        "美股部分单独（最强 1 个，占 100%）每年多%": gap(core_b, base),
        "卫星单独比底座每年多%": gap(sat, base), "三成卫星让 B 每年多%": round(sx.SATELLITE_B * (cm.ann(sat) - cm.ann(base)), 2),
        "卫星成交": {"每年笔数（单个换仓日）": round(len(trades) / 5 / years, 1), "赚钱的笔%": round(100 * float(win.mean()), 1),
                 "赚的平均%": round(100 * float(trades.ret[win].mean()), 1), "亏的平均%": round(100 * float(trades.ret[~win].mean()), 1),
                 "每笔期望R": round(float(trades.R.mean()), 3), "最好5%的笔占毛利%": cm.r_stats(trades.R.values)["最好5%的笔占毛利%"]}}
    res["只报告的检验"] = checks
    for k, v in checks.items():
        ar.show(k, v)

    # ---------- 自查：把 2021-06-30 之后的数据砍掉，之前的结果必须一样 ----------
    short = sx.Market6(close=m.close.loc[:CUT], open=m.open.loc[:CUT], atr=m.atr.loc[:CUT], carrier=m.carrier.loc[:CUT],
                       signal=m.signal.loc[:CUT], us=m.us, tags=m.tags, turnover=m.turnover.loc[:CUT], premium=m.premium.loc[:CUT],
                       anchors=m.anchors)
    sa, sb = rule.run_a(short, FIRST_SIGNAL)[0], rule.run_b(short, FIRST_SIGNAL)[0]
    res["自查_砍掉未来数据后过去的结果不变"] = {"A": bool(np.array_equal(sa.values, ra.loc[:CUT].values)),
                                  "B": bool(np.array_equal(sb.values, rb.loc[:CUT].values))}
    ar.show("自查", res["自查_砍掉未来数据后过去的结果不变"])
    dump()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "round1", Path(sys.argv[2]) if len(sys.argv) > 2 else None)
