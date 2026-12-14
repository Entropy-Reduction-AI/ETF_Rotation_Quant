"""V7 因子库的雏形：每个因子一张卡，按信息标准验收，不看组合的年化。
登记见 operations/planning/2026-12-14-d60-v7-factor-cards-registration.md，这里不放没有登记的数字。

约定（防未来函数）：
- 信号表的第 m 行 = 第 m 个月月末收盘后已经知道的读数，只用到第 m 个月为止的数据；
- 它预测的是第 m+1 个月的收益；
- 所有因子的方向都写成“读数越高，预计下个月越好”。

怎么加一张卡：写一个 signal 函数（输入 Pool，输出信号表），在 SPECS 里登记默认参数、对照参数、文献和机制，
先把登记提交，再运行。tests/test_v7_factor_cards.py 会自动对每个登记的因子做“砍掉未来、过去不变”的检查。

用法：python scripts/preflight_v7/factor_cards.py [baseline]
     baseline 只跑 12−1，用来核对评估器；不带参数跑全部，输出 results/v7-preflight/factor-cards.json
"""

from __future__ import annotations

import io
import json
import sys
import warnings
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

SRC = cm.ROOT / "data" / "research" / "french-industry"
MAIN = ("1927-07", "2015-12")                      # 按“被预测的那个月”算
SEGMENTS = {"1927–1962": ("1927-07", "1962-12"), "1963–1999": ("1963-01", "1999-12"), "2000–2015": ("2000-01", "2015-12")}
HOLDOUT = ("2016-01", "2026-10")
OTHER = ("2006-01", "2026-09")                     # A 股指数池
T_PASS = 3.0
MIN_NAMES = {"美国 49 个行业": 20, "A 股 39 个指数": 8}
COST = 0.002                                       # 单边，v6 预演的口径；只用于“成本占毛收益多少”这一条
HORIZONS = (1, 3, 6, 12)
BASE = "MOM"


@dataclass(frozen=True)
class Windows:
    """一个候选池的验收窗口、分段和留出段（都按被预测的月份算），以及“成本”一条用的单边成本。"""
    main: tuple
    segments: dict
    holdout: tuple
    holdout_label: str
    cost: float


FRENCH = Windows(MAIN, SEGMENTS, HOLDOUT, "留出段 2016-01 → 2026-10（没有参加验收）", COST)


# ---------- 数据 ----------

@dataclass
class Pool:
    """一个候选池。monthly、daily 是收益（小数）；market 是大盘月收益；factors 是 Fama–French 月度因子（可以没有）；
    extras 放年度或月度的其他表（账面市值比、公司数、平均市值）。"""
    name: str
    monthly: pd.DataFrame
    daily: pd.DataFrame | None = None
    market: pd.Series | None = None
    factors: pd.DataFrame | None = None
    extras: dict = field(default_factory=dict)

    def upto(self, month: pd.Timestamp) -> "Pool":
        """只保留到某个月月末为止的数据。检查未来函数用。"""
        cut = lambda f: None if f is None else f.loc[:month]  # noqa: E731
        extras = {k: (v.loc[:month.year] if v.index.dtype.kind in "iu" else v.loc[:month]) for k, v in self.extras.items()}
        return Pool(self.name, cut(self.monthly), cut(self.daily), cut(self.market), cut(self.factors), extras)


def read_block(name: str, title: str | None, width: int, scale: float = 1.0) -> pd.DataFrame:
    """读 French 的 CSV 里的一张表。width 是第一列日期的位数：4 年、6 月、8 日。缺失值（−99.99、−999）换成空。"""
    with zipfile.ZipFile(SRC / name) as z:
        lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    start = 0 if title is None else next(i for i, x in enumerate(lines) if title in x) + 1
    start = next(i for i in range(start, len(lines)) if lines[i].startswith(","))
    end = start + 1
    while end < len(lines) and lines[end].split(",")[0].strip().isdigit() and len(lines[end].split(",")[0].strip()) == width:
        end += 1
    frame = pd.read_csv(io.StringIO("\n".join(lines[start:end])), index_col=0)
    frame.columns = [c.strip() for c in frame.columns]
    key = frame.index.astype(str).str.strip()
    if width == 4:
        frame.index = key.astype(int)
    elif width == 6:
        frame.index = pd.to_datetime(key, format="%Y%m") + pd.offsets.MonthEnd(0)
    else:
        frame.index = pd.to_datetime(key, format="%Y%m%d")
    frame = frame.astype(float)
    return frame.where(frame > -99) * scale


def french_pool() -> Pool:
    f49 = "49_Industry_Portfolios_CSV.zip"
    factors = read_block("F-F_Research_Data_Factors_CSV.zip", None, 6, 0.01)
    return Pool(
        name="美国 49 个行业",
        monthly=read_block(f49, "Average Value Weighted Returns -- Monthly", 6, 0.01),
        daily=read_block("49_Industry_Portfolios_daily_CSV.zip", "Average Value Weighted Returns -- Daily", 8, 0.01),
        market=(factors["Mkt-RF"] + factors["RF"]).rename("market"),
        factors=factors,
        extras={"beme_sum": read_block(f49, "Sum of BE / Sum of ME", 4), "beme_vw": read_block(f49, "Value-Weighted Average of BE/ME", 4),
                "firms": read_block(f49, "Number of Firms in Portfolios", 6), "size": read_block(f49, "Average Firm Size", 6)})


