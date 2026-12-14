"""D64 合成行情的补充诊断（独立复核之后加的，不是登记里的项目）：同样 10% 的钱，只放试探仓、或只放主仓，
在各段各多几点。行情、随机种子、规则和 tranches_sim.py 完全相同，没有新的规则。

用法：python scripts/preflight_v7/tranches_sim_diag.py     输出 results/v7-preflight/tranches-sim-diag.json
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import tranches as tr  # noqa: E402
import tranches_sim as ts  # noqa: E402

SHARE = 0.10


def alone(parts: tr.Parts, which: str) -> pd.DataFrame:
    t = parts.pilot if which == "试探仓" else parts.core
    weights = pd.DataFrame({which: SHARE}, parts.base.index)
    return tr.assemble(parts.base, {which: (t.ret, t.invested)}, weights).iloc[1:]


def one(args: tuple) -> dict:
    name, seed = args
    m, marks = ts.scenario(name, seed)
    parts = tr.build(m, str(m.dates[ts.WARMUP].date()))
    out = {}
    for which in ("试探仓", "主仓"):
        frame = alone(parts, which)
        row = {"整段每年（点）": tr.excess_per_year(frame)}
        row.update({f"{span}（点）": ts.span_points(frame, a, b) for span, (a, b) in marks["spans"].items()})
        out[f"只有{which}，占 10%"] = row
    return out


def main() -> None:
    names = list(ts.SCENARIOS)
    jobs = [(name, 3000 + 100 * i + seed) for i, name in enumerate(names) for seed in range(ts.SEEDS)]
    with ProcessPoolExecutor() as pool:
        done = list(pool.map(one, jobs, chunksize=4))
    res = {"说明": "补充诊断：同样 10% 的钱只放一份。行情、种子、规则和 tranches_sim.py 相同。中位数，单位是组合的点。"}
    for i, name in enumerate(names):
        rows = done[i * ts.SEEDS:(i + 1) * ts.SEEDS]
        res[name] = {k: {c: round(float(pd.DataFrame([r[k] for r in rows])[c].median()), 2) for c in rows[0][k]} for k in rows[0]}
        print(f"\n=== {name}\n{pd.DataFrame(res[name]).T.to_string()}")
    (cm.OUT / "tranches-sim-diag.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    main()
