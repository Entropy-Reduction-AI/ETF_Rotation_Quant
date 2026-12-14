"""A 股候选在 D53 两个版本里起了什么作用：把已经跑过的结果逐年拆开。
规则是 D53 登记的原样（scripts/preflight_v7/anchor.py），这里不改规则、不加新的试验，只换一种看法。

两段数据口径不同：2006–2015 是指数池（当年大多买不到，只作一致性检查），2016–2026 是可交易池。
B 版成交按市场拆的那一张是近似：每笔成交的收益减同期底座的收益，乘以它在卫星里的权重，记在卖出那一年，没有扣成本。

用法：python scripts/preflight_v7/a_share_role.py     输出 results/v7-preflight/a-share-role.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor as an  # noqa: E402
import anchor_run as ar  # noqa: E402
import common as cm  # noqa: E402

BIG_YEARS = (2006, 2007, 2015)       # 事后分的组：B 版比全拿美股多 10 点以上的三年。只用来描述，不是规则
pd.set_option("display.width", 250)


def one_period(m: an.Market, start: str) -> dict:
    base = m.close[an.BASE].pct_change().loc[start:].iloc[1:]
    ra = ar.a_ret(m, start)
    rb, _, trades = an.run_b(m, start)
    return {"base": base, "A": ra, "B": rb.iloc[1:], "trades": trades, "market": m}


def by_market(period: dict) -> pd.DataFrame:
    """B 版卫星的成交按 A 股候选、美股候选拆开（近似，点）。"""
    m, t = period["market"], period["trades"].copy()
    t["entry"], t["exit"] = pd.to_datetime(t.entry), pd.to_datetime(t.exit)
    opens = m.open[an.BASE]
    t["base_ret"] = opens.reindex(t.exit).values / opens.reindex(t.entry).values - 1
    t["points"] = an.SATELLITE_B * t.w * (t.ret - t.base_ret) * 100 / t.offset.nunique()
    t["market"] = np.where(t.cand.isin(set(m.us)), "美股候选", "A股候选")
    return t.assign(year=t.exit.dt.year)


def profile(trades: pd.DataFrame) -> dict:
    win = trades.ret > 0
    gains = trades.ret[win]
    return {"笔数（5 个换仓日合计）": int(len(trades)), "赚钱的笔%": round(100 * float(win.mean()), 1),
            "赚的平均%": round(100 * float(gains.mean()), 1), "亏的平均%": round(100 * float(trades.ret[~win].mean()), 1),
            "最好 5% 的笔占毛利%": round(100 * float(gains.nlargest(max(1, len(trades) // 20)).sum() / gains.sum()))}


def main() -> None:
    panels, lines = cm.load_panels(), cm.load_lines()
    early = one_period(an.index_market(panels, lines), ar.DESIGN_SIGNAL)
    late = one_period(an.tradable_market(panels), ar.FIRST_SIGNAL)
    chain = {k: pd.concat([early[k], late[k]]) for k in ("base", "A", "B")}
    res = {"说明": "D53 的规则原样。2006–2015 指数池（只作一致性检查），2016–2026 可交易池。两段都是看过的数据。",
           "核对_和 D53 记录一致": {"2016 年起 A、B、全拿美股年化%": [round(cm.ann(late[k]), 2) for k in ("A", "B", "base")],
                              "2006–2015 A、B 每年多%": [round(cm.ann(early[k]) - cm.ann(early["base"]), 2) for k in ("A", "B")]}}

    yearly = pd.DataFrame({k: cm.yearly(v) for k, v in chain.items()}) * 100
    csi300 = cm.yearly(lines["沪深300全收益"]) * 100
    table = pd.DataFrame({"沪深300全收益": csi300, "全拿美股": yearly["base"], "A 比它多": yearly["A"] - yearly["base"],
                          "B 比它多": yearly["B"] - yearly["base"]}).round(1)
    table.index = table.index.astype(int)
    res["逐年（点）"] = {int(y): row.to_dict() for y, row in table.iterrows()}

    segments = {"2006–2007": ("2006", "2007"), "2008–2015": ("2008", "2015"), "2016–2026": ("2016", "2026"),
                "2008–2026": ("2008", "2026"), "2006–2026": ("2006", "2026")}
    res["分段_每年多%"] = {name: {k: round(cm.ann(chain[k][a:b]) - cm.ann(chain["base"][a:b]), 2) for k in ("A", "B")} |
                       {"全拿美股年化%": round(cm.ann(chain["base"][a:b]), 2)} for name, (a, b) in segments.items()}

    diff = table[["A 比它多", "B 比它多"]]
    calm = diff[~diff.index.isin(BIG_YEARS)]
    res["B 多 10 点以上的三年和其余年份（事后分组，逐年差，点）"] = {
        "2006、2007、2015": {k: [float(diff.loc[y, k]) for y in BIG_YEARS] for k in diff},
        "其余年份的平均": {k: round(float(calm[k].mean()), 2) for k in diff}, "其余年份的个数": int(len(calm)),
        "其余年份里赢的个数": {k: int((calm[k] > 0).sum()) for k in diff}}

    split = pd.concat([by_market(early), by_market(late)])
    pivot = split.groupby(["year", "market"]).points.sum().unstack().fillna(0.0).round(1)
    pivot.columns = [f"B 卫星里{c}的成交（近似）" for c in pivot.columns]
    res["B 版卫星的成交按市场拆（近似，点）"] = {int(y): row.to_dict() for y, row in pivot.iterrows()}
    res["B 版卫星里 A 股候选的成交画像"] = {"2006–2015": profile(by_market(early).query("market == 'A股候选'")),
                                 "2016–2026": profile(by_market(late).query("market == 'A股候选'"))}

    print(table.join(pivot).to_string())
    for k in ("核对_和 D53 记录一致", "分段_每年多%", "B 多 10 点以上的三年和其余年份（事后分组，逐年差，点）", "B 版卫星里 A 股候选的成交画像"):
        print(f"\n=== {k}")
        for kk, v in res[k].items():
            print(f"  {kk}: {json.dumps(v, ensure_ascii=False)}")
    (cm.OUT / "a-share-role.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