def a_share_pool() -> Pool:
    """项目的 A 股指数池（39 个，主题按发布日截断）。大盘用沪深300 全收益。没有三因子，也没有账面市值比和市值。"""
    levels = cm.load_panels()["A"].loc[:"2026-09-30"]
    daily = levels.pct_change(fill_method=None)
    monthly = levels.resample("ME").last().pct_change(fill_method=None)
    return Pool(name="A 股 39 个指数", monthly=monthly, daily=daily, market=monthly["csi300"].rename("market"))


# ---------- 信号 ----------

def trailing(returns: pd.DataFrame, months: int, skip: int) -> pd.DataFrame:
    """到第 m 个月月末为止，跳过最近 skip 个月，再往前 months 个月的累计对数收益。中间有缺失的不算。"""
    return np.log1p(returns).shift(skip).rolling(months, min_periods=months).sum()


def sig_mom(p: Pool, lookback: int = 12, skip: int = 1) -> pd.DataFrame:
    return trailing(p.monthly, lookback - skip, skip)


def sig_window(p: Pool, far: int = 12, near: int = 7) -> pd.DataFrame:
    """被预测月份之前第 far 到第 near 个月的累计收益（12−7：一年前到半年前）。"""
    return trailing(p.monthly, far - near + 1, near - 1)


def sig_season(p: Pool, years: int = 20, min_years: int = 5) -> pd.DataFrame:
    """下个月是几月，就取过去 years 年里同一个月份的平均收益。"""
    r = p.monthly
    lags = [r.shift(12 * k - 1) for k in range(1, years + 1)]        # 第 m 行拿到的是第 m+1−12k 个月的收益
    stack = np.stack([x.values for x in lags])
    count = np.isfinite(stack).sum(axis=0)
    mean = np.nansum(stack, axis=0) / np.maximum(count, 1)
    return pd.DataFrame(np.where(count >= min(min_years, years), mean, np.nan), r.index, r.columns)


def sig_resmom(p: Pool, window: int = 36, lookback: int = 12, skip: int = 1) -> pd.DataFrame:
    """残差强弱：最近 window 个月对大盘（有三因子就用三因子）做回归，取残差；
    跳过最近一个月的 11 个月残差之和 ÷ 这 11 个残差的标准差。"""
    r = p.monthly
    if p.factors is not None:
        f = p.factors.reindex(r.index)
        x_all = np.column_stack([np.ones(len(r)), f["Mkt-RF"].values, f["SMB"].values, f["HML"].values])
        y_all = r.sub(f["RF"], axis=0).values
    else:
        x_all = np.column_stack([np.ones(len(r)), p.market.reindex(r.index).values])
        y_all = r.values
    out = np.full(r.shape, np.nan)
    use = slice(window - lookback, window - skip)                       # 窗口里第 m−11 到第 m−1 个月
    for t in range(window - 1, len(r)):
        x, y = x_all[t - window + 1:t + 1], y_all[t - window + 1:t + 1]
        ok = np.isfinite(y).all(axis=0)
        if not np.isfinite(x).all() or not ok.any():
            continue
        beta, *_ = np.linalg.lstsq(x, y[:, ok], rcond=None)
        e = (y[:, ok] - x @ beta)[use]
        out[t, ok] = e.sum(axis=0) / e.std(axis=0, ddof=1)
    return pd.DataFrame(out, r.index, r.columns)


