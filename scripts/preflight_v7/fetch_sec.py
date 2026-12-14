"""从 SEC 的 Financial Statement Data Sets（2009q1 → 2026q3，每季度一个压缩包）里，抽出每份季报、年报的三个数：
年初至今的净利润、去年同期的净利润（同一份报告里的对比数）、期末净资产。

先下载压缩包（约 5.4 GB，不进仓库）：
    for y in $(seq 2009 2026); do for q in 1 2 3 4; do
      curl -A "<你的名字 邮箱>" -O https://www.sec.gov/files/dera/data/financial-statement-data-sets/${y}q${q}.zip; done; done
再运行：python scripts/preflight_v7/fetch_sec.py /tmp/sec
输出 data/research/sec-earnings/filings.csv.gz，一行一份报告。
"""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data" / "research" / "sec-earnings"
INCOME = ("NetIncomeLoss", "ProfitLoss")                       # 先用归属母公司的，没有再用含少数股东的
EQUITY = ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")
QUARTERS = {"Q1": 1, "Q2": 2, "Q3": 3, "FY": 4}
NEAR = 25                                                      # 财年按周结算的公司，期末日每年差几天


def pick(num: pd.DataFrame, tags: tuple, target: pd.Series, qtrs: pd.Series | int) -> pd.Series:
    """每份报告里，在指定的科目中找期间长度对得上、截止日离 target 最近（不超过 NEAR 天）的那个数。"""
    x = num[num.tag.isin(tags)].copy()
    if x.empty:
        return pd.Series(dtype=float)
    x["want"] = pd.to_datetime(x.adsh.map(target))
    x["k"] = x.adsh.map(qtrs) if isinstance(qtrs, pd.Series) else qtrs
    x = x[(x.qtrs == x.k) & x.want.notna()]
    x["gap"] = (x.ddate - x.want).abs().dt.days
    x = x[x.gap <= NEAR]
    x["order"] = x.tag.map({t: i for i, t in enumerate(tags)})
    x = x.sort_values(["adsh", "order", "gap"])
    return x.groupby("adsh").value.first()


def one_quarter(path: Path) -> pd.DataFrame:
    sub = pd.read_csv(io.BytesIO(subprocess.run(["unzip", "-p", str(path), "sub.txt"], capture_output=True, check=True).stdout),
                      sep="\t", usecols=["adsh", "cik", "sic", "form", "period", "fp", "filed"], dtype=str)
    sub = sub[sub.form.isin(["10-K", "10-Q"]) & sub.fp.isin(QUARTERS) & sub.period.notna()].copy()
    sub["period"] = pd.to_datetime(sub.period, format="%Y%m%d", errors="coerce")
    sub["filed"] = pd.to_datetime(sub.filed, format="%Y%m%d", errors="coerce")
    sub = sub.dropna(subset=["period", "filed"]).set_index("adsh")
    pattern = "\t(" + "|".join(INCOME + EQUITY) + ")\t"
    lines = subprocess.run(f"unzip -p '{path}' num.txt | grep -P '{pattern}'", shell=True, capture_output=True).stdout
    num = pd.read_csv(io.BytesIO(lines), sep="\t", header=None, dtype=str, quoting=3,
                      names=["adsh", "tag", "version", "ddate", "qtrs", "uom", "segments", "coreg", "value", "footnote"])
    num = num[num.adsh.isin(sub.index) & (num.uom == "USD") & num.segments.isna() & num.coreg.isna()].copy()
    num["ddate"] = pd.to_datetime(num.ddate, format="%Y%m%d", errors="coerce")
    num["qtrs"] = pd.to_numeric(num.qtrs, errors="coerce")
    num["value"] = pd.to_numeric(num.value, errors="coerce")
    num = num.dropna(subset=["ddate", "qtrs", "value"])
    k = sub.fp.map(QUARTERS)
    out = sub.copy()
    out["quarters"] = k
    out["income"] = pick(num, INCOME, sub.period, k)
    out["income_last_year"] = pick(num, INCOME, sub.period - pd.Timedelta(days=365), k)
    out["equity"] = pick(num, EQUITY, sub.period, 0)
    return out.reset_index()


def main(folder: str) -> None:
    frames = []
    for path in sorted(Path(folder).glob("20??q?.zip")):
        frame = one_quarter(path)
        frames.append(frame)
        print(path.name, len(frame), "份报告；三个数都有的", int(frame[["income", "income_last_year", "equity"]].notna().all(axis=1).sum()), flush=True)
    out = pd.concat(frames, ignore_index=True).drop_duplicates("adsh")
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "filings.csv.gz", index=False, encoding="utf-8")
    print("完成", len(out), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
