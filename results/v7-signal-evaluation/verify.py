"""Reproduce two historical diagnostics only. No signal search or trading simulation."""
import argparse
import csv
import hashlib
import math
import runpy
import sqlite3
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DB_SHA = "0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8"
OLD = ROOT / "operations/reviews/diag/v4/v4-r1b-orchestrator-ic-recompute.py"
LOOKBACK = (20, 60, 120, 250, "four_avg")
EXPECTED = (0.093372, 0.028015, -0.004128, 0.049422, 0.069000)
STATES = ("--", "-+", "+-", "++")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def rows(filename):
    with (HERE / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))[1:]


def verify_pairs(pairs):
    check(len(pairs) == 34, "expected 34 intervals")
    check(pairs[0][0] == "2023-12-01" and pairs[-1][1] == "2026-09-30", "dates")
    check(all(x[1] == y[0] for x, y in zip(pairs, pairs[1:])), "gaps")
    changes = np.array([[float(a), float(b)] for _, _, a, b in pairs])
    # Fixed ranking 513500 > 513100. With two names Rank IC is just +1 or -1.
    signs = np.sign(changes[:, 0] - changes[:, 1])
    wins = int(np.sum(signs > 0))
    check((wins, np.sum(signs < 0)) == (19, 15), "wins or ties")
    gains = np.prod(1 + changes, axis=0) - 1
    check(np.allclose(gains, [.74658869, 1.04878049], atol=1e-8, rtol=0), "price changes")
    print(f"Fixed S&P rank: {wins}/{len(pairs)}, mean cross-sectional Rank IC {signs.mean():+.6f}")
    print(f"Price changes only: 513500 {gains[0]:+.2%}, 513100 {gains[1]:+.2%}")


def verify_ic(history):
    check(len(history) == 119 and len({r[0] for r in history}) == 119, "IC dates")
    check(all(r[0] < r[1] <= "2015-12-31" for r in history), "label cutoff")
    check(history == sorted(history), "time order")
    ic = np.array([r[2:7] for r in history], dtype=float)
    check(np.allclose(ic.mean(axis=0), EXPECTED, atol=5.01e-7, rtol=0), "V4 means")
    good = [r for r in history if r[7] and r[8]]
    check(good == history[12:] and len(good) == 107, "state coverage")
    overlap = sum(b[0] < a[1] for a, b in zip(good, good[1:]))
    check(overlap == 27, "overlap")
    x, y, z = np.array([[r[7], r[8], r[6]] for r in good], dtype=float).T
    check(np.isfinite([x, y, z]).all(), "non-finite state or IC")
    state = (x > 0).astype(int) * 2 + (y > 0)
    check(np.array_equal(np.bincount(state), [24, 17, 23, 43]), "quadrants")
    check([good[i][0] for i in (np.argmax(z), np.argmin(z))] ==
          ["2007-03-30", "2007-10-31"], "extremes")
    print("Old means:", np.round(ic.mean(axis=0), 6))
    print(f"With market state: {len(good)} dates, {overlap} adjacent overlaps, IC {z.mean():+.6f}")
    # Resample contiguous blocks of full rows BEFORE grouping, keeping labels attached.
    rng = np.random.default_rng(17351)
    n, width, draws = len(good), 12, 10_000
    starts = rng.integers(0, n - width + 1, size=(draws, math.ceil(n / width)))
    ids = (starts[:, :, None] + np.arange(width)).reshape(draws, -1)[:, :n]
    for i, name in enumerate(STATES):
        mask = state == i
        counts = mask[ids].sum(axis=1)
        valid = counts > 0
        means = (z * mask)[ids].sum(axis=1)[valid] / counts[valid]
        lo, hi = np.quantile(means, [.025, .975])
        check(lo < 0 < hi, "check interval for " + name)
        print(f"{name} n={mask.sum()} IC={z[mask].mean():+.6f} "
              f"p2.5={lo:+.4f} p97.5={hi:+.4f} valid={valid.sum()}")
    print("Extremes (decision, label end, IC):")
    for i in [np.argmax(z), np.argmin(z)]:
        print(good[i][0], good[i][1], f"{z[i]:+.6f}", STATES[state[i]])


