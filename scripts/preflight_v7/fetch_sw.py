"""取申万行业的月度分析表（收盘指数、市盈率、市净率、股息率、换手率、成交额占比），一级和二级。
来源：申万宏源研究官网，经 akshare 的 index_analysis_monthly_sw。每个月末一张表，表里只有当时已经存在的行业。

akshare 不在项目的 requirements.txt 里。运行方法：
    python3 -m venv /tmp/akenv && /tmp/akenv/bin/pip install akshare
    /tmp/akenv/bin/python scripts/preflight_v7/fetch_sw.py
输出 data/research/sw-industry/level1.csv、level2.csv。可以断点续跑：已经取到的月份不再取。
"""

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import akshare as ak
import pandas as pd

warnings.filterwarnings("ignore")
OUT = Path(__file__).resolve().parents[2] / "data" / "research" / "sw-industry"
LEVELS = {"level1": "一级行业", "level2": "二级行业"}


def main() -> None:
    dates = [d.strftime("%Y%m%d") for d in ak.index_analysis_week_month_sw(symbol="month")["date"]]
    for name, symbol in LEVELS.items():
        path = OUT / f"{name}.csv"
        have = pd.read_csv(path, dtype={"指数代码": str}) if path.exists() else pd.DataFrame()
        done = set(have["发布日期"].astype(str).str.replace("-", "")) if len(have) else set()
        frames = [have] if len(have) else []
        for i, date in enumerate(dates):
            if date in done:
                continue
            for attempt in range(4):
                try:
                    frame = ak.index_analysis_monthly_sw(symbol=symbol, date=date)
                    frames.append(frame.astype({"指数代码": str}))
                    break
                except Exception as error:                      # 网络抖动：等一会儿再试
                    print(name, date, "重试", attempt + 1, str(error)[:80], file=sys.stderr, flush=True)
                    time.sleep(4 * (attempt + 1))
            if i % 25 == 0:
                pd.concat(frames, ignore_index=True).to_csv(path, index=False, encoding="utf-8")
                print(name, date, "已取", len(frames), flush=True)
            time.sleep(0.3)
        pd.concat(frames, ignore_index=True).to_csv(path, index=False, encoding="utf-8")
        print(name, "完成", flush=True)


def fill() -> None:
    """月度表里没有的月份（官网的月末日期表漏了几个月，另有个别月份取不到），用这个月的日度表补：
    收盘指数、市盈率、市净率、股息率取当月最后一个交易日的；月涨跌幅用收盘指数对上个月末算；
    换手率取当月各日换手率之和，成交额占比取当月各日的平均（日度表里是空的就留空）；成交量、均价留空。"""
    for name, symbol in LEVELS.items():
        path = OUT / f"{name}.csv"
        have = pd.read_csv(path, dtype={"指数代码": str})
        periods = pd.to_datetime(have["发布日期"]).dt.to_period("M")
        missing = [m for m in pd.period_range(periods.min(), periods.max(), freq="M") if m not in set(periods)]
        added = []
        for month in missing:
            daily = ak.index_analysis_daily_sw(symbol=symbol, start_date=month.start_time.strftime("%Y%m%d"),
                                               end_date=month.end_time.strftime("%Y%m%d")).astype({"指数代码": str})
            if daily.empty:
                print(name, month, "日度表也没有", flush=True)
                continue
            daily["发布日期"] = pd.to_datetime(daily["发布日期"])
            last = daily[daily["发布日期"] == daily["发布日期"].max()].copy().set_index("指数代码")
            before = have[periods == month - 1].set_index("指数代码")["收盘指数"]
            last["涨跌幅"] = (last["收盘指数"] / before.reindex(last.index) - 1) * 100
            by_code = daily.groupby("指数代码")
            last["换手率"] = by_code["换手率"].sum(min_count=1).reindex(last.index)
            last["成交额占比"] = by_code["成交额占比"].mean().reindex(last.index)
            last[["成交量", "均价"]] = float("nan")
            last["发布日期"] = last["发布日期"].dt.date.astype(str)
            added.append(last.reset_index()[have.columns])
            print(name, month, "用日度表补了", len(last), "行，当月", daily["发布日期"].nunique(), "个交易日", flush=True)
        if added:
            out = pd.concat([have, *added], ignore_index=True)
            out["发布日期"] = out["发布日期"].astype(str)
            out.sort_values(["发布日期", "指数代码"]).to_csv(path, index=False, encoding="utf-8")


if __name__ == "__main__":
    fill() if len(sys.argv) > 1 and sys.argv[1] == "fill" else main()
