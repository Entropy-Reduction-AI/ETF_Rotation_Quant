"""D64 第 5.1 节：别的市场上，“比美股强一大截”的行情多久来一次、持续多久（只描述，不涉及任何规则）。

每个市场的复权净值 ÷ 底座（SPY、QQQ 各半，每月回到各半）的净值，是“相对美股”的线。
这条线从低点涨 43% 以上、或从高点跌 30% 以上，算一次转折（和 12 月 7 日量 A 股主题用的是同一条线）。
两次转折之间是一段。沪深300 全收益对全拿美股（人民币，2005 年起，看过的数据）放在旁边作参照。

用法：python scripts/preflight_v7/country_legs.py     输出 results/v7-preflight/country-legs.json、country-legs.csv
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

DATA = cm.ROOT / "data" / "research" / "country-etf"
THR = float(np.log(1 / 0.7))
START = "1999-03-10"                     # QQQ 上市
YEAR = 252
LAG = 120                                # 已有成交记录里，确认大约晚五个月
pd.set_option("display.width", 250)


def zigzag(level: pd.Series, thr: float = THR) -> list[tuple]:
    """转折点 [(日期, '底'|'顶')]。最后一个是还没有确认的极值。"""
    l = np.log(level.values)
    piv, hi, lo, d = [], 0, 0, 0
    for i in range(1, len(l)):
        if d >= 0 and l[i] > l[hi]:
            hi = i
        if d <= 0 and l[i] < l[lo]:
            lo = i
        if d == 0:
            if l[i] - l[lo] >= thr:
                piv.append((lo, "底")); d = 1; hi = i
            elif l[hi] - l[i] >= thr:
                piv.append((hi, "顶")); d = -1; lo = i
        elif d == 1 and l[hi] - l[i] >= thr:
            piv.append((hi, "顶")); d = -1; lo = i
        elif d == -1 and l[i] - l[lo] >= thr:
            piv.append((lo, "底")); d = 1; hi = i
    if d != 0:
        piv.append((hi if d == 1 else lo, "顶" if d == 1 else "底"))
    return [(level.index[i], kind) for i, kind in piv]


def load() -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    manifest = pd.read_csv(DATA / "manifest.csv")
    manifest = manifest[manifest.included]
    adj = pd.DataFrame({r.code: pd.read_csv(DATA / f"{r.code}.csv", index_col="date", parse_dates=True).adjclose
                        for r in manifest.itertuples()}).loc[START:]
    base = (1 + cm.mix([adj["SPY"].pct_change(), adj["QQQ"].pct_change()], [.5, .5])).cumprod()
    return adj.drop(columns=["SPY", "QQQ"]), base, manifest.set_index("code")


def legs_of(name: str, level: pd.Series, base: pd.Series) -> list[dict]:
    level = level.dropna()
    ratio = (level / base.reindex(level.index)).dropna()
    piv = zigzag(ratio)
    out = []
    for k, ((d0, k0), (d1, _)) in enumerate(zip(piv[:-1], piv[1:])):
        seg = np.log(ratio.loc[d0:d1])
        total = float(seg.iloc[-1] - seg.iloc[0])
        row = {"市场": name, "方向": "涨" if k0 == "底" else "跌", "起": d0, "止": d1, "交易日": len(seg) - 1,
               "相对美股%": float(np.expm1(total) * 100), "自己%": float((level.loc[d1] / level.loc[d0] - 1) * 100),
               "美股%": float((base.loc[d1] / base.loc[d0] - 1) * 100), "已确认": k < len(piv) - 2,
               "头 20 天占比%": float((seg.iloc[min(20, len(seg) - 1)] - seg.iloc[0]) / total * 100)}
        if k0 == "底":
            at = seg.iloc[min(LAG, len(seg) - 1)]
            row["满 120 天时已走完%"] = float((at - seg.iloc[0]) / total * 100)
            row["120 天以后还剩（相对美股）%"] = float(np.expm1(seg.iloc[-1] - at) * 100) if len(seg) - 1 > LAG else 0.0
            after = np.log(ratio.loc[d1:]).iloc[:41]
            row["见顶后 40 天跌回%"] = float(np.expm1(after.iloc[-1] - after.iloc[0]) * 100) if len(after) > 1 else np.nan
        out.append(row)
    for a, b in zip(out[:-1], out[1:]):
        if b["方向"] == "涨":
            b["之前那段跌了%"] = a["相对美股%"]
        else:
            a["之后那段跌回%"], a["之后那段交易日"] = b["相对美股%"], b["交易日"]
    return out


def summary(legs: pd.DataFrame, market_years: float, markets: int) -> dict:
    up = legs[legs.方向 == "涨"]
    done = up[up.已确认]
    q = lambda s, p: round(float(s.quantile(p)), 0)  # noqa: E731
    decade = (up.起.dt.year // 10 * 10).value_counts().sort_index()
    return {"市场数": markets, "市场 × 年": round(market_years, 0), "上涨段（比美股强 43% 以上）": int(len(up)),
            "每个市场每十年几段": round(len(up) / market_years * 10, 2),
            "按起涨的年代": {f"{int(k)} 年代": int(v) for k, v in decade.items()},
            "一段比美股多%（中位，25 到 75 分位）": [q(up["相对美股%"], .5), q(up["相对美股%"], .25), q(up["相对美股%"], .75)],
            "一段持续几个交易日（中位，25 到 75 分位）": [q(up.交易日, .5), q(up.交易日, .25), q(up.交易日, .75)],
            "持续一年以上的占%": round(100 * float((up.交易日 >= YEAR).mean()), 0),
            "持续两年以上的占%": round(100 * float((up.交易日 >= 2 * YEAR).mean()), 0),
            "头 20 天占这一段的%（中位）": q(up["头 20 天占比%"], .5),
            "满 120 天时已走完%（中位）": q(up["满 120 天时已走完%"], .5),
            "120 天以后还剩 30% 以上的段数": int((up["120 天以后还剩（相对美股）%"] >= 30).sum()),
            "120 天以后还剩 30% 以上的，每个市场每十年几段": round(float((up["120 天以后还剩（相对美股）%"] >= 30).sum()) / market_years * 10, 2),
            "见顶后 40 天跌回%（中位）": q(done["见顶后 40 天跌回%"], .5),
            "之前那段跌了%（中位）": q(up["之前那段跌了%"].dropna(), .5),
            "之后那段跌回%（中位）": q(done["之后那段跌回%"].dropna(), .5),
            "之后那段持续几个交易日（中位）": q(done["之后那段交易日"].dropna(), .5),
            "在上涨段里的日子占%": round(100 * float(up.交易日.sum() / legs.交易日.sum()), 0)}


def a_share_reference() -> tuple[pd.DataFrame, float]:
    """返回（各段、有数据的年数）。年数按整段数据算，不是按第一个转折到最后一个转折。"""
    lines = cm.load_lines().loc["2005-01-01":]
    base = (1 + cm.mix([lines["标普500全收益"], lines["纳指100全收益"]], [.5, .5])).cumprod()
    legs = pd.DataFrame(legs_of("沪深300（参照）", (1 + lines["沪深300全收益"].fillna(0.0)).cumprod(), base))
    return legs, float((lines.index[-1] - lines.index[0]).days / 365.25)


def main() -> None:
    adj, base, manifest = load()
    rows = []
    for code in adj.columns:
        rows += legs_of(f"{manifest.market[code]}（{code}）", adj[code], base)
    legs = pd.DataFrame(rows)
    market_years = float(adj.notna().sum().sum() / YEAR)
    res = {"说明": "相对美股的线，反向 30% 算一次转折。只描述，不涉及规则。价格是 Yahoo 的复权收盘价，美元。",
           "全部市场": summary(legs, market_years, adj.shape[1])}
    for label, lo, hi in (("起涨在 2010 年以前", 1999, 2009), ("起涨在 2010 年以后", 2010, 2026)):
        part = legs[(legs.方向 == "涨") & legs.起.dt.year.between(lo, hi)]
        res[label] = {"上涨段": int(len(part)), "一段比美股多%（中位）": round(float(part["相对美股%"].median()), 0),
                      "持续一年以上的占%": round(100 * float((part.交易日 >= YEAR).mean()), 0),
                      "120 天以后还剩 30% 以上的段数": int((part["120 天以后还剩（相对美股）%"] >= 30).sum())}
    per = legs[legs.方向 == "涨"].groupby("市场").agg(段数=("起", "size"), 最大的一段比美股多=("相对美股%", "max"),
                                                 最长的一段交易日=("交易日", "max")).round(0)
    per["有数据的年数"] = [round(float(adj[c.split("（")[1][:-1]].notna().sum() / YEAR), 1) for c in per.index]
    res["没有出现过上涨段的市场"] = sorted(set(f"{manifest.market[c]}（{c}）" for c in adj.columns) - set(per.index))
    ref, ref_years = a_share_reference()
    res["沪深300（参照，2005 年起，人民币）"] = summary(ref, ref_years, 1)
    res["沪深300 各段"] = [{k: (str(v.date()) if isinstance(v, pd.Timestamp) else (None if pd.isna(v) else round(float(v), 0) if isinstance(v, float) else v))
                        for k, v in r.items()} for r in ref.to_dict("records")]
    print(json.dumps({k: v for k, v in res.items() if k != "沪深300 各段"}, ensure_ascii=False, indent=1))
    print("\n=== 各市场的上涨段\n", per.sort_values("段数", ascending=False).to_string())
    show = ["市场", "起", "止", "交易日", "相对美股%", "自己%", "美股%", "头 20 天占比%", "满 120 天时已走完%", "120 天以后还剩（相对美股）%", "见顶后 40 天跌回%"]
    print("\n=== 全部上涨段（按起涨日期）\n", legs[legs.方向 == "涨"].sort_values("起")[show].to_string(index=False, float_format="%.0f"))
    print("\n=== 沪深300 对全拿美股\n", ref[["方向", "起", "止", "交易日", "相对美股%", "自己%", "美股%"]].to_string(index=False, float_format="%.0f"))
    legs.to_csv(cm.OUT / "country-legs.csv", index=False, float_format="%.2f")
    (cm.OUT / "country-legs.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
