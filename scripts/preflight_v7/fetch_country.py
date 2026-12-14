"""取在美国上市的 iShares 单一国家或地区股票 ETF 的日线（D64 第 5 节），来源 Yahoo Finance 的 chart 接口。

名单按登记的规则机械确定：先取下面这张“知道的全部”，再只留第一根 K 线在 2011-12-31 以前的；
同一个市场有几只的，留最早上市的一只。底座用的 SPY、QQQ 一并取。取数之前没有看过任何一只的走势。

输出 data/research/country-etf/<代码>.csv（date, open, high, low, close, adjclose, volume；价格是原始报价，
adjclose 是 Yahoo 按分红和拆分调整过的收盘价）和 manifest.csv（每只的市场、第一根 K 线、行数、是否入选、SHA256）。

用法：python scripts/preflight_v7/fetch_country.py
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data" / "research" / "country-etf"
END = "2026-09-30"
LISTED_BY = "2011-12-31"
BASE = {"SPY": "美国（标普500）", "QQQ": "美国（纳指100）"}
KNOWN = {
    "EWA": "澳大利亚", "EWO": "奥地利", "EWK": "比利时", "EWZ": "巴西", "EWZS": "巴西", "EWC": "加拿大", "ECH": "智利",
    "FXI": "中国", "MCHI": "中国", "ECNS": "中国", "ICOL": "哥伦比亚", "EDEN": "丹麦", "EFNL": "芬兰", "EWQ": "法国",
    "EWG": "德国", "EWGS": "德国", "EWH": "中国香港", "INDY": "印度", "INDA": "印度", "SMIN": "印度", "EIDO": "印度尼西亚",
    "EIRL": "爱尔兰", "EIS": "以色列", "EWI": "意大利", "EWJ": "日本", "SCJ": "日本", "EWM": "马来西亚", "EWW": "墨西哥",
    "EWN": "荷兰", "ENZL": "新西兰", "ENOR": "挪威", "EPU": "秘鲁", "EPHE": "菲律宾", "EPOL": "波兰", "QAT": "卡塔尔",
    "ERUS": "俄罗斯", "KSA": "沙特阿拉伯", "EWS": "新加坡", "EZA": "南非", "EWY": "韩国", "EWP": "西班牙", "EWD": "瑞典",
    "EWL": "瑞士", "EWT": "中国台湾", "THD": "泰国", "TUR": "土耳其", "UAE": "阿联酋", "EWU": "英国", "EWUS": "英国",
}


def fetch(code: str) -> pd.DataFrame | None:
    p1 = int(datetime(1993, 1, 1, tzinfo=timezone.utc).timestamp())
    p2 = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{code}?period1={p1}&period2={p2}&interval=1d&events=div%2Csplits"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=30).read())
            break
        except Exception as error:                       # 网络抖动：等一会儿再试
            if attempt == 3:
                print(code, "取不到：", error)
                return None
            time.sleep(4 * 2 ** attempt)
    result = data["chart"]["result"]
    if not result or "timestamp" not in result[0]:
        return None
    r = result[0]
    q = r["indicators"]["quote"][0]
    days = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")
    frame = pd.DataFrame({"date": days, "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
                          "adjclose": r["indicators"]["adjclose"][0]["adjclose"], "volume": q["volume"]})
    frame = frame.dropna(subset=["close"]).drop_duplicates("date", keep="last")
    return frame[frame.date <= END].reset_index(drop=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, frames = [], {}
    for code, market in {**BASE, **KNOWN}.items():
        frame = fetch(code)
        time.sleep(0.5)
        if frame is None or frame.empty:
            rows.append({"code": code, "market": market, "first_bar": "", "last_bar": "", "rows": 0, "included": False,
                         "reason": "Yahoo 上查不到", "sha256": ""})
            continue
        frames[code] = frame
        rows.append({"code": code, "market": market, "first_bar": frame.date.iloc[0], "last_bar": frame.date.iloc[-1],
                     "rows": len(frame), "included": True, "reason": "", "sha256": ""})
    manifest = pd.DataFrame(rows)
    country = manifest.code.isin(KNOWN) & (manifest.rows > 0)
    late = country & (manifest.first_bar > LISTED_BY)
    manifest.loc[late, ["included", "reason"]] = [False, f"第一根 K 线晚于 {LISTED_BY}"]
    live = manifest[country & ~late].sort_values(["market", "first_bar", "code"])
    twins = live[live.duplicated("market", keep="first")].index
    manifest.loc[twins, ["included", "reason"]] = [False, "同一个市场已有更早上市的一只"]
    stale = manifest.included & (manifest.last_bar < "2026-09-01")
    manifest.loc[stale, "reason"] = "已经停止交易，只有到 last_bar 为止的数据"
    for code, frame in frames.items():
        if not bool(manifest.loc[manifest.code == code, "included"].iloc[0]):
            continue
        path = OUT / f"{code}.csv"
        frame.to_csv(path, index=False, float_format="%.6f")
        manifest.loc[manifest.code == code, "sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.to_csv(OUT / "manifest.csv", index=False)
    print(manifest.to_string())
    print("入选：", int(manifest.included.sum()), "只（含 SPY、QQQ）")


if __name__ == "__main__":
    main()
