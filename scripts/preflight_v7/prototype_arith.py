"""V7 原型用的算术（不是回测，不产生任何策略收益）。

两件事：
1. 描述每个候选池“有多少可挑”：每月候选之间涨跌的离散度、相互独立的押注大约有几个。
2. 把“准确度”换算成 Owner 能读的量：准确度是 ρ 时，挑中的有多大比例落在事后的赢家里，每年大约多几点。
   这一部分是纯概率模拟，不读行情。

用法：python scripts/preflight_v7/prototype_arith.py     输出 results/v7-preflight/prototype-arith.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import industry as ind  # noqa: E402
import sixth as sx  # noqa: E402

SEED = 20261214
DRAWS = 200_000


def monthly(levels: pd.DataFrame) -> pd.DataFrame:
    return levels.resample("ME").last().pct_change(fill_method=None)


def pool_stats(returns: pd.DataFrame, min_names: int = 5) -> dict:
    """returns：月收益，行是月份。离散度 = 每月候选之间收益的标准差的中位数；
    独立押注数 = 减掉当月平均以后，相关矩阵特征值的 (Σλ)² ÷ Σλ²。"""
    r = returns.dropna(axis=1, thresh=24)
    r = r[r.notna().sum(axis=1) >= min_names]
    if len(r) < 24 or r.shape[1] < min_names:
        return {}
    spread = r.std(axis=1, ddof=1)
    rel = r.sub(r.mean(axis=1), axis=0)
    full = rel.dropna(axis=1, thresh=int(0.8 * len(rel))).fillna(0.0)
    eig = np.linalg.eigvalsh(np.corrcoef(full.values.T))
    eig = eig[eig > 1e-9]
    return {"月数": int(len(r)), "候选个数（月均）": round(float(r.notna().sum(axis=1).mean()), 1),
            "每月离散度%（中位）": round(float(spread.median() * 100), 2),
            "相互独立的押注（约）": round(float(eig.sum() ** 2 / (eig ** 2).sum()), 1)}


def pools() -> dict:
    french = ind.load()
    panels = cm.load_panels()
    m = sx.build_market(panels)
    us_index = monthly(m.signal[sx.us_cols(m)])
    a_index = monthly(panels["A"])
    us_funds = sorted({c for c in m.carrier[sx.us_cols(m)].stack().unique() if isinstance(c, str)})
    fund_r = monthly(m.close[us_funds].where(m.close[us_funds].notna()))
    out = {
        "美国 10 个行业（French）1927–2015": pool_stats(french["ind10"].loc["1927-07":"2015-12"]),
        "美国 49 个行业（French）1927–2015": pool_stats(french["ind49"].loc["1927-07":"2015-12"]),
        "美国 49 个行业（French）2000–2015": pool_stats(french["ind49"].loc["2000-01":"2015-12"]),
        "美股族 21 个指数 2016–2026": pool_stats(us_index.loc["2016":]),
        "A 股 39 个主题和宽基指数 2016–2026": pool_stats(a_index.loc["2016":]),
        "A 股 39 个主题和宽基指数 2006–2015": pool_stats(a_index.loc["2006":"2015"]),
    }
    buyable = m.carrier[sx.us_cols(m)].map(lambda x: isinstance(x, str)).sum(axis=1)
    out["买得到的美股族基金个数（年均）"] = {int(y): round(float(v), 1) for y, v in buyable.loc["2016":].groupby(buyable.loc["2016":].index.year).mean().items()}
    for label, (a, b) in {"2016–2019": ("2016", "2019"), "2020–2023": ("2020", "2023"), "2024–2026": ("2024", "2026")}.items():
        seg = fund_r.loc[a:b]
        live = seg.loc[:, seg.notna().sum() >= 0.8 * len(seg)]
        out[f"买得到的美股族基金 {label}"] = pool_stats(live, min_names=2) if live.shape[1] >= 2 else {"候选个数（月均）": int(live.shape[1])}
    return out


def hit_table(rng) -> list[dict]:
    """准确度 ρ（信号名次和下期收益名次的相关）换算成命中率。信号和收益按二元正态生成。"""
    rows = []
    for n, k, winners in ((15, 5, 5), (15, 1, 5), (49, 16, 16), (10, 3, 3)):
        for rho in (0.0, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20):
            draws = DRAWS // n
            s = rng.standard_normal((draws, n))
            f = rho * s + (1 - rho ** 2) ** .5 * rng.standard_normal((draws, n))
            picked = np.argsort(-s, axis=1)[:, :k]
            rank_f = (-f).argsort(axis=1).argsort(axis=1)                       # 0 = 事后最好
            hits = np.take_along_axis(rank_f, picked, axis=1) < winners
            z = np.take_along_axis(f, picked, axis=1).mean()
            rows.append({"候选": n, "挑几个": k, "事后前几名算赢家": winners, "准确度": rho,
                         "挑中的落在赢家里%": round(float(hits.mean() * 100), 1), "随机时%": round(100 * winners / n, 1),
                         "领先倍数": round(float(z), 3)})        # 挑中的平均领先，单位是“每月离散度的倍数”
    return rows


def main() -> None:
    rng = np.random.default_rng(SEED)
    res = {"说明": "描述统计和概率模拟。没有任何策略收益。", "候选池": pools(), "准确度换算": hit_table(rng)}
    table = pd.DataFrame(res["准确度换算"])
    gains = []
    for pool, spread in (("美国 10 个行业", res["候选池"]["美国 10 个行业（French）1927–2015"]["每月离散度%（中位）"]),
                         ("美国 49 个行业", res["候选池"]["美国 49 个行业（French）1927–2015"]["每月离散度%（中位）"]),
                         ("美股族 21 个指数", res["候选池"]["美股族 21 个指数 2016–2026"]["每月离散度%（中位）"])):
        n = {"美国 10 个行业": 10, "美国 49 个行业": 49, "美股族 21 个指数": 15}[pool]
        sub = table[(table["候选"] == n) & (table["挑几个"] > 1)]
        for row in sub.itertuples():
            gains.append({"池子": pool, "每月离散度%": spread, "准确度": row.准确度,
                          "每年比平均拿着全部候选多（毛，点）": round(row.领先倍数 * spread * 12, 2)})
    res["准确度换算成每年多几点"] = gains
    for k, v in res["候选池"].items():
        print(k, json.dumps(v, ensure_ascii=False))
    print(table.to_string(index=False))
    print(pd.DataFrame(gains).to_string(index=False))
    cm.OUT.mkdir(parents=True, exist_ok=True)
    (cm.OUT / "prototype-arith.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    main()
