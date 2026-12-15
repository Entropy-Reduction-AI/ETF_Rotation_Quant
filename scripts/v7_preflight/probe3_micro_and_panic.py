"""Step 1 Probe 3: Engine ③ Microstructure (Overnight vs Intraday) & Engine ④ Panic Washout + Crowding Warning.

Reads PR #406 country-etf/ and sw-industry/ plus local data/research/index-ohlc/raw/.
Strictly pure Python 3.12 stdlib. Outputs results/v7-step1-exploration/probe3.json by default.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import pathlib
import sys
from collections import defaultdict
from statistics import mean, median, stdev

REPO = pathlib.Path(__file__).resolve().parents[2]
PR406 = pathlib.Path(os.environ.get("V7_RESEARCH_DIR") or (REPO / "data" / "research"))
OUT_JSON = REPO / "results" / "v7-step1-exploration" / "probe3.json"


# ---------- Helpers ----------

def rank_list(vals: list[float]) -> list[float]:
    n = len(vals)
    idx = sorted(range(n), key=lambda i: vals[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[idx[k]] = avg_r
        i = j + 1
    return ranks


def spearman_corr(x: list[float], y: list[float]) -> float | None:
    n = len(x)
    if n < 3:
        return None
    rx, ry = rank_list(x), rank_list(y)
    mx, my = sum(rx) / n, sum(ry) / n
    dx = [a - mx for a in rx]
    dy = [b - my for b in ry]
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    if den <= 1e-15:
        return None
    return sum(a * b for a, b in zip(dx, dy)) / den


def percentile_val(xs: list[float], p: float) -> float:
    s = sorted(xs)
    if not s:
        return 0.0
    pos = max(0, min(len(s) - 1, int(math.floor(p * (len(s) - 1)))))
    return s[pos]


def load_etf_daily(code: str) -> dict:
    """Load ETF daily OHLC + AdjClose and decompose multiplicative overnight/intraday returns."""
    p = PR406 / "country-etf" / f"{code}.csv"
    dates, opens, closes, adj = [], [], [], []
    with p.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            o = float(row["open"])
            c = float(row["close"])
            a = float(row["adjclose"])
            if o > 0 and c > 0 and a > 0:
                dates.append(row["date"])
                opens.append(o)
                closes.append(c)
                adj.append(a)
    n = len(dates)
    r_tot = [0.0] * n
    r_id = [0.0] * n
    r_on = [0.0] * n
    for t in range(n):
        id_t = closes[t] / opens[t] - 1.0
        r_id[t] = id_t
        if t > 0:
            tot_t = adj[t] / adj[t - 1] - 1.0
            r_tot[t] = tot_t
            r_on[t] = (1.0 + tot_t) / (1.0 + id_t) - 1.0
    return {"dates": dates, "open": opens, "close": closes, "adj": adj, "r_tot": r_tot, "r_id": r_id, "r_on": r_on}


def load_csi_index_daily(code: str) -> dict:
    """Load local A-share index OHLC (drop weekend duplicates like 2005-01-01)."""
    p = REPO / "data" / "research" / "index-ohlc" / "raw" / f"{code}.csv"
    dates, opens, closes = [], [], []
    with p.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            d = row["date"]
            if dt.date.fromisoformat(d).weekday() >= 5:
                continue
            so = (row.get("open") or "").strip()
            sc = (row.get("close") or "").strip()
            if not so or not sc:
                continue
            o = float(so)
            c = float(sc)
            if o > 0 and c > 0:
                dates.append(d)
                opens.append(o)
                closes.append(c)
    n = len(dates)
    r_tot, r_id, r_on = [0.0] * n, [0.0] * n, [0.0] * n
    for t in range(n):
        id_t = closes[t] / opens[t] - 1.0
        r_id[t] = id_t
        if t > 0:
            tot_t = closes[t] / closes[t - 1] - 1.0
            r_tot[t] = tot_t
            r_on[t] = (1.0 + tot_t) / (1.0 + id_t) - 1.0
    return {"dates": dates, "open": opens, "close": closes, "adj": closes, "r_tot": r_tot, "r_id": r_id, "r_on": r_on}


# ---------- Part 3B: Overnight vs Intraday Microstructure ----------

def eval_on_id_ticker(series: dict, start_d: str, end_d: str) -> dict | None:
    idx = [i for i, d in enumerate(series["dates"]) if start_d <= d <= end_d and i > 0]
    if len(idx) < 252:
        return None
    nav_tot, nav_on, nav_id = 1.0, 1.0, 1.0
    for i in idx:
        nav_tot *= 1.0 + series["r_tot"][i]
        nav_on *= 1.0 + series["r_on"][i]
        nav_id *= 1.0 + series["r_id"][i]
    yrs = len(idx) / 252.0
    c_tot = (nav_tot ** (1.0 / yrs) - 1.0) * 100.0
    c_on = (nav_on ** (1.0 / yrs) - 1.0) * 100.0
    c_id = (nav_id ** (1.0 / yrs) - 1.0) * 100.0
    # Break-even one-way cost for daily Close->Open strategy vs Buy&Hold:
    # Each day has 2 legs (buy close, sell open) -> 504 legs/yr.
    # Or overnight-only strategy beats B&H if -intraday > 504 * cost_one_way -> threshold = (c_on - c_tot) / 504 * 100 bps
    edge_vs_bh_bps_per_leg = ((c_on - c_tot) / 100.0) / 504.0 * 10000.0
    return {
        "days": len(idx),
        "bh_cagr_pct": round(c_tot, 2),
        "overnight_cagr_pct": round(c_on, 2),
        "intraday_cagr_pct": round(c_id, 2),
        "be_oneway_cost_vs_bh_bps": round(edge_vs_bh_bps_per_leg, 2),
    }


def cross_section_on_id_ic(
    series_map: dict[str, dict],
    min_names: int,
    win_main: tuple[str, str],
    win_hold: tuple[str, str],
) -> dict:
    """Compute monthly Spearman RankIC predicting 1m and 3m cumulative forward total return using:
       - MOM_TOT_12_1 (231d ending 21d ago)
       - MOM_ON_12_1 (overnight cumulative over same window)
       - MOM_ID_12_1 (intraday cumulative over same window)
       - ON_MINUS_ID_12_1 (overnight - intraday cumulative)
       - ON_60D, ID_60D, ON_MINUS_ID_60D (trailing 60d)
    """
    codes = sorted(series_map.keys())
    # Build unified calendar per pool
    all_dates = sorted({d for s in series_map.values() for d in s["dates"]})
    # Map each series onto month-end positions
    # First find month-end dates in unified calendar
    month_ends = []
    for i, d in enumerate(all_dates):
        if i + 1 == len(all_dates) or d[:7] != all_dates[i + 1][:7]:
            month_ends.append(d)

    # Precompute daily cumulative log(1+r) for tot, on, id per code indexed by date
    # Using exact monthly cumulative returns between month-ends
    monthly_data: dict[str, dict[str, tuple[float, float, float]]] = defaultdict(dict)  # ym -> code -> (tot, on, id)
    for code, s in series_map.items():
        # Group daily returns by month YYYY-MM
        by_ym = defaultdict(list)
        for t in range(1, len(s["dates"])):
            by_ym[s["dates"][t][:7]].append((s["r_tot"][t], s["r_on"][t], s["r_id"][t]))
        for ym, lst in by_ym.items():
            if len(lst) < 10:
                continue
            pt, po, pi = 1.0, 1.0, 1.0
            for rt, ro, ri in lst:
                pt *= 1.0 + rt
                po *= 1.0 + ro
                pi *= 1.0 + ri
            monthly_data[ym][code] = (pt - 1.0, po - 1.0, pi - 1.0)

    yms = sorted(monthly_data.keys())
    T = len(yms)
    C = len(codes)

    def get_mat(idx_comp: int):
        mat = [[None] * C for _ in range(T)]
        for i, ym in enumerate(yms):
            for j, c in enumerate(codes):
                if c in monthly_data[ym]:
                    mat[i][j] = monthly_data[ym][c][idx_comp]
        return mat

    m_tot, m_on, m_id = get_mat(0), get_mat(1), get_mat(2)

    def trailing_sum_log(mat, lookback: int, skip: int):
        out = [[None] * C for _ in range(T)]
        win = lookback - skip
        for m in range(lookback - 1, T):
            for c in range(C):
                s = 0.0
                ok = True
                for k in range(m - skip - win + 1, m - skip + 1):
                    v = mat[k][c]
                    if v is None or v <= -1.0:
                        ok = False
                        break
                    s += math.log1p(v)
                if ok:
                    out[m][c] = s
        return out

    s_tot12 = trailing_sum_log(m_tot, 12, 1)
    s_on12 = trailing_sum_log(m_on, 12, 1)
    s_id12 = trailing_sum_log(m_id, 12, 1)
    s_tot3 = trailing_sum_log(m_tot, 3, 0)
    s_on3 = trailing_sum_log(m_on, 3, 0)
    s_id3 = trailing_sum_log(m_id, 3, 0)

    def diff_mat(a, b):
        out = [[None] * C for _ in range(T)]
        for i in range(T):
            for j in range(C):
                if a[i][j] is not None and b[i][j] is not None:
                    out[i][j] = a[i][j] - b[i][j]
        return out

    sigs = {
        "TOT_12_1": s_tot12,
        "ON_12_1": s_on12,
        "ID_12_1": s_id12,
        "ON_MINUS_ID_12_1": diff_mat(s_on12, s_id12),
        "TOT_3M": s_tot3,
        "ON_3M": s_on3,
        "ID_3M": s_id3,
        "ON_MINUS_ID_3M": diff_mat(s_on3, s_id3),
    }

    res = {}
    for sname, smat in sigs.items():
        res[sname] = {}
        for h in (1, 3):
            ics_main, ics_hold = [], []
            for m in range(T - h):
                pred_ym = yms[m + 1]
                end_ym = yms[m + h]
                xs, ys = [], []
                for c in range(C):
                    sv = smat[m][c]
                    if sv is None:
                        continue
                    prod = 1.0
                    ok = True
                    for k in range(1, h + 1):
                        fv = m_tot[m + k][c]
                        if fv is None or fv <= -1.0:
                            ok = False
                            break
                        prod *= 1.0 + fv
                    if ok:
                        xs.append(sv)
                        ys.append(prod - 1.0)
                if len(xs) < min_names:
                    continue
                ic = spearman_corr(xs, ys)
                if ic is None:
                    continue
                if win_main[0] <= end_ym <= win_main[1] and pred_ym >= win_main[0]:
                    ics_main.append(ic)
                elif win_hold[0] <= end_ym <= win_hold[1] and pred_ym >= win_hold[0]:
                    ics_hold.append(ic)

            def summ(xs):
                if len(xs) < 6:
                    return {"n": len(xs), "ic": None, "t": None}
                mu = mean(xs)
                sd = stdev(xs)
                t = mu / sd * math.sqrt(len(xs)) if sd > 1e-12 else 0.0
                return {"n": len(xs), "ic": round(mu, 4), "t": round(t, 2)}

            res[sname][f"{h}m"] = {"main": summ(ics_main), "hold": summ(ics_hold)}
    return res


def run_part3b() -> dict:
    manifest = list(csv.DictReader((PR406 / "country-etf" / "manifest.csv").open("r", encoding="utf-8")))
    etf_codes = [r["code"] for r in manifest if r["included"] == "True"]
    etf_map = {c: load_etf_daily(c) for c in etf_codes}

    spot_etf = {}
    for code in ("SPY", "QQQ", "FXI", "EWH", "EWJ", "EWG"):
        spot_etf[code] = {
            "pre_2015": eval_on_id_ticker(etf_map[code], "1993-01-01", "2015-12-31"),
            "post_2016": eval_on_id_ticker(etf_map[code], "2016-01-01", "2026-09-30"),
        }

    etf_cs = cross_section_on_id_ic(etf_map, min_names=12, win_main=("2000-04", "2015-12"), win_hold=("2016-01", "2026-09"))

    csi_codes = ["000300", "000922"] + [f"0009{k}" for k in range(86, 96)]
    csi_map = {c: load_csi_index_daily(c) for c in csi_codes}
    spot_a = {
        c: {
            "pre_2015": eval_on_id_ticker(csi_map[c], "2005-01-04", "2015-12-31"),
            "post_2016": eval_on_id_ticker(csi_map[c], "2016-01-01", "2026-09-30"),
        }
        for c in ("000300", "000922")
    }
    csi_sector_map = {f"0009{k}": csi_map[f"0009{k}"] for k in range(86, 96)}
    a_cs = cross_section_on_id_ic(csi_sector_map, min_names=8, win_main=("2006-01", "2015-12"), win_hold=("2016-01", "2026-09"))

    return {"spot_etf": spot_etf, "spot_a": spot_a, "etf_cross_section_ic": etf_cs, "a_sector_cross_section_ic": a_cs}


# ---------- Part 3C: Engine ④ Panic Washout + Crowding Warning ----------

def scan_panic_events(series_map: dict[str, dict], start_d: str, end_d: str) -> dict:
    """Textbook panic washout event (zero tuning):
       Trigger at t if ret_20d <= -15% AND (z20 <= -2.0 OR dd_252d <= -25%), 20d cooldown.
       Also test Wait-for-Stabilization: enter at first t_s in [t+1..t+20] where 5d ret > 0 and close > 5d SMA.
    """
    raw_fwd = {20: [], 60: [], 120: []}
    stab_fwd = {20: [], 60: [], 120: []}
    triggers = 0
    stab_entered = 0
    stab_delays = []

    for code, s in series_map.items():
        dates = s["dates"]
        adj = s["adj"]
        r_tot = s["r_tot"]
        n = len(dates)
        cooldown_until = -1
        for t in range(252, n - 121):
            d = dates[t]
            if not (start_d <= d <= end_d):
                continue
            if t < cooldown_until:
                continue
            ret20 = adj[t] / adj[t - 20] - 1.0
            if ret20 > -0.15:
                continue
            sl = r_tot[t - 59 : t + 1]
            mu = sum(sl) / 60.0
            v60 = math.sqrt(sum((x - mu) ** 2 for x in sl) / 59.0)
            z20 = ret20 / max(v60 * math.sqrt(20.0), 0.02)
            pk252 = max(adj[t - 251 : t + 1])
            dd252 = adj[t] / pk252 - 1.0
            if not (z20 <= -2.0 or dd252 <= -0.25):
                continue

            triggers += 1
            cooldown_until = t + 20

            for h in (20, 60, 120):
                if t + h < n:
                    raw_fwd[h].append(adj[t + h] / adj[t] - 1.0)

            # Wait up to 20d for 5d return > 0 and close > 5d SMA
            for delay in range(1, 21):
                ts = t + delay
                if ts + 120 >= n:
                    break
                r5 = adj[ts] / adj[ts - 5] - 1.0
                sma5 = sum(adj[ts - 4 : ts + 1]) / 5.0
                if r5 > 0.0 and adj[ts] > sma5:
                    stab_entered += 1
                    stab_delays.append(delay)
                    for h in (20, 60, 120):
                        stab_fwd[h].append(adj[ts + h] / adj[ts] - 1.0)
                    break

    def summarize(fwd_dict):
        res = {}
        for h, xs in fwd_dict.items():
            if not xs:
                res[f"{h}d"] = {"n": 0}
                continue
            res[f"{h}d"] = {
                "n": len(xs),
                "mean_pct": round(mean(xs) * 100.0, 2),
                "median_pct": round(median(xs) * 100.0, 2),
                "win_pct": round(100.0 * sum(1 for v in xs if v > 0) / len(xs), 1),
                "p10_tail_pct": round(percentile_val(xs, 0.10) * 100.0, 2),
            }
        return res

    return {
        "triggers": triggers,
        "stab_entered": stab_entered,
        "median_stab_delay_days": round(median(stab_delays), 1) if stab_delays else None,
        "immediate_entry": summarize(raw_fwd),
        "stabilized_entry": summarize(stab_fwd),
    }


def scan_sw_crowding_warning() -> dict:
    """On Shenwan L1 & L2 (2002-2019 & 2020-2026):
       Among Top 1/3 12-1 momentum winners, compare Crowded (expanding >=85th pct成交额占比 OR turn/avg12_turn >= 1.5)
       vs Non-Crowded forward 3m, 6m, 12m excess return vs cross-sectional EW.
    """
    here = str(pathlib.Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import probe2_nonlinear_factors as p2
    p2.PR406 = PR406
    load_sw_level, calc_mom, rank_first_desc = p2.load_sw_level, p2.calc_mom, p2.rank_first_desc

    out = {}
    for level, min_n in [("level1", 12), ("level2", 20)]:
        months, codes, rets, mkt, dy, pb, turn, share, _ = load_sw_level(level)
        T, C = len(months), len(codes)
        mom = calc_mom(rets, 12, 1)

        # Precompute expanding share history per column and 12m turn ratio
        crowded_flag = [[None] * C for _ in range(T)]
        for c in range(C):
            hist_share = []
            for m in range(T):
                sh = share[m][c]
                if sh is not None:
                    hist_share.append(sh)
                if m >= 23 and sh is not None and len(hist_share) >= 24:
                    p85 = percentile_val(hist_share, 0.85)
                    # Also check turn surge
                    tsl = [turn[k][c] for k in range(m - 11, m + 1)]
                    t_surge = False
                    if turn[m][c] is not None and all(v is not None and v > 0 for v in tsl):
                        t_surge = (turn[m][c] / (sum(tsl) / 12.0)) >= 1.5
                    crowded_flag[m][c] = (sh >= p85) or t_surge

        res_lvl = {}
        for wlab, span in [("main_2002_2019", ("2002-01", "2019-12")), ("holdout_2020_2026", ("2020-01", "2026-11"))]:
            grp = {"crowded": {3: [], 6: [], 12: []}, "non_crowded": {3: [], 6: [], 12: []}, "all_top": {3: [], 6: [], 12: []}}
            grp_raw = {"crowded": {3: [], 6: [], 12: []}, "non_crowded": {3: [], 6: [], 12: []}}
            for m in range(T - 12):
                pred_ym = months[m + 1]
                if not (span[0] <= pred_ym <= span[1]):
                    continue
                valid = [c for c in range(C) if mom[m][c] is not None and crowded_flag[m][c] is not None and rets[m + 1][c] is not None]
                if len(valid) < min_n:
                    continue
                k = len(valid) // 3
                rm = rank_first_desc([mom[m][c] for c in valid])
                top_cols = [c for pos, c in enumerate(valid) if rm[pos] <= k]

                for h in (3, 6, 12):
                    ew_fwd = []
                    col_fwd = {}
                    for c in valid:
                        p = 1.0
                        ok = True
                        for step in range(1, h + 1):
                            v = rets[m + step][c]
                            if v is None or v <= -1.0:
                                ok = False
                                break
                            p *= 1.0 + v
                        if ok:
                            r_h = p - 1.0
                            col_fwd[c] = r_h
                            ew_fwd.append(r_h)
                    if len(ew_fwd) < min_n:
                        continue
                    ew_mean = mean(ew_fwd)
                    for c in top_cols:
                        if c not in col_fwd:
                            continue
                        ex = col_fwd[c] - ew_mean
                        grp["all_top"][h].append(ex)
                        key = "crowded" if crowded_flag[m][c] else "non_crowded"
                        grp[key][h].append(ex)
                        grp_raw[key][h].append(col_fwd[c])

            wdict = {}
            for key in ("crowded", "non_crowded", "all_top"):
                wdict[key] = {}
                for h in (3, 6, 12):
                    xs = grp[key][h]
                    rxs = grp_raw.get(key, {}).get(h, [])
                    wdict[key][f"{h}m"] = {
                        "n": len(xs),
                        "mean_excess_vs_ew_pct": round(mean(xs) * 100.0, 2) if xs else None,
                        "mean_raw_pct": round(mean(rxs) * 100.0, 2) if rxs else None,
                        "win_ew_pct": round(100.0 * sum(1 for v in xs if v > 0) / len(xs), 1) if xs else None,
                        "p10_raw_tail_pct": round(percentile_val(rxs, 0.10) * 100.0, 2) if rxs else None,
                    }
            res_lvl[wlab] = wdict
        out[level] = res_lvl
    return out


def run_part3c() -> dict:
    # Load A-share pools and Country ETF pools
    csi_all = {c: load_csi_index_daily(c) for c in ["000300", "000922"] + [f"0009{k}" for k in range(86, 96)]}
    manifest = list(csv.DictReader((PR406 / "country-etf" / "manifest.csv").open("r", encoding="utf-8")))
    cty_codes = [r["code"] for r in manifest if r["included"] == "True" and r["code"] not in ("SPY", "QQQ")]
    cty_map = {c: load_etf_daily(c) for c in cty_codes}

    panic = {
        "a_share_pre2015": scan_panic_events(csi_all, "2005-01-01", "2015-12-31"),
        "a_share_2016_2026": scan_panic_events(csi_all, "2016-01-01", "2026-09-30"),
        "country_etf_pre2015": scan_panic_events(cty_map, "1999-03-01", "2015-12-31"),
        "country_etf_2016_2026": scan_panic_events(cty_map, "2016-01-01", "2026-09-30"),
    }
    crowding = scan_sw_crowding_warning()
    return {"panic_washout": panic, "sw_crowding_top_warning": crowding}


def validate_research_dir(research_dir: pathlib.Path, required: tuple[str, ...]) -> None:
    missing = [sub for sub in required if not (research_dir / sub).is_dir()]
    if missing:
        sys.exit(
            f"[ERROR] Missing PR #406 research dataset subdirs {missing} under '{research_dir}'.\n"
            "Please check out PR #406 (branch 'cursor/v7-research-data-812e') so datasets live under data/research/, "
            "or pass '--research-dir <path>' (or set V7_RESEARCH_DIR)."
        )


def main():
    global PR406
    parser = argparse.ArgumentParser(description="Step 1 Probe 3: Microstructure (Overnight/Intraday), Panic Washout & Crowding")
    parser.add_argument("--research-dir", type=pathlib.Path, default=PR406, help="Directory containing sw-industry/, country-etf/")
    parser.add_argument("--out", type=pathlib.Path, default=OUT_JSON, help="Output JSON path")
    args = parser.parse_args()
    PR406 = args.research_dir.resolve()
    validate_research_dir(PR406, ("sw-industry", "country-etf"))
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    d54_settled = {
        "rule": "同指数 QDII 最低溢价切换（D54 结案事实）",
        "naive_with_501312_ann_excess_pct": 2.64,
        "clean_ex_501312_ann_excess_pct": 0.84,
        "etfs_only_ex_lof_ann_excess_pct": 0.15,
        "post_2016_ex_dec2016_ann_excess_pct": -0.28,
        "verdict": "仅作为防高溢价接盘的风险/成本过滤规则保留（期望收益按 0 计），非独立收益引擎。",
    }
    p3b = run_part3b()
    print("=== PART 3B: OVERNIGHT VS INTRADAY ===")
    print("Spot ETFs (CAGR% and break-even 1-way cost vs B&H):")
    for c, d in p3b["spot_etf"].items():
        print(f"  {c}: pre2015={d['pre_2015']} | post2016={d['post_2016']}")
    print("Spot A-share:")
    for c, d in p3b["spot_a"].items():
        print(f"  {c}: pre2015={d['pre_2015']} | post2016={d['post_2016']}")
    print("Country ETF Cross-Section Signal IC (main=2000-2015, hold=2016-2026):")
    for k, v in p3b["etf_cross_section_ic"].items():
        print(f"  {k:18s}: 1m={v['1m']} | 3m={v['3m']}")
    print("A-Share 10-Sector Cross-Section Signal IC (main=2006-2015, hold=2016-2026):")
    for k, v in p3b["a_sector_cross_section_ic"].items():
        print(f"  {k:18s}: 1m={v['1m']} | 3m={v['3m']}")

    p3c = run_part3c()
    print("\n=== PART 3C: ENGINE ④ PANIC WASHOUT & CROWDING TOP WARNING ===")
    for k, v in p3c["panic_washout"].items():
        print(f"  {k:24s}: triggers={v['triggers']} stab={v['stab_entered']} delay={v['median_stab_delay_days']}d")
        print(f"    immediate : {v['immediate_entry']}")
        print(f"    stabilized: {v['stabilized_entry']}")
    print("SW Crowding Top Warning:")
    for lvl, ldat in p3c["sw_crowding_top_warning"].items():
        print(f"  --- {lvl} ---")
        for wl, wd in ldat.items():
            print(f"    {wl}: crowded={wd['crowded']} | non_crowded={wd['non_crowded']}")

    out_path.write_text(
        json.dumps({"part3a_d54_settled": d54_settled, "part3b_overnight_intraday": p3b, "part3c_panic_and_crowding": p3c}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