def month_end(frame: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    out = frame.groupby(frame.index.to_period("M")).last()
    out.index = out.index.to_timestamp("M")
    return out.reindex(months)


def sig_high(p: Pool, days: int = 252) -> pd.DataFrame | None:
    """月末的累计净值 ÷ 过去 days 个交易日（含当天）里的最高累计净值。"""
    if p.daily is None:
        return None
    level = np.exp(np.log1p(p.daily).cumsum())
    return month_end(level / level.rolling(days, min_periods=days).max(), p.monthly.index)


def sig_max(p: Pool, top: int = 1, months: int = 1, min_days: int = 15) -> pd.DataFrame | None:
    """彩票特征，取负号：最近 months 个月里最大的 top 个单日涨幅的平均，越小越好。"""
    if p.daily is None:
        return None
    groups = [(k.to_timestamp("M"), g) for k, g in p.daily.groupby(p.daily.index.to_period("M"))]
    rows = {}
    for i in range(months - 1, len(groups)):
        block = pd.concat([g for _, g in groups[i - months + 1:i + 1]])
        enough = (block.notna().sum() >= min_days * months).values
        best = np.sort(block.fillna(-np.inf).values, axis=0)[-top:].mean(axis=0)
        rows[groups[i][0]] = np.where(enough, best, np.nan)
    return -pd.DataFrame.from_dict(rows, orient="index", columns=p.daily.columns).reindex(p.monthly.index)


def sig_lowvol(p: Pool, window: int = 36) -> pd.DataFrame:
    return -p.monthly.rolling(window, min_periods=window).std()


def sig_lowbeta(p: Pool, window: int = 60) -> pd.DataFrame:
    m = p.market.reindex(p.monthly.index)
    cov = p.monthly.rolling(window, min_periods=window).cov(m)
    return -cov.div(m.rolling(window, min_periods=window).var(), axis=0)


def annual_to_month_end(table: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """French 的年度表：第 y 年那一行在第 y 年 6 月末组合重排时才用得上，一直用到第 y+1 年 5 月末。"""
    year = np.where(months.month >= 6, months.year, months.year - 1)
    return pd.DataFrame(table.reindex(year).values, months, table.columns)


def sig_value(p: Pool, table: str = "beme_sum") -> pd.DataFrame | None:
    if table not in p.extras:
        return None
    raw = annual_to_month_end(p.extras[table], p.monthly.index)
    return np.log(raw.where(raw > 0)).reindex(columns=p.monthly.columns)


def sig_size(p: Pool, per_firm: bool = False) -> pd.DataFrame | None:
    """行业越小越好：负的行业总市值（公司数 × 平均市值）的对数；per_firm 只看平均一家公司多大。"""
    if "size" not in p.extras:
        return None
    size = p.extras["size"].reindex(p.monthly.index)
    cap = size if per_firm else size * p.extras["firms"].reindex(p.monthly.index)
    return -np.log(cap.where(cap > 0)).reindex(columns=p.monthly.columns)


@dataclass(frozen=True)
class Spec:
    key: str
    name: str
    signal: Callable
    default: dict
    variants: tuple                      # 每个是（说明，参数）
    source: str
    mechanism: str


SPECS = (
    Spec("MOM", "12−1 强弱", sig_mom, {"lookback": 12, "skip": 1},
         (("6−1", {"lookback": 6, "skip": 1}), ("24−1", {"lookback": 24, "skip": 1})),
         "Jegadeesh、Titman 1993；Moskowitz、Grinblatt 1999", "行业层面的消息被慢慢消化"),
    Spec("SEAS", "同月季节性", sig_season, {"years": 20},
         (("10 年", {"years": 10}), ("40 年", {"years": 40})),
         "Heston、Sadka 2008；Keloharju、Linnainmaa、Nyberg 2016", "资金和业务按日历重复"),
    Spec("RESMOM", "残差强弱", sig_resmom, {"window": 36},
         (("回归 18 个月", {"window": 18}), ("回归 72 个月", {"window": 72})),
         "Blitz、Huij、Martens 2011", "扣掉跟大盘走的部分，剩下的是行业自己的消息"),
    Spec("HIGH52", "离一年高点多近", sig_high, {"days": 252},
         (("半年高点", {"days": 126}), ("两年高点", {"days": 504})),
         "George、Hwang 2004", "投资者拿一年高点当锚，接近高点时对好消息反应不足"),
    Spec("MOM12_7", "12−7：一年前到半年前", sig_window, {"far": 12, "near": 7},
         (("12−6", {"far": 12, "near": 6}), ("12−8", {"far": 12, "near": 8})),
         "Novy-Marx 2012", "中期的信息反应得最慢"),
    Spec("MOM6_2", "6−2：半年前到上上个月（12−7 的另一半，只作对照）", sig_window, {"far": 6, "near": 2},
         (), "Novy-Marx 2012", "对照"),
    Spec("VALUE", "行业估值（账面市值比）", sig_value, {"table": "beme_sum"},
         (("市值加权平均的账面市值比", {"table": "beme_vw"}),),
         "Fama、French 1992；Asness、Moskowitz、Pedersen 2013", "便宜的行业补涨"),
    Spec("LOWVOL", "低波动", sig_lowvol, {"window": 36},
         (("18 个月", {"window": 18}), ("72 个月", {"window": 72})),
         "Blitz、van Vliet 2007", "高波动的东西被追捧、定价偏高"),
    Spec("LOWBETA", "低贝塔", sig_lowbeta, {"window": 60},
         (("30 个月", {"window": 30}), ("120 个月", {"window": 120})),
         "Frazzini、Pedersen 2014", "不能加杠杆的资金去买高贝塔"),
    Spec("MAX", "彩票特征（上个月最大单日涨幅，取负）", sig_max, {"top": 1, "months": 1},
         (("最大 5 天的平均", {"top": 5, "months": 1}), ("最近 2 个月", {"top": 1, "months": 2})),
         "Bali、Cakici、Whitelaw 2011", "刚暴涨过的东西被当彩票买"),
    Spec("SIZE", "小行业", sig_size, {"per_firm": False},
         (("只看平均一家公司多大", {"per_firm": True}),),
         "Banz 1981", "小的东西关注少、流动性差，要补偿"),
)
SPEC = {s.key: s for s in SPECS}
REPORT_ONLY = ("MOM6_2",)


# ---------- 量什么 ----------

def ranks(frame: pd.DataFrame, mask: pd.DataFrame) -> np.ndarray:
    return frame.where(mask).rank(axis=1).values


def row_corr(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """逐行的皮尔逊相关，空值不参加。"""
    with warnings.catch_warnings(), np.errstate(invalid="ignore", divide="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)                  # 整行都是空的月份
        a = a - np.nanmean(a, axis=1, keepdims=True)
        b = b - np.nanmean(b, axis=1, keepdims=True)
        den = np.sqrt(np.nansum(a * a, axis=1) * np.nansum(b * b, axis=1))
        return np.nansum(a * b, axis=1) / den


def ic_series(signal: pd.DataFrame, returns: pd.DataFrame, horizon: int = 1, min_names: int = 20) -> pd.Series:
    """每个月的准确度：信号的名次和第 horizon 个月以后那个月收益的名次的相关。按被预测的月份标日期。"""
    signal = signal.reindex(index=returns.index, columns=returns.columns)
    fwd = returns.shift(-horizon)
    mask = signal.notna() & fwd.notna()
    ic = pd.Series(row_corr(ranks(signal, mask), ranks(fwd, mask)), returns.index)
    ic[mask.sum(axis=1) < min_names] = np.nan
    ic.index = ic.index + pd.offsets.MonthEnd(horizon)
    return ic.dropna()


def stat(x: pd.Series) -> dict:
    x = x.dropna()
    if len(x) < 24:
        return {"月数": int(len(x))}
    return {"月数": int(len(x)), "准确度": round(float(x.mean()), 4), "t": round(float(x.mean() / x.std(ddof=1) * len(x) ** .5), 2),
            "为正的月份%": round(float((x > 0).mean() * 100), 1)}


def window(x: pd.Series, span: tuple) -> pd.Series:
    return x.loc[span[0]:span[1]]


def residual_ic(signal: pd.DataFrame, base: pd.DataFrame, returns: pd.DataFrame, min_names: int) -> pd.Series:
    """把信号的名次里能被 12−1 的名次解释的部分去掉，剩下的部分和下个月收益名次的相关。"""
    signal, base = (x.reindex(index=returns.index, columns=returns.columns) for x in (signal, base))
    fwd = returns.shift(-1)
    mask = signal.notna() & base.notna() & fwd.notna()
    s, b, f = ranks(signal, mask), ranks(base, mask), ranks(fwd, mask)
    with warnings.catch_warnings(), np.errstate(invalid="ignore", divide="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        sc, bc = s - np.nanmean(s, axis=1, keepdims=True), b - np.nanmean(b, axis=1, keepdims=True)
        slope = np.nansum(sc * bc, axis=1) / np.nansum(bc * bc, axis=1)
    ic = pd.Series(row_corr(sc - slope[:, None] * bc, f), returns.index)
    ic[mask.sum(axis=1) < min_names] = np.nan
    ic.index = ic.index + pd.offsets.MonthEnd(1)
    return ic.dropna()


def signal_corr(signal: pd.DataFrame, base: pd.DataFrame, min_names: int) -> pd.Series:
    signal, base = signal.align(base, join="inner")
    mask = signal.notna() & base.notna()
    c = pd.Series(row_corr(ranks(signal, mask), ranks(base, mask)), signal.index)
    c[mask.sum(axis=1) < min_names] = np.nan
    return c.dropna()


def top_third(signal: pd.DataFrame, returns: pd.DataFrame, min_names: int) -> dict:
    """靠近赢家：信号最强的三分之一里，有多少落在下个月事后最强的三分之一；这三分之一比平均每月多多少；每月换掉多少。
    “比平均多多少”只用来算成本占毛收益的比例，不是验收标准。"""
    signal = signal.reindex(index=returns.index, columns=returns.columns)
    fwd = returns.shift(-1)
    mask = signal.notna() & fwd.notna()
    n = mask.sum(axis=1)
    k = (n // 3).where(n >= min_names)
    rs = signal.where(mask).rank(axis=1, ascending=False, method="first")
    rf = fwd.where(mask).rank(axis=1, ascending=False, method="first")
    picked, winner = rs.le(k, axis=0) & mask, rf.le(k, axis=0) & mask
    valid = k.notna()
    hit = ((picked & winner).sum(axis=1) / k)[valid]
    spread = (fwd.where(picked).mean(axis=1) - fwd.where(mask).mean(axis=1))[valid]
    held = picked[valid.values]
    stay = (held & held.shift(1, fill_value=False)).sum(axis=1) / held.sum(axis=1)
    turn = (1 - stay).iloc[1:]
    hit.index = spread.index = hit.index + pd.offsets.MonthEnd(1)
    turn.index = turn.index + pd.offsets.MonthEnd(1)
    return {"hit": hit, "random": (k / n)[valid].set_axis(hit.index), "spread": spread, "turn": turn}


def bits(signal: pd.DataFrame, returns: pd.DataFrame, span: tuple, min_names: int) -> float:
    """信号分三档、下个月收益分三档，两者的互信息（毫比特）。判断在不在最强三分之一需要约 918 毫比特。"""
    signal = signal.reindex(index=returns.index, columns=returns.columns)
    fwd = returns.shift(-1)
    mask = signal.notna() & fwd.notna()
    keep = (mask.sum(axis=1) >= min_names).values
    months = signal.index + pd.offsets.MonthEnd(1)
    keep = keep & np.asarray((months >= pd.Timestamp(span[0])) & (months <= pd.Timestamp(span[1]) + pd.offsets.MonthEnd(0)))
    n = mask.sum(axis=1).values[:, None]
    tercile = lambda f: np.ceil(f.where(mask).rank(axis=1).values / n * 3)  # noqa: E731
    a, b = tercile(signal)[keep], tercile(fwd)[keep]
    ok = np.isfinite(a) & np.isfinite(b)
    joint = np.histogram2d(a[ok], b[ok], bins=[[.5, 1.5, 2.5, 3.5]] * 2)[0]
    p = joint / joint.sum()
    outer = p.sum(axis=1, keepdims=True) * p.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        return round(float(np.nansum(np.where(p > 0, p * np.log2(p / outer), 0.0)) * 1000), 2)


def card(spec: Spec, pool: Pool, other: Pool | None, base_signal: pd.DataFrame | None = None,
         other_base: pd.DataFrame | None = None, w: Windows = FRENCH) -> dict:
    """一张因子卡。base_signal 是同一个池子上 12−1 的信号，用来量独立性。w 是这个池子的窗口。"""
    names = MIN_NAMES.get(pool.name, 8)
    r = pool.monthly
    signal = spec.signal(pool, **spec.default)
    ic = ic_series(signal, r, 1, names)
    main = window(ic, w.main)
    out = {"名称": spec.name, "文献": spec.source, "机制": spec.mechanism, "默认参数": spec.default,
           "准确度": stat(main), "分段": {k: stat(window(ic, v)) for k, v in w.segments.items()},
           w.holdout_label: stat(window(ic, w.holdout))}
    out["参数对照"] = {label: stat(window(ic_series(spec.signal(pool, **params), r, 1, names), w.main)) for label, params in spec.variants}
    out["衰减（隔几个月以后的那个月）"] = {f"{h} 个月": stat(window(ic_series(signal, r, h, names), w.main)).get("准确度") for h in HORIZONS}
    tt = top_third(signal, r, names)
    spread, turn = window(tt["spread"], w.main), window(tt["turn"], w.main)
    gross, cost = float(spread.mean() * 12 * 100), float(turn.mean() * 2 * w.cost * 12 * 100)
    out["靠近赢家"] = {"最强三分之一落在事后最强三分之一里%": round(float(window(tt["hit"], w.main).mean() * 100), 1),
                   "随机时%": round(float(window(tt["random"], w.main).mean() * 100), 1),
                   "最强三分之一比平均每年多（毛，点）": round(gross, 2), "每月换掉%": round(float(turn.mean() * 100), 1),
                   f"按单边 {w.cost * 100:g}% 每年成本（点）": round(cost, 2)}
    if w is not FRENCH:
        weak = window(top_third(-signal, r, names)["spread"], w.main)
        out["靠近赢家"] |= {"最强三分之一比平均多_t": round(float(spread.mean() / spread.std(ddof=1) * len(spread) ** .5), 2),
                        "最弱三分之一比平均每年少（点）": round(float(weak.mean() * 1200), 2),
                        "留出段_最强三分之一比平均每年多（点）": round(float(window(tt["spread"], w.holdout).mean() * 1200), 2)}
    out["信息量（毫比特）"] = bits(signal, r, w.main, names)
    if base_signal is not None and spec.key != BASE:
        out["和 12−1"] = {"信号名次的相关": round(float(window(signal_corr(signal, base_signal, names), w.main).mean()), 2),
                         "扣掉 12−1 以后": stat(window(residual_ic(signal, base_signal, r, names), w.main))}
    if other is not None:
        other_signal = spec.signal(other, **spec.default)
        if other_signal is None:
            out["别的市场（A 股 39 个指数，2006–2026）"] = "没有数据"
        else:
            o_names = MIN_NAMES.get(other.name, 8)
            o = {"准确度": stat(window(ic_series(other_signal, other.monthly, 1, o_names), OTHER))}
            if other_base is not None and spec.key != BASE:
                o["扣掉 12−1 以后"] = stat(window(residual_ic(other_signal, other_base, other.monthly, o_names), OTHER))
            out["别的市场（A 股 39 个指数，2006–2026）"] = o
    out["验收"] = verdict(spec, out, gross, cost)
    return out


def verdict(spec: Spec, c: dict, gross: float, cost: float) -> dict:
    main_ic, t = c["准确度"].get("准确度", 0.0), c["准确度"].get("t", 0.0)
    seg = [v.get("准确度") for v in c["分段"].values()]
    var = [v.get("准确度") for v in c["参数对照"].values()]
    family = [main_ic] + [v for v in var if v is not None]
    gates = {"准确度 t ≥ 3": bool(t >= T_PASS),
             "三段方向都为正": bool(all(v is not None and v > 0 for v in seg)),
             "参数高原（都为正，最差不低于最好的一半）": bool(all(v > 0 for v in family) and min(family) >= 0.5 * max(family)) if spec.variants else None,
             "成本不超过毛收益的一半": bool(gross > 0 and cost <= 0.5 * gross)}
    other = c.get("别的市场（A 股 39 个指数，2006–2026）")
    gates["别的市场方向相同"] = None if not isinstance(other, dict) else bool(other["准确度"].get("准确度", 0.0) > 0)
    if "和 12−1" in c:
        rel = c["和 12−1"]
        gates["独立（和 12−1 的相关低于 0.5，或扣掉以后 t ≥ 2）"] = bool(rel["信号名次的相关"] < 0.5 or rel["扣掉 12−1 以后"].get("t", 0.0) >= 2)
    core = ("准确度 t ≥ 3", "三段方向都为正", "参数高原（都为正，最差不低于最好的一半）", "成本不超过毛收益的一半", "别的市场方向相同")
    passed = all(gates[g] is not False for g in core)
    independent = gates.get("独立（和 12−1 的相关低于 0.5，或扣掉以后 t ≥ 2）", True)
    label = "只作对照" if spec.key in REPORT_ONLY else ("不过关" if not passed else ("过关" if independent else "过关，但和 12−1 是同一族"))
    return {"各条": gates, "结论": label}


# ---------- 仓位规则（不是横截面信号，另一套标准） ----------

def momentum_spread(pool: Pool, names: int) -> tuple[pd.Series, pd.Series | None]:
    """12−1 最强三分之一比全部候选平均多多少：月度的（按被预测的月份标日期），以及日度的。"""
    signal = sig_mom(pool)
    tt = top_third(signal, pool.monthly, names)
    daily = None
    if pool.daily is not None:
        mask = signal.notna()
        n = mask.sum(axis=1)
        k = (n // 3).where(n >= names)
        picked = signal.rank(axis=1, ascending=False, method="first").le(k, axis=0) & mask
        held = picked.shift(1)                                           # 第 m 个月月末选的，第 m+1 个月持有
        held.index = held.index.to_period("M")
        member = held.reindex(pool.daily.index.to_period("M")).set_axis(pool.daily.index).fillna(False).astype(bool)
        d = pool.daily
        daily = (d.where(member).mean(axis=1) - d.mean(axis=1)).dropna()
    return tt["spread"], daily


def scale_rule(state: pd.Series) -> pd.Series:
    """读数高于自己以往的中位数时，主动仓位按“中位数 ÷ 读数”缩小；不放大。中位数只用当时以前的读数。"""
    median = state.expanding(min_periods=60).median()
    return (median / state).clip(upper=1.0)


def state_card(name: str, source: str, mechanism: str, state: pd.Series, spread: pd.Series) -> dict:
    """state 的第 m 行是第 m 个月月末的读数；spread 按被预测的月份标日期。"""
    s = state.copy()
    s.index = s.index + pd.offsets.MonthEnd(1)
    weight = scale_rule(state)
    weight.index = weight.index + pd.offsets.MonthEnd(1)
    frame = pd.DataFrame({"spread": spread, "state": s, "w": weight}).dropna()
    before = frame.state.expanding(min_periods=60).median().shift(1)      # 只用以前的读数定“高”还是“低”
    frame = frame[before.notna()].assign(high=lambda f: f.state > before[before.notna()])
    ir = lambda x: float(x.mean() / x.std(ddof=1) * 12 ** .5) if len(x) > 24 and x.std() > 0 else np.nan  # noqa: E731
    out = {"名称": name, "文献": source, "机制": mechanism}
    seg_ok = []
    for label, span in {"1927–2015": MAIN, **SEGMENTS}.items():
        x = frame.loc[span[0]:span[1]]
        if len(x) < 36:
            out[label] = {"月数": int(len(x))}
            continue
        hi, lo = x.spread[x.high], x.spread[~x.high]
        t = (hi.mean() - lo.mean()) / (hi.var(ddof=1) / len(hi) + lo.var(ddof=1) / len(lo)) ** .5 if len(hi) > 12 and len(lo) > 12 else np.nan
        scaled = x.spread * x.w
        row = {"月数": int(len(x)), "读数高的月份_下月平均多%": round(float(hi.mean() * 100), 3), "读数低的月份_下月平均多%": round(float(lo.mean() * 100), 3),
               "高减低的 t": round(float(t), 2), "不缩_每担 1 点偏离多赚": round(ir(x.spread), 2), "缩了_每担 1 点偏离多赚": round(ir(scaled), 2),
               "平均主动仓位%": round(float(x.w.mean() * 100)),
               "最差的一年_不缩（点）": round(float(x.spread.groupby(x.index.year).sum().min() * 100), 1),
               "最差的一年_缩了（点）": round(float(scaled.groupby(scaled.index.year).sum().min() * 100), 1)}
        out[label] = row
        if label != "1927–2015":
            seg_ok.append(row["缩了_每担 1 点偏离多赚"] > row["不缩_每担 1 点偏离多赚"])
    full = out["1927–2015"]
    gates = {"读数高的月份之后明显更差（高减低的 t ≤ −3）": bool(full.get("高减低的 t", 0.0) <= -T_PASS),
             "三段里缩了都不比不缩差": bool(seg_ok and all(seg_ok))}
    out["验收"] = {"各条": gates, "结论": "过关" if all(gates.values()) else ("只改善风险，不算过关" if seg_ok and all(seg_ok) else "不过关")}
    return out


def state_cards(pool: Pool) -> dict:
    names = MIN_NAMES.get(pool.name, 8)
    spread, daily = momentum_spread(pool, names)
    months = pool.monthly.index
    realized = daily.rolling(126, min_periods=126).std()
    vol = realized.groupby(realized.index.to_period("M")).last()
    vol.index = vol.index.to_timestamp("M")
    dispersion = pool.monthly.where(pool.monthly.notna().sum(axis=1) >= names).std(axis=1, ddof=1).rolling(3, min_periods=3).mean()
    return {
        "VOLSCALE": state_card("按 12−1 自己近半年的波动缩仓位", "Barroso、Santa-Clara 2015；Daniel、Moskowitz 2016",
                               "强弱失灵之前，它自己的波动先放大", vol.reindex(months).dropna(), spread),
        "DISPERSION": state_card("候选之间差别很大时缩仓位", "Stivers、Sun 2010",
                                 "离散度高的时候强弱的回报反而低", dispersion.dropna(), spread),
    }


# ---------- 合成 ----------

def composite(pool: Pool, keys: list[str], specs: dict | None = None) -> pd.DataFrame:
    """几个因子的名次百分位等权相加。某个因子在某个行业上没有读数时，这个行业当月不参加合成。"""
    specs = specs or SPEC
    pct = [specs[k].signal(pool, **specs[k].default).reindex(index=pool.monthly.index, columns=pool.monthly.columns).rank(axis=1, pct=True)
           for k in keys]
    total = sum(pct)
    return total / len(keys)


def composite_card(pool: Pool, keys: list[str], w: Windows = FRENCH, specs: dict | None = None) -> dict:
    names = MIN_NAMES.get(pool.name, 8)
    r = pool.monthly
    base = ic_series(sig_mom(pool), r, 1, names)
    score = composite(pool, keys, specs)
    comp = ic_series(score, r, 1, names)
    both = pd.concat([comp.rename("c"), base.rename("b")], axis=1, sort=True).dropna()
    diff = both.c - both.b
    out = {"成员": keys}
    spans = {"1927–2015": MAIN, **SEGMENTS, "留出段 2016-01 → 2026-10": HOLDOUT} if w is FRENCH else \
        {"验收窗口": w.main, **w.segments, "留出段": w.holdout}
    for label, span in spans.items():
        d = window(diff, span)
        out[label] = {"合成": stat(window(both.c, span)), "只用 12−1（同样的月份）": stat(window(both.b, span)),
                      "合成减 12−1 的 t": round(float(d.mean() / d.std(ddof=1) * len(d) ** .5), 2) if len(d) > 24 and d.std() > 0 else None}
    tt = top_third(score, r, names)
    gross, turn = float(window(tt["spread"], w.main).mean() * 1200), float(window(tt["turn"], w.main).mean())
    out["靠近赢家（1927–2015）" if w is FRENCH else "靠近赢家（验收窗口）"] = {
        "最强三分之一落在事后最强三分之一里%": round(float(window(tt["hit"], w.main).mean() * 100), 1),
                             "最强三分之一比平均每年多（毛，点）": round(gross, 2), "每月换掉%": round(turn * 100, 1),
                             "每年成本（点）_单边 0.2%": round(turn * 2 * COST * 1200, 2), "每年成本（点）_单边 0.05%": round(turn * 2 * cm.COST * 1200, 2)}
    out["最强三分之一比平均每年多（毛，点）_分段"] = {
        label: round(float(window(tt["spread"], span).mean() * 1200), 2)
        for label, span in ({**SEGMENTS, "留出段 2016-01 → 2026-10": HOLDOUT} if w is FRENCH else {**w.segments, "留出段": w.holdout}).items()}
    weak = top_third(-score, r, names)
    out["最弱三分之一比平均每年少（点，1927–2015）" if w is FRENCH else "最弱三分之一比平均每年少（点，验收窗口）"] = \
        round(float(window(weak["spread"], w.main).mean() * 1200), 2)
    return out


SUPPLEMENT = (["MOM"], ["MOM", "SEAS"], ["MOM", "HIGH52"], ["MOM", "SEAS", "HIGH52"])


def supplement(pool: Pool) -> dict:
    """登记里没有、第一次运行的结果出来以后加的：SEAS、HIGH52 的信息标准都过了，只有“成本”一条按单边 0.2% 不过。
    这里量把它们和 12−1 等权合起来以后的准确度、换手和成本。只是三种固定的等权组合，没有挑权重。不改登记的结论。"""
    return {" + ".join(keys): composite_card(pool, keys) for keys in SUPPLEMENT}


# ---------- 运行 ----------

def main(mode: str = "all") -> None:
    pool = french_pool()
    if mode == "supplement":
        path = cm.OUT / "factor-cards.json"
        res = json.loads(path.read_text(encoding="utf-8"))
        res["补充（登记里没有，结果出来以后加的）：和 12−1 等权合成"] = extra = supplement(pool)
        rows = []
        for name, c in extra.items():
            near = c["靠近赢家（1927–2015）"]
            rows.append({"合成": name, "准确度": c["1927–2015"]["合成"]["准确度"], "t": c["1927–2015"]["合成"]["t"],
                         "比12−1多的t": c["1927–2015"]["合成减 12−1 的 t"],
                         "三段": " / ".join(str(c[k]["合成"]["准确度"]) for k in SEGMENTS),
                         "留出段": c["留出段 2016-01 → 2026-10"]["合成"]["准确度"], "留出段t": c["留出段 2016-01 → 2026-10"]["合成"]["t"],
                         "命中%": near["最强三分之一落在事后最强三分之一里%"], "毛": near["最强三分之一比平均每年多（毛，点）"],
                         "换手%": near["每月换掉%"], "成本0.2%": near["每年成本（点）_单边 0.2%"], "成本0.05%": near["每年成本（点）_单边 0.05%"],
                         "最弱": c["最弱三分之一比平均每年少（点，1927–2015）"],
                         "毛_分段": " / ".join(str(v) for v in c["最强三分之一比平均每年多（毛，点）_分段"].values())})
        pd.set_option("display.width", 260)
        print(pd.DataFrame(rows).to_string(index=False))
        path.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return
    if mode == "baseline":
        c = card(SPEC[BASE], pool, None)
        print(json.dumps({k: c[k] for k in ("准确度", "分段", "参数对照")}, ensure_ascii=False, indent=1))
        full = ic_series(sig_mom(pool), pool.monthly, 1, MIN_NAMES[pool.name])
        print("全部月份（和 results/v6-preflight/french-ic.csv 的“全样本”对）：", stat(full))
        return
    other = a_share_pool()
    base_signal, other_base = sig_mom(pool), sig_mom(other)
    res = {"说明": "D60 登记的因子卡。验收窗口 1927-07 → 2015-12，美国 49 个行业，月度。准确度 = 信号名次和下个月收益名次的相关。",
           "因子卡": {s.key: card(s, pool, other, base_signal, other_base) for s in SPECS},
           "仓位规则": state_cards(pool)}
    passed = [k for k, c in res["因子卡"].items() if c["验收"]["结论"] == "过关"]
    family = [k for k, c in res["因子卡"].items() if c["验收"]["结论"] == "过关，但和 12−1 是同一族"]
    res["过关"] = {"独立的": passed, "同一族的": family}
    members = [BASE] + [k for k in passed if k != BASE]
    if len(members) > 1:
        res["合成（12−1 加上过关的独立因子，等权）"] = composite_card(pool, members)
    rows = []
    for k, c in res["因子卡"].items():
        other_ic = c.get("别的市场（A 股 39 个指数，2006–2026）")
        rows.append({"因子": k, "准确度": c["准确度"].get("准确度"), "t": c["准确度"].get("t"),
                     "三段": " / ".join(str(v.get("准确度")) for v in c["分段"].values()),
                     "参数对照": " / ".join(str(v.get("准确度")) for v in c["参数对照"].values()),
                     "和12−1相关": c.get("和 12−1", {}).get("信号名次的相关"), "扣掉后t": c.get("和 12−1", {}).get("扣掉 12−1 以后", {}).get("t"),
                     "A股": other_ic["准确度"].get("准确度") if isinstance(other_ic, dict) else None,
                     "留出段": c["留出段 2016-01 → 2026-10（没有参加验收）"].get("准确度"),
                     "留出段t": c["留出段 2016-01 → 2026-10（没有参加验收）"].get("t"), "结论": c["验收"]["结论"]})
    pd.set_option("display.width", 260)
    print(pd.DataFrame(rows).to_string(index=False))
    for k, c in res["仓位规则"].items():
        print(f"\n=== {k} {c['名称']}：{c['验收']['结论']}")
        print(pd.DataFrame({s: c[s] for s in ("1927–2015", *SEGMENTS)}).T.to_string())
    for k in ("过关", "合成（12−1 加上过关的独立因子，等权）"):
        if k in res:
            print(f"\n=== {k}\n" + json.dumps(res[k], ensure_ascii=False, indent=1))
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "factor-cards.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