def from_db(path):
    """Read the pinned LFS object. Build only the two previously observed slices."""
    import pandas as pd

    with path.open("rb") as file:
        check(hashlib.file_digest(file, "sha256").hexdigest() == DB_SHA, "wrong LFS object")
    old = runpy.run_path(str(OLD))
    rebalance = runpy.run_path(str(ROOT / "src/report/blend.py"))["monthly_rebalance"]
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    db.execute("pragma query_only=on")

    def close(code):
        q = "SELECT date,close FROM bars WHERE code=? AND adj='raw' AND date<=? ORDER BY date"
        data = pd.read_sql_query(q, db, params=(code, "2015-12-31"), parse_dates=["date"])
        return data.set_index("date").close.astype(float)

    try:
        # Keep the old index calendar separate from the actual local session calendar.
        panel = {name: close(code) for code, name in old["CN_INDEX"].items()}
        cal = panel["沪深300"].loc["2005-01-01":].index
        fx = close("USDCNY")
        foreign = {name: close(code) for code, name in old["OVERSEAS"]}
        for name, series in foreign.items():
            # Historical convention, including HSI. Not a new FX model for trading.
            panel[name] = series.shift(1, freq="D").reindex(cal, method="ffill") * fx.reindex(cal, method="ffill")
        prices = pd.DataFrame({k: v.reindex(cal, method="ffill") for k, v in panel.items()})
        prices = prices.where(prices > 0).ffill()
        ic = old["compute_ic_series"](prices, prices.pct_change(fill_method=None))

        sessions = pd.to_datetime([d for d, in db.execute(
            "SELECT date FROM calendar WHERE date<='2015-12-31' ORDER BY date")])
        mix = {"沪深300": panel["沪深300"].reindex(sessions)}
        for name in ("纳指100", "标普500"):
            series = foreign[name]
            prior = series[series > 0].shift(1, freq="D").reindex(sessions, method="ffill")
            mix[name] = prior * fx[fx > 0].reindex(sessions, method="ffill")
        parts = pd.DataFrame(mix).pct_change(fill_method=None).dropna()
        r, _ = rebalance(parts, {"沪深300": .7, "纳指100": .15, "标普500": .15})
        level = (1 + r).cumprod()
        ic["end"] = cal[cal.get_indexer(ic.index) + 20]
        ic["x"] = level.pct_change(250, fill_method=None)
        ic["y"] = level.pct_change(20, fill_method=None)
        history = [[str(d.date()), str(row["end"].date())] +
                   ["" if pd.isna(row[k]) else f"{row[k]:.10f}" for k in (*LOOKBACK, "x", "y")]
                   for d, row in ic.iterrows()]

        # Fixed winners are price comparisons, not total-return estimates.
        dates = "BETWEEN '2023-12-01' AND '2026-09-30'"
        for table in ("cash_dividends", "v4_corp_action", "v4_event"):
            q = f"SELECT count(*) FROM {table} WHERE code IN ('513500','513100') AND ex_date {dates}"
            check(db.execute(q).fetchone()[0] == 0, "check corporate actions")
        days = [d for d, in db.execute(f"SELECT min(date) FROM calendar WHERE date {dates} "
                                      "GROUP BY substr(date,1,7) ORDER BY min(date)")] + ["2026-09-30"]
        codes = ("513500", "513100")
        data = {c: dict(db.execute(f"SELECT date,close FROM bars WHERE date {dates} "
                                   "AND code=? AND adj='raw'", (c,))) for c in codes}
        pairs = [[a, b] + [f"{data[c][b] / data[c][a] - 1:.10f}" for c in codes]
                 for a, b in zip(days, days[1:])]
        return history, pairs
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="also verify every row against the fixed market.sqlite")
    args = parser.parse_args()
    a, b = rows("rank-ic.csv"), rows("pair.csv")
    verify_pairs(b)
    verify_ic(a)
    if args.db:
        for label, ref, observed in zip(("rank-ic", "pair"), (a, b), from_db(args.db)):
            check(len(ref) == len(observed), label + " row count")
            for i, (refrow, obsrow) in enumerate(zip(ref, observed), 2):
                check(refrow == obsrow, f"{label} row {i}: {refrow} vs {obsrow}")
        print("All 153 rows match the pinned database.")
