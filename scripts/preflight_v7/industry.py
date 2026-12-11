"""D55 信息价值预估：在美股内部按强弱挑行业，长历史上每年比大盘多几点。
规则见 operations/planning/2026-12-11-d55-us-industry-selection-long-history.md，这里不放没有登记的数字。

时间顺序：第 m 个月月末，用第 m−11 到第 m−1 个月的累计收益排强弱（跳过第 m 个月），
只留强于大盘的，取最强的几个；第 m+1 个月持有。数据是月收益，没有日内和开盘价的问题。

用法：python scripts/preflight_v7/industry.py     输出 results/v7-preflight/industry.json
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

SRC = cm.ROOT / "data" / "research" / "french-industry"
TOP, LOOKBACK, SKIP = 3, 12, 1
COST = cm.COST
MAIN = ("1927-07", "2015-12")
SEGMENTS = {"1927–1962": ("1927-07", "1962-12"), "1963–1999": ("1963-01", "1999-12"),
            "2000–2015": ("2000-01", "2015-12"), "2016 至今（看过）": ("2016-01", None)}


def read_block(name: str, title: str | None) -> pd.DataFrame:
    """读 French 的 CSV 里的一段月度表，百分比换成小数，缺失值（−99.99、−999）换成空。"""
    with zipfile.ZipFile(SRC / name) as z:
        lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    start = 0 if title is None else next(i for i, x in enumerate(lines) if title in x) + 1
    start = next(i for i in range(start, len(lines)) if lines[i].startswith(","))
    end = start + 1
    while end < len(lines) and lines[end].split(",")[0].strip().isdigit() and len(lines[end].split(",")[0].strip()) == 6:
        end += 1
    frame = pd.read_csv(io.StringIO("\n".join(lines[start:end])), index_col=0)
    frame.columns = [c.strip() for c in frame.columns]
    frame.index = pd.to_datetime(frame.index.astype(str).str.strip(), format="%Y%m") + pd.offsets.MonthEnd(0)
    frame = frame.astype(float)
    return frame.where(frame > -99) / 100


def load() -> dict:
    factors = read_block("F-F_Research_Data_Factors_CSV.zip", None)
    value = "Average Value Weighted Returns -- Monthly"
    return {"market": (factors["Mkt-RF"] + factors["RF"]).rename("大盘"),
            "ind10": read_block("10_Industry_Portfolios_CSV.zip", value),
            "ind49": read_block("49_Industry_Portfolios_CSV.zip", value)}


def strength(returns: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """第 m 行 = 第 m−11 到第 m−1 个月的累计收益。中间有缺失的不算。"""
    log = np.log1p(returns)
    return np.expm1(log.shift(SKIP).rolling(LOOKBACK - SKIP, min_periods=LOOKBACK - SKIP).sum())


def run(industries: pd.DataFrame, market: pd.Series, *, top: int = TOP, active: float = 1.0, hurdle: bool = True,
        cost: float = COST) -> pd.DataFrame:
    """返回每个月的（策略收益、大盘收益、换手、挑中的行业）。第一行是第一个有信号的月份的下一个月。"""
    months = industries.index.intersection(market.index)
    R, M = industries.reindex(months), market.reindex(months)
    score, base = strength(R), strength(M)
    names = list(R.columns)
    weights = pd.Series(0.0, index=names)          # 月初各行业的权重，其余在大盘
    rows = []
    for i in range(len(months) - 1):
        s = score.iloc[i]
        if not np.isfinite(base.iloc[i]) or s.notna().sum() == 0:
            continue
        ok = s.notna() & R.iloc[i + 1].notna()      # 下个月还在的行业才买得到；French 的行业不会中途消失，只有早年没开始的
        if hurdle:
            ok &= s > base.iloc[i]
        picks = s[ok].nlargest(top).index
        target = pd.Series(0.0, index=names)
        target[picks] = active / top
        # 买和卖各算一次：各行业的变动，加上大盘那一份的变动
        traded = float((target - weights).abs().sum() + abs(weights.sum() - target.sum()))
        r_next = R.iloc[i + 1].fillna(0.0)
        gross = float((target * r_next).sum() + (1 - target.sum()) * M.iloc[i + 1])
        net = gross - cost * traded
        rows.append({"month": months[i + 1], "策略": net, "大盘": float(M.iloc[i + 1]), "换手": traded,
                     "在大盘": 1 - float(target.sum()), "挑中": ",".join(picks)})
        weights = target * (1 + r_next) / (1 + gross)   # 月内漂移之后的权重
    return pd.DataFrame(rows).set_index("month")


def summary(frame: pd.DataFrame, start: str | None = None, end: str | None = None) -> dict:
    x = frame.loc[start:end]
    if len(x) < 12:
        return {}
    years = len(x) / 12
    ann = lambda r: float((1 + r).prod() ** (1 / years) - 1) * 100  # noqa: E731
    low = lambda r: float(((1 + r).cumprod() / (1 + r).cumprod().cummax()).min() - 1) * 100  # noqa: E731
    diff = x["策略"] - x["大盘"]
    yearly = (1 + x[["策略", "大盘"]]).groupby(x.index.year).prod() - 1
    gap = (yearly["策略"] - yearly["大盘"]).sort_values(ascending=False) * 100
    return {"年数": round(years, 1), "策略年化%": round(ann(x["策略"]), 2), "大盘年化%": round(ann(x["大盘"]), 2),
            "每年多%": round(ann(x["策略"]) - ann(x["大盘"]), 2),
            "t值": round(float(diff.mean() / diff.std(ddof=1) * len(diff) ** .5), 2),
            "偏离（年化）%": round(float(diff.std(ddof=1) * 12 ** .5 * 100), 2),
            "最深回撤%": round(low(x["策略"]), 1), "大盘最深回撤%": round(low(x["大盘"]), 1),
            "赢的年份": f"{int((gap > 0).sum())}/{len(gap)}", "跑赢大盘的月份%": round(float((diff > 0).mean() * 100), 1),
            "逐年差的平均%": round(float(gap.mean()), 2),
            "去掉最好的1、2、3年后逐年差的平均%": [round(float(gap.iloc[k:].mean()), 2) for k in (1, 2, 3)],
            "最差的3年": {int(y): round(float(v), 1) for y, v in gap.iloc[-3:].items()},
            "每年买卖合计（倍）": round(float(x["换手"].mean() * 12), 2),
            "留在大盘的比例%": round(float(x["在大盘"].mean() * 100), 1)}


def report(frame: pd.DataFrame) -> dict:
    out = {"主窗口 1927-07 → 2015-12": summary(frame, *MAIN)}
    out.update({name: summary(frame, a, b) for name, (a, b) in SEGMENTS.items()})
    return out


def main() -> None:
    data = load()
    market, ten, many = data["market"], data["ind10"], data["ind49"]
    res = {"说明": "D55 登记的规则原样运行。French 行业月收益，美元，含分红。2016 年以后美股行业在 D53 里按指数口径看过。",
           "数据": {"10 个行业": f"{ten.index[0].date()} → {ten.index[-1].date()}", "行业": list(ten.columns)}}
    full = run(ten, market)
    res["主结果（10 个行业，最强 3 个，强于大盘才买，主动仓位 100%）"] = report(full)
    res["主动仓位 40%（D53 的 A 版）"] = report(run(ten, market, active=0.40))
    res["只报告：不设门槛"] = report(run(ten, market, hurdle=False))
    res["只报告：只取最强 1 个"] = report(run(ten, market, top=1))
    res["只报告：49 个行业取最强 15 个"] = report(run(many, market, top=15))
    res["只报告：成本 4 倍"] = report(run(ten, market, cost=4 * COST))
    res["只报告：成本 10 倍（单边 0.5%，相当于每次换仓多付半个点的溢价）"] = report(run(ten, market, cost=10 * COST))
    res["补充（结果出来之后加的）：2000 年至今合并"] = {"最强 3 个": summary(full, "2000-01", None),
                                        "最强 1 个": summary(run(ten, market, top=1), "2000-01", None)}
    picks = full.loc[MAIN[0]:MAIN[1], "挑中"].str.split(",").explode()
    res["主窗口里各行业被挑中的月份占比%"] = {k: round(100 * v / len(full.loc[MAIN[0]:MAIN[1]]), 1) for k, v in picks[picks != ""].value_counts().items()}
    for k, v in res.items():
        print(f"\n=== {k}")
        if isinstance(v, dict) and all(isinstance(x, dict) for x in v.values()):
            for seg, row in v.items():
                print(f"  {seg}: {json.dumps(row, ensure_ascii=False)}")
        else:
            print("  " + json.dumps(v, ensure_ascii=False))
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "industry.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    yearly = (1 + full[["策略", "大盘"]]).groupby(full.index.year).prod() - 1
    (yearly * 100).round(2).to_csv(cm.OUT / "industry-yearly.csv", encoding="utf-8")


if __name__ == "__main__":
    main()
