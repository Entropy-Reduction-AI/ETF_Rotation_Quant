"""Step 1 Probe 2: Engine ② Nonlinear / High-MI Factor Dissection + Regime Gating + Global Country ETF Breadth.

Uses PR #406 datasets (french-industry/, sw-industry/, country-etf/). Strictly pure Python 3.12 stdlib.
Outputs results/v7-step1-exploration/probe2.json by default.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import math
import os
import pathlib
import sys
import zipfile
from collections import defaultdict
from statistics import mean, median, stdev

REPO = pathlib.Path(__file__).resolve().parents[2]
PR406 = pathlib.Path(os.environ.get("V7_RESEARCH_DIR") or (REPO / "data" / "research"))
OUT_JSON = REPO / "results" / "v7-step1-exploration" / "probe2.json"


# ---------- Core Pure-Python Stats Helpers ----------

def rank_list(vals: list[float]) -> list[float]:
    """Pandas-style average-tie ranking (1..N)."""
    n = len(vals)
    indexed = sorted(range(n), key=lambda i: vals[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[indexed[j + 1]] == vals[indexed[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k]] = avg_r
        i = j + 1
    return ranks


def rank_first_desc(vals: list[float]) -> list[int]:
    """Descending rank (1..N) breaking ties deterministically by index (matches pandas rank(ascending=False, method='first'))."""
    order = sorted(range(len(vals)), key=lambda i: (-vals[i], i))
    r = [0] * len(vals)
    for pos, idx in enumerate(order):
        r[idx] = pos + 1
    return r


def pearson_corr(x: list[float], y: list[float]) -> float | None:
    n = len(x)
    if n < 2:
        return None
    mx = sum(x) / n
    my = sum(y) / n
    dx = [a - mx for a in x]
    dy = [b - my for b in y]
    vx = sum(a * a for a in dx)
    vy = sum(b * b for b in dy)
    den = math.sqrt(vx * vy)
    if den <= 1e-15:
        return None
    return sum(a * b for a, b in zip(dx, dy)) / den


def spearman_corr(x: list[float], y: list[float]) -> float | None:
    return pearson_corr(rank_list(x), rank_list(y))


def stats_summary(xs: list[float]) -> dict:
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": None, "t": None, "pos_pct": None}
    mu = sum(xs) / n
    sd = math.sqrt(sum((v - mu) ** 2 for v in xs) / (n - 1))
    t = (mu / sd * math.sqrt(n)) if sd > 1e-15 else 0.0
    pos = 100.0 * sum(1 for v in xs if v > 0) / n
    return {"n": n, "mean": round(mu, 4), "t": round(t, 2), "pos_pct": round(pos, 1)}


def cum_fwd_returns(ret_matrix: list[list[float | None]], horizon: int) -> list[list[float | None]]:
    """At row m, return cumulative product of returns from m+1 .. m+horizon (all must be valid)."""
    T = len(ret_matrix)
    C = len(ret_matrix[0])
    out: list[list[float | None]] = [[None] * C for _ in range(T)]
    for m in range(T - horizon):
        row = out[m]
        for c in range(C):
            prod = 1.0
            ok = True
            for h in range(1, horizon + 1):
                v = ret_matrix[m + h][c]
                if v is None or v <= -1.0:
                    ok = False
                    break
                prod *= 1.0 + v
            if ok:
                row[c] = prod - 1.0
    return out


def compute_ic_and_horizons(
    months: list[str],
    signal: list[list[float | None]],
    rets: list[list[float | None]],
    min_names: int,
    horizons: tuple[int, ...] = (1, 3, 6, 12),
    win_main: tuple[str, str] = ("1927-07", "2015-12"),
    win_hold: tuple[str, str] = ("2016-01", "2026-10"),
) -> dict:
    T = len(months)
    C = len(rets[0])
    res = {"main": {}, "holdout": {}}
    for h in horizons:
        fwd = cum_fwd_returns(rets, h)
        ics_main: list[float] = []
        ics_main_nonoverlap: list[float] = []
        ics_hold: list[float] = []
        ics_hold_nonoverlap: list[float] = []
        for m in range(T - h):
            pred_ym = months[m + 1]  # Fable indexes 1m prediction by m+1; align window start by m+1
            end_ym = months[m + h]
            xs, ys = [], []
            for c in range(C):
                sv = signal[m][c]
                fv = fwd[m][c]
                if sv is not None and fv is not None and math.isfinite(sv) and math.isfinite(fv):
                    xs.append(sv)
                    ys.append(fv)
            if len(xs) < min_names:
                continue
            ic = spearman_corr(xs, ys)
            if ic is None:
                continue
            if win_main[0] <= end_ym <= win_main[1] and pred_ym >= win_main[0]:
                ics_main.append(ic)
                if (m % h) == 0:
                    ics_main_nonoverlap.append(ic)
            elif win_hold[0] <= end_ym <= win_hold[1] and pred_ym >= win_hold[0]:
                ics_hold.append(ic)
                if (m % h) == 0:
                    ics_hold_nonoverlap.append(ic)

        sm = stats_summary(ics_main)
        sm_no = stats_summary(ics_main_nonoverlap)
        sh = stats_summary(ics_hold)
        res["main"][f"{h}m"] = {**sm, "nonoverlap_t": sm_no["t"], "nonoverlap_n": sm_no["n"]}
        res["holdout"][f"{h}m"] = sh
    return res


def tertile_3x3_analysis(
    months: list[str],
    signal: list[list[float | None]],
    rets: list[list[float | None]],
    min_names: int,
    span: tuple[str, str],
) -> dict:
    """Exact 3x3 Signal Tertile x Next-Month Return Tertile contingency matrix + MI (mbit) + tail metrics."""
    T = len(months)
    C = len(rets[0])
    counts = [[0, 0, 0] for _ in range(3)]  # row = sig tertile (0=Bottom/T1, 1=Mid/T2, 2=Top/T3), col = ret tertile
    excess_by_sig = [[], [], []]  # relative to cross-sectional equal-weight mean that month
    raw_by_sig = [[], [], []]
    total_obs = 0

    for m in range(T - 1):
        pred_ym = months[m + 1]
        if not (span[0] <= pred_ym <= span[1]):
            continue
        cols = []
        svs = []
        fvs = []
        for c in range(C):
            s = signal[m][c]
            f = rets[m + 1][c]
            if s is not None and f is not None and math.isfinite(s) and math.isfinite(f):
                cols.append(c)
                svs.append(s)
                fvs.append(f)
        n = len(cols)
        if n < min_names:
            continue

        rs = rank_list(svs)
        rf = rank_list(fvs)
        ew_m = sum(fvs) / n

        bucket_rets = [[], [], []]
        for idx in range(n):
            ts = min(2, max(0, math.ceil(rs[idx] / n * 3.0) - 1))
            tf = min(2, max(0, math.ceil(rf[idx] / n * 3.0) - 1))
            counts[ts][tf] += 1
            total_obs += 1
            bucket_rets[ts].append(fvs[idx])
        for b in range(3):
            if bucket_rets[b]:
                mean_b = sum(bucket_rets[b]) / len(bucket_rets[b])
                raw_by_sig[b].append(mean_b)
                excess_by_sig[b].append(mean_b - ew_m)

    # Mutual information in millibits
    row_sums = [sum(r) for r in counts]
    col_sums = [sum(counts[r][c] for r in range(3)) for c in range(3)]
    mi = 0.0
    if total_obs > 0:
        for i in range(3):
            for j in range(3):
                if counts[i][j] > 0:
                    pij = counts[i][j] / total_obs
                    pi = row_sums[i] / total_obs
                    pj = col_sums[j] / total_obs
                    mi += pij * math.log2(pij / (pi * pj))
    mbit = round(mi * 1000.0, 2)

    # Conditional probabilities P(ret tertile | sig tertile) in %
    cond_prob_pct = []
    for i in range(3):
        rs = row_sums[i] if row_sums[i] > 0 else 1
        cond_prob_pct.append([round(100.0 * counts[i][j] / rs, 2) for j in range(3)])

    tier_stats = []
    labels = ["Bottom_1/3", "Middle_1/3", "Top_1/3"]
    for b in range(3):
        ex = excess_by_sig[b]
        rw = raw_by_sig[b]
        srw = sorted(rw)
        p5 = srw[max(0, int(0.05 * len(srw)))] if srw else 0.0
        vol_b = (math.sqrt(sum((v - mean(rw)) ** 2 for v in rw) / (len(rw) - 1) * 12.0) * 100.0) if len(rw) > 1 else 0.0
        tier_stats.append({
            "tier": labels[b],
            "ann_excess_vs_ew_pct": round(mean(ex) * 12.0 * 100.0, 2) if ex else None,
            "ann_raw_mean_pct": round(mean(rw) * 12.0 * 100.0, 2) if rw else None,
            "ann_vol_pct": round(vol_b, 2),
            "worst_5pct_month_pct": round(p5 * 100.0, 2),
        })

    return {
        "obs": total_obs,
        "mi_mbit": mbit,
        "cond_prob_pct_rows_BottomMidTop_cols_LoseMidWin": cond_prob_pct,
        "tier_stats": tier_stats,
    }


def eval_monthly_portfolio(
    months: list[str],
    monthly_rets: list[float],
    rf_series: list[float] | None = None,
    ref_vol: float | None = None,
    turns: list[float] | None = None,
    calm_flags: list[bool] | None = None,
) -> dict:
    n = len(monthly_rets)
    nav = 1.0
    peak = 1.0
    mdd = 0.0
    by_yr: dict[str, float] = {}
    for ym, r in zip(months, monthly_rets):
        nav *= 1.0 + r
        if nav > peak:
            peak = nav
        mdd = min(mdd, nav / peak - 1.0)
        y = ym[:4]
        by_yr[y] = by_yr.get(y, 1.0) * (1.0 + r)

    yrs = n / 12.0
    cagr = nav ** (1.0 / yrs) - 1.0
    mu = sum(monthly_rets) / n
    var = sum((r - mu) ** 2 for r in monthly_rets) / (n - 1)
    vol = math.sqrt(var * 12.0)

    if rf_series is not None:
        ex_list = [r - rf for r, rf in zip(monthly_rets, rf_series)]
        mu_ex = sum(ex_list) / n
        sd_ex = math.sqrt(sum((e - mu_ex) ** 2 for e in ex_list) / (n - 1))
        sharpe = (mu_ex * 12.0) / (sd_ex * math.sqrt(12.0)) if sd_ex > 1e-12 else 0.0
    else:
        sharpe = (mu * 12.0 - 0.025) / vol if vol > 1e-12 else 0.0

    eq_vol_cagr = None
    if ref_vol is not None and vol > 1e-12:
        k = ref_vol / vol
        rf_list = rf_series if rf_series is not None else [0.025 / 12.0] * n
        enav = 1.0
        for r, rf in zip(monthly_rets, rf_list):
            enav *= max(1e-6, 1.0 + rf + k * (r - rf))
        eq_vol_cagr = round((enav ** (1.0 / yrs) - 1.0) * 100.0, 2)

    yearly_r = {y: v - 1.0 for y, v in by_yr.items()}
    worst_yr = min(yearly_r.items(), key=lambda kv: kv[1])

    out = {
        "months": n,
        "cagr_pct": round(cagr * 100.0, 2),
        "vol_pct": round(vol * 100.0, 2),
        "sharpe": round(sharpe, 2),
        "eq_vol_cagr_pct": eq_vol_cagr,
        "mdd_pct": round(mdd * 100.0, 2),
        "worst_year": f"{worst_yr[0]} ({worst_yr[1]*100:+.1f}%)",
    }
    if turns is not None and turns:
        out["avg_monthly_turnover_pct"] = round(100.0 * sum(turns) / len(turns), 1)
    if calm_flags is not None:
        calm_r = [r for r, c in zip(monthly_rets, calm_flags) if c]
        str_r = [r for r, c in zip(monthly_rets, calm_flags) if not c]
        out["calm_ann_mean_pct"] = round(mean(calm_r) * 12.0 * 100.0, 2) if calm_r else None
        out["stress_ann_mean_pct"] = round(mean(str_r) * 12.0 * 100.0, 2) if str_r else None
    return out


# ---------- Signal Generators ----------

def calc_mom(rets: list[list[float | None]], lookback: int = 12, skip: int = 1) -> list[list[float | None]]:
    """Matches factor_cards.trailing(returns, lookback-skip, skip)."""
    T, C = len(rets), len(rets[0])
    win = lookback - skip
    out = [[None] * C for _ in range(T)]
    for m in range(lookback - 1, T):
        for c in range(C):
            s = 0.0
            ok = True
            for k in range(m - skip - win + 1, m - skip + 1):
                v = rets[k][c]
                if v is None or v <= -1.0:
                    ok = False
                    break
                s += math.log1p(v)
            if ok:
                out[m][c] = s
    return out


def calc_lowvol(rets: list[list[float | None]], window: int = 36) -> list[list[float | None]]:
    T, C = len(rets), len(rets[0])
    out = [[None] * C for _ in range(T)]
    for m in range(window - 1, T):
        for c in range(C):
            sl = [rets[k][c] for k in range(m - window + 1, m + 1)]
            if all(v is not None for v in sl):
                mu = sum(sl) / window
                var = sum((v - mu) ** 2 for v in sl) / (window - 1)
                out[m][c] = -math.sqrt(var)
    return out


# ---------- Part 2A: French 49 Industries ----------

def load_french_block(zip_name: str, title: str | None, width: int, scale: float = 1.0):
    with zipfile.ZipFile(PR406 / "french-industry" / zip_name) as zf:
        lines = zf.read(zf.namelist()[0]).decode("latin-1").splitlines()
    start = 0 if title is None else next(i for i, l in enumerate(lines) if title in l) + 1
    while not lines[start].startswith(","):
        start += 1
    cols = [c.strip() for c in lines[start].split(",")[1:]]
    data: dict[str, list[float | None]] = {}
    i = start + 1
    while i < len(lines):
        parts = [p.strip() for p in lines[i].split(",")]
        key = parts[0]
        if not (key.isdigit() and len(key) == width):
            break
        row = []
        for x in parts[1:]:
            val = float(x)
            row.append(None if val <= -99.0 else val * scale)
        k_fmt = f"{key[:4]}-{key[4:6]}" if width == 6 else key
        data[k_fmt] = row
        i += 1
    return cols, data


def run_part2a_french() -> dict:
    cols, m_dict = load_french_block("49_Industry_Portfolios_CSV.zip", "Average Value Weighted Returns -- Monthly", 6, 0.01)
    _, be_dict = load_french_block("49_Industry_Portfolios_CSV.zip", "Sum of BE / Sum of ME", 4, 1.0)
    fcols, f_dict = load_french_block("F-F_Research_Data_Factors_CSV.zip", None, 6, 0.01)
    mktrf_idx = fcols.index("Mkt-RF")
    rf_idx = fcols.index("RF")

    months = sorted(set(m_dict) & set(f_dict))
    rets = [m_dict[m] for m in months]
    mkt = [f_dict[m][mktrf_idx] + f_dict[m][rf_idx] for m in months]
    rf = [f_dict[m][rf_idx] for m in months]
    T, C = len(months), len(cols)

    mom = calc_mom(rets, 12, 1)
    lv36 = calc_lowvol(rets, 36)

    # VALUE (log BE/ME): year y (June of y -> May of y+1)
    val_sig = [[None] * C for _ in range(T)]
    for m_idx, ym in enumerate(months):
        yr = int(ym[:4])
        mo = int(ym[5:7])
        ref_yr = str(yr if mo >= 6 else yr - 1)
        if ref_yr in be_dict:
            row = be_dict[ref_yr]
            for c in range(C):
                if row[c] is not None and row[c] > 0:
                    val_sig[m_idx][c] = math.log(row[c])

    # Sanity check vs Fable (1927-07 .. 2015-12)
    mom_ic_full = compute_ic_and_horizons(months, mom, rets, 20, (1, 3, 6, 12), ("1927-07", "2015-12"), ("2016-01", "2026-10"))
    lv_ic_full = compute_ic_and_horizons(months, lv36, rets, 20, (1, 3, 6, 12), ("1927-07", "2015-12"), ("2016-01", "2026-10"))
    val_ic_full = compute_ic_and_horizons(months, val_sig, rets, 20, (1, 3, 6, 12), ("1927-07", "2015-12"), ("2016-01", "2026-10"))

    mom_3x3 = tertile_3x3_analysis(months, mom, rets, 20, ("1927-07", "2015-12"))
    lv_3x3 = tertile_3x3_analysis(months, lv36, rets, 20, ("1927-07", "2015-12"))

    # Strictly causal Regime-Conditional Portfolios on common valid window (1929-07 .. 2015-12 & 2016-01 .. 2026-10)
    # stress_m = (trailing 12m mkt return < 0) OR (trailing 6m mkt vol > expanding median vol of trailing 6m vols)
    mkt_12m = [None] * T
    mkt_v6 = [None] * T
    stress_m = [False] * T
    hist_v6: list[float] = []
    for m in range(T):
        if m >= 11:
            p = 1.0
            for k in range(m - 11, m + 1):
                p *= 1.0 + mkt[k]
            mkt_12m[m] = p - 1.0
        if m >= 5:
            sl = mkt[m - 5 : m + 1]
            mu = sum(sl) / 6.0
            v6 = math.sqrt(sum((x - mu) ** 2 for x in sl) / 5.0)
            mkt_v6[m] = v6
            hist_v6.append(v6)
        if mkt_12m[m] is not None and len(hist_v6) >= 24:
            med_v = median(hist_v6)
            stress_m[m] = (mkt_12m[m] < 0.0) or (mkt_v6[m] > med_v)

    # Simulate Top 1/3 equal-weight strategies month by month (predict m+1 using signal at m)
    def run_top_third(mode: str, start_ym: str, end_ym: str, cost: float = 0.0005):
        p_months, p_rets, p_rf, p_mkt, p_turns, p_calm = [], [], [], [], [], []
        prev_w = [0.0] * C
        for m in range(T - 1):
            pred_ym = months[m + 1]
            if not (start_ym <= pred_ym <= end_ym):
                continue
            # Common valid pool where both MOM and LV36 and next-month return exist
            valid_idx = [
                c for c in range(C)
                if mom[m][c] is not None and lv36[m][c] is not None and rets[m + 1][c] is not None
            ]
            if len(valid_idx) < 20:
                continue
            k = len(valid_idx) // 3
            calm = not stress_m[m]

            w_tgt = [0.0] * C
            if mode == "EW":
                for c in valid_idx:
                    w_tgt[c] = 1.0 / len(valid_idx)
            elif mode == "MOM":
                rm = rank_first_desc([mom[m][c] for c in valid_idx])
                for pos, c in enumerate(valid_idx):
                    if rm[pos] <= k:
                        w_tgt[c] = 1.0 / k
            elif mode == "LOWVOL":
                rl = rank_first_desc([lv36[m][c] for c in valid_idx])
                for pos, c in enumerate(valid_idx):
                    if rl[pos] <= k:
                        w_tgt[c] = 1.0 / k
            elif mode == "STATIC_50_50":
                rm = rank_first_desc([mom[m][c] for c in valid_idx])
                rl = rank_first_desc([lv36[m][c] for c in valid_idx])
                for pos, c in enumerate(valid_idx):
                    if rm[pos] <= k:
                        w_tgt[c] += 0.5 / k
                    if rl[pos] <= k:
                        w_tgt[c] += 0.5 / k
            elif mode == "REGIME_GATED":
                scores = [mom[m][c] if calm else lv36[m][c] for c in valid_idx]
                rg = rank_first_desc(scores)
                for pos, c in enumerate(valid_idx):
                    if rg[pos] <= k:
                        w_tgt[c] = 1.0 / k

            one_way_to = 0.5 * sum(abs(w_tgt[c] - prev_w[c]) for c in range(C))
            fee = 2.0 * cost * one_way_to
            gross = sum(w_tgt[c] * rets[m + 1][c] for c in valid_idx)
            net = (1.0 + gross) * (1.0 - fee) - 1.0

            # Drift prev_w inside month m+1
            denom = 1.0 + gross
            prev_w = [(w_tgt[c] * (1.0 + (rets[m + 1][c] or 0.0)) / denom) if denom != 0 else 0.0 for c in range(C)]

            p_months.append(pred_ym)
            p_rets.append(net)
            p_rf.append(rf[m + 1])
            p_mkt.append(mkt[m + 1])
            p_turns.append(one_way_to)
            p_calm.append(calm)

        return p_months, p_rets, p_rf, p_mkt, p_turns, p_calm

    portfolios = {}
    for wlabel, s_ym, e_ym in [("main_1929_2015", "1929-07", "2015-12"), ("holdout_2016_2026", "2016-01", "2026-10")]:
        pm, _, prf, pmkt, _, pcalm = run_top_third("EW", s_ym, e_ym)
        m_stats = eval_monthly_portfolio(pm, pmkt, prf, turns=None, calm_flags=pcalm)
        ref_vol = m_stats["vol_pct"] / 100.0
        wdict = {"Market": eval_monthly_portfolio(pm, pmkt, prf, ref_vol=ref_vol, calm_flags=pcalm)}
        for mode in ("EW", "MOM", "LOWVOL", "STATIC_50_50", "REGIME_GATED"):
            m_l, r_l, rf_l, _, to_l, c_l = run_top_third(mode, s_ym, e_ym)
            wdict[mode] = eval_monthly_portfolio(m_l, r_l, rf_l, ref_vol=ref_vol, turns=to_l, calm_flags=c_l)
        portfolios[wlabel] = wdict

    return {
        "sanity_mom_1m_ic_main": mom_ic_full["main"]["1m"],
        "sanity_lowvol_3x3_mi_mbit": lv_3x3["mi_mbit"],
        "ic_horizons": {"MOM": mom_ic_full, "LOWVOL": lv_ic_full, "VALUE": val_ic_full},
        "tertile_3x3": {"MOM": mom_3x3, "LOWVOL": lv_3x3},
        "regime_portfolios": portfolios,
    }


# ---------- Part 2B: Shenwan L1 & L2 ----------

def load_sw_level(level: str):
    path = PR406 / "sw-industry" / f"{level}.csv"
    raw_rows = []
    with path.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            raw_rows.append(row)

    ym_set = sorted({r["发布日期"][:7] for r in raw_rows})
    # Build continuous monthly grid
    y0, m0 = int(ym_set[0][:4]), int(ym_set[0][5:7])
    y1, m1 = int(ym_set[-1][:4]), int(ym_set[-1][5:7])
    months = []
    cy, cm = y0, m0
    while (cy, cm) <= (y1, m1):
        months.append(f"{cy:04d}-{cm:02d}")
        cm += 1
        if cm > 12:
            cm = 1
            cy += 1

    codes = sorted({str(r["指数代码"]) for r in raw_rows})
    m_idx = {ym: i for i, ym in enumerate(months)}
    c_idx = {c: i for i, c in enumerate(codes)}
    T, C = len(months), len(codes)

    def make_grid():
        return [[None] * C for _ in range(T)]

    pct = make_grid()
    dy = make_grid()
    pb = make_grid()
    turn = make_grid()
    share = make_grid()

    for r in raw_rows:
        i = m_idx[r["发布日期"][:7]]
        j = c_idx[str(r["指数代码"])]
        def pf(k):
            v = r.get(k, "")
            if v is None or v.strip() == "":
                return None
            x = float(v)
            return x if math.isfinite(x) else None
        pct[i][j] = pf("涨跌幅")
        dy[i][j] = pf("股息率")
        pb[i][j] = pf("市净率")
        turn[i][j] = pf("换手率")
        share[i][j] = pf("成交额占比")

    # Monthly total return = pct/100 + dy_{t-1}/1200
    rets = make_grid()
    for i in range(T):
        for j in range(C):
            if pct[i][j] is not None:
                carry = (dy[i - 1][j] / 1200.0) if (i > 0 and dy[i - 1][j] is not None) else 0.0
                rets[i][j] = pct[i][j] / 100.0 + carry

    # Yearly max industry count audit
    by_year_max: dict[str, int] = {}
    for i, ym in enumerate(months):
        cnt = sum(1 for v in rets[i] if v is not None)
        yr = ym[:4]
        by_year_max[yr] = max(by_year_max.get(yr, 0), cnt)

    # Market EW monthly return
    mkt = []
    for i in range(T):
        vals = [v for v in rets[i] if v is not None]
        mkt.append(sum(vals) / len(vals) if vals else None)

    return months, codes, rets, mkt, dy, pb, turn, share, by_year_max


def run_part2b_sw() -> dict:
    out = {}
    for level, min_n in [("level1", 12), ("level2", 20)]:
        months, codes, rets, mkt, dy, pb, turn, share, cnt_by_yr = load_sw_level(level)
        T, C = len(months), len(codes)

        mom = calc_mom(rets, 12, 1)
        lv12 = calc_lowvol(rets, 12)
        lv24 = calc_lowvol(rets, 24)

        bp = [[None] * C for _ in range(T)]
        abturn = [[None] * C for _ in range(T)]
        for i in range(T):
            for j in range(C):
                if pb[i][j] is not None and pb[i][j] > 0:
                    bp[i][j] = -math.log(pb[i][j])
                if i >= 11 and turn[i][j] is not None and turn[i][j] > 0:
                    sl = [turn[k][j] for k in range(i - 11, i + 1)]
                    if all(v is not None and v > 0 for v in sl):
                        abturn[i][j] = -(turn[i][j] / (sum(sl) / 12.0))

        w_main = ("2002-01", "2019-12")
        w_hold = ("2020-01", "2026-11")
        sigs = {"MOM": mom, "BP": bp, "DY": dy, "ABTURN": abturn, "LOWVOL12": lv12, "LOWVOL24": lv24}
        ic_map = {k: compute_ic_and_horizons(months, s, rets, min_n, (1, 3, 6, 12), w_main, w_hold) for k, s in sigs.items()}

        t3x3 = {}
        if level == "level1":
            t3x3["BP"] = tertile_3x3_analysis(months, bp, rets, min_n, w_main)
            t3x3["MOM"] = tertile_3x3_analysis(months, mom, rets, min_n, w_main)
        else:
            t3x3["DY"] = tertile_3x3_analysis(months, dy, rets, min_n, w_main)
            t3x3["ABTURN"] = tertile_3x3_analysis(months, abturn, rets, min_n, w_main)

        res_lvl = {
            "industry_count_by_year_sample": {y: cnt_by_yr[y] for y in ("2000", "2005", "2010", "2013", "2014", "2019", "2021", "2025") if y in cnt_by_yr},
            "ic_horizons": ic_map,
            "tertile_3x3": t3x3,
        }

        if level == "level1":
            # Regime-gated test on SW L1: calm = mkt trailing 12m >= 0, stress = mkt trailing 12m < 0
            mkt_12m = [None] * T
            for i in range(11, T):
                sl = mkt[i - 11 : i + 1]
                if all(v is not None for v in sl):
                    p = 1.0
                    for v in sl:
                        p *= 1.0 + v
                    mkt_12m[i] = p - 1.0

            def run_sw_port(mode: str, span: tuple[str, str], cost: float = 0.0010):
                p_m, p_r, p_ew, p_to, p_calm = [], [], [], [], []
                prev_w = [0.0] * C
                for m in range(T - 1):
                    pred_ym = months[m + 1]
                    if not (span[0] <= pred_ym <= span[1]):
                        continue
                    valid = [c for c in range(C) if mom[m][c] is not None and dy[m][c] is not None and lv12[m][c] is not None and bp[m][c] is not None and rets[m + 1][c] is not None]
                    if len(valid) < min_n:
                        continue
                    k = len(valid) // 3
                    calm = (mkt_12m[m] >= 0.0) if mkt_12m[m] is not None else True
                    w_tgt = [0.0] * C
                    if mode == "SW_EW":
                        for c in valid:
                            w_tgt[c] = 1.0 / len(valid)
                    else:
                        if mode == "MOM":
                            sc = [mom[m][c] for c in valid]
                        elif mode == "DY":
                            sc = [dy[m][c] for c in valid]
                        elif mode == "LOWVOL12":
                            sc = [lv12[m][c] for c in valid]
                        elif mode == "BP":
                            sc = [bp[m][c] for c in valid]
                        elif mode == "REGIME_MOM_DY":
                            sc = [mom[m][c] if calm else dy[m][c] for c in valid]
                        elif mode == "REGIME_MOM_LV":
                            sc = [mom[m][c] if calm else lv12[m][c] for c in valid]
                        rg = rank_first_desc(sc)
                        for pos, c in enumerate(valid):
                            if rg[pos] <= k:
                                w_tgt[c] = 1.0 / k

                    one_way_to = 0.5 * sum(abs(w_tgt[c] - prev_w[c]) for c in range(C))
                    fee = 2.0 * cost * one_way_to
                    gross = sum(w_tgt[c] * rets[m + 1][c] for c in valid)
                    net = (1.0 + gross) * (1.0 - fee) - 1.0
                    denom = 1.0 + gross
                    prev_w = [(w_tgt[c] * (1.0 + (rets[m + 1][c] or 0.0)) / denom) if denom != 0 else 0.0 for c in range(C)]

                    p_m.append(pred_ym)
                    p_r.append(net)
                    p_ew.append(sum(rets[m + 1][c] for c in valid) / len(valid))
                    p_to.append(one_way_to)
                    p_calm.append(calm)
                return p_m, p_r, p_ew, p_to, p_calm

            sw_ports = {}
            for wlab, sp in [("main_2002_2019", w_main), ("holdout_2020_2026", w_hold)]:
                pm, _, pew, _, pcalm = run_sw_port("SW_EW", sp)
                ew_st = eval_monthly_portfolio(pm, pew, calm_flags=pcalm)
                ref_v = ew_st["vol_pct"] / 100.0
                wdict = {}
                for mode in ("SW_EW", "MOM", "DY", "LOWVOL12", "BP", "REGIME_MOM_DY", "REGIME_MOM_LV"):
                    ml, rl, _, tol, cl = run_sw_port(mode, sp)
                    wdict[mode] = eval_monthly_portfolio(ml, rl, ref_vol=ref_v, turns=tol, calm_flags=cl)
                sw_ports[wlab] = wdict
            res_lvl["regime_portfolios"] = sw_ports

        out[level] = res_lvl
    return out


# ---------- Part 2C: Global Country ETF Breadth ----------

def load_country_etf_monthly():
    cdir = PR406 / "country-etf"
    manifest = list(csv.DictReader((cdir / "manifest.csv").open("r", encoding="utf-8")))
    codes = [r["code"] for r in manifest if r["included"] == "True" and r["code"] not in ("SPY", "QQQ")]
    all_codes = ["SPY", "QQQ"] + codes

    month_close: dict[str, dict[str, float]] = defaultdict(dict)
    for code in all_codes:
        with (cdir / f"{code}.csv").open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                ym = row["date"][:7]
                val = float(row["adjclose"])
                month_close[ym][code] = val  # last date in month overwrites

    months = sorted(month_close)
    # Build monthly return matrix for country ETFs and SPY/QQQ
    spy_r: list[float | None] = [None] * len(months)
    qqq_r: list[float | None] = [None] * len(months)
    C = len(codes)
    rets: list[list[float | None]] = [[None] * C for _ in range(len(months))]

    for i in range(1, len(months)):
        pm, cm = months[i - 1], months[i]
        if "SPY" in month_close[pm] and "SPY" in month_close[cm]:
            spy_r[i] = month_close[cm]["SPY"] / month_close[pm]["SPY"] - 1.0
        if "QQQ" in month_close[pm] and "QQQ" in month_close[cm]:
            qqq_r[i] = month_close[cm]["QQQ"] / month_close[pm]["QQQ"] - 1.0
        for j, code in enumerate(codes):
            if code in month_close[pm] and code in month_close[cm]:
                rets[i][j] = month_close[cm][code] / month_close[pm][code] - 1.0
    return months, codes, rets, spy_r, qqq_r


def effective_bets(months: list[str], rets: list[list[float | None]], span: tuple[str, str]) -> dict:
    idx_m = [i for i, ym in enumerate(months) if span[0] <= ym <= span[1]]
    C = len(rets[0])
    # Include columns with >= 80% coverage inside span
    active_cols = [c for c in range(C) if sum(1 for i in idx_m if rets[i][c] is not None) >= 0.8 * len(idx_m)]
    corrs = []
    for a_pos in range(len(active_cols)):
        ca = active_cols[a_pos]
        for b_pos in range(a_pos + 1, len(active_cols)):
            cb = active_cols[b_pos]
            xs, ys = [], []
            for i in idx_m:
                va, vb = rets[i][ca], rets[i][cb]
                if va is not None and vb is not None:
                    xs.append(va)
                    ys.append(vb)
            if len(xs) >= 24:
                r = pearson_corr(xs, ys)
                if r is not None:
                    corrs.append(r)
    avg_rho = sum(corrs) / len(corrs) if corrs else 0.0
    n_act = len(active_cols)
    n_eff = n_act / (1.0 + (n_act - 1.0) * avg_rho) if n_act > 0 else 0.0
    return {"active_countries": n_act, "avg_pairwise_corr": round(avg_rho, 3), "n_eff": round(n_eff, 2)}


def run_part2c_countries() -> dict:
    months, codes, rets, spy_r, qqq_r = load_country_etf_monthly()
    T, C = len(months), len(codes)
    # 50/50 US monthly rebalanced proxy
    us50_r: list[float | None] = [None] * T
    for i in range(T):
        if spy_r[i] is not None and qqq_r[i] is not None:
            us50_r[i] = 0.5 * spy_r[i] + 0.5 * qqq_r[i]
        elif spy_r[i] is not None:
            us50_r[i] = spy_r[i]

    mom = calc_mom(rets, 12, 1)
    lv12 = calc_lowvol(rets, 12)

    # Strictly causal US regime from SPY
    spy_12m = [None] * T
    spy_v6 = [None] * T
    stress_m = [False] * T
    hist_v6 = []
    for i in range(T):
        if i >= 12 and all(spy_r[k] is not None for k in range(i - 11, i + 1)):
            p = 1.0
            for k in range(i - 11, i + 1):
                p *= 1.0 + spy_r[k]
            spy_12m[i] = p - 1.0
        if i >= 6 and all(spy_r[k] is not None for k in range(i - 5, i + 1)):
            sl = [spy_r[k] for k in range(i - 5, i + 1)]
            mu = sum(sl) / 6.0
            v6 = math.sqrt(sum((x - mu) ** 2 for x in sl) / 5.0)
            spy_v6[i] = v6
            hist_v6.append(v6)
        if spy_12m[i] is not None and len(hist_v6) >= 18:
            stress_m[i] = (spy_12m[i] < 0.0) or (spy_v6[i] > median(hist_v6))

    breadth = {
        "w_1999_2015": effective_bets(months, rets, ("1999-04", "2015-12")),
        "w_2016_2026": effective_bets(months, rets, ("2016-01", "2026-09")),
    }

    def run_cty_port(mode: str, span: tuple[str, str], cost: float = 0.0005):
        pm, pr, pspy, pus50, pto, pcalm = [], [], [], [], [], []
        prev_w = [0.0] * C
        for m in range(T - 1):
            pred_ym = months[m + 1]
            if not (span[0] <= pred_ym <= span[1]):
                continue
            valid = [c for c in range(C) if mom[m][c] is not None and lv12[m][c] is not None and rets[m + 1][c] is not None]
            if len(valid) < 9 or spy_r[m + 1] is None or us50_r[m + 1] is None:
                continue
            k = len(valid) // 3
            calm = not stress_m[m]
            w_tgt = [0.0] * C
            if mode == "EW":
                for c in valid:
                    w_tgt[c] = 1.0 / len(valid)
            else:
                if mode == "MOM":
                    sc = [mom[m][c] for c in valid]
                elif mode == "LOWVOL":
                    sc = [lv12[m][c] for c in valid]
                elif mode == "REGIME_GATED":
                    sc = [mom[m][c] if calm else lv12[m][c] for c in valid]
                rg = rank_first_desc(sc)
                for pos, c in enumerate(valid):
                    if rg[pos] <= k:
                        w_tgt[c] = 1.0 / k

            one_way_to = 0.5 * sum(abs(w_tgt[c] - prev_w[c]) for c in range(C))
            fee = 2.0 * cost * one_way_to
            gross = sum(w_tgt[c] * rets[m + 1][c] for c in valid)
            net = (1.0 + gross) * (1.0 - fee) - 1.0
            denom = 1.0 + gross
            prev_w = [(w_tgt[c] * (1.0 + (rets[m + 1][c] or 0.0)) / denom) if denom != 0 else 0.0 for c in range(C)]

            pm.append(pred_ym)
            pr.append(net)
            pspy.append(spy_r[m + 1])
            pus50.append(us50_r[m + 1])
            pto.append(one_way_to)
            pcalm.append(calm)
        return pm, pr, pspy, pus50, pto, pcalm

    ports = {}
    for wlab, sp in [("main_2000_2015", ("2000-04", "2015-12")), ("holdout_2016_2026", ("2016-01", "2026-09"))]:
        pm, _, pspy, pus50, _, pcalm = run_cty_port("EW", sp)
        us_st = eval_monthly_portfolio(pm, pus50, calm_flags=pcalm)
        ref_v = us_st["vol_pct"] / 100.0
        wdict = {
            "SPY": eval_monthly_portfolio(pm, pspy, ref_vol=ref_v, calm_flags=pcalm),
            "US_50_50": eval_monthly_portfolio(pm, pus50, ref_vol=ref_v, calm_flags=pcalm),
        }
        for mode in ("EW", "MOM", "LOWVOL", "REGIME_GATED"):
            ml, rl, _, _, tol, cl = run_cty_port(mode, sp)
            wdict[mode] = eval_monthly_portfolio(ml, rl, ref_vol=ref_v, turns=tol, calm_flags=cl)
        ports[wlab] = wdict

    return {"breadth": breadth, "ic_mom_1999_2015": compute_ic_and_horizons(months, mom, rets, 12, (1, 3, 6, 12), ("2000-04", "2015-12"), ("2016-01", "2026-09")), "portfolios": ports}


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
    parser = argparse.ArgumentParser(description="Step 1 Probe 2: Nonlinear Factors, Regime Gating, and 33-Country Breadth")
    parser.add_argument("--research-dir", type=pathlib.Path, default=PR406, help="Directory containing french-industry/, sw-industry/, country-etf/")
    parser.add_argument("--out", type=pathlib.Path, default=OUT_JSON, help="Output JSON path")
    args = parser.parse_args()
    PR406 = args.research_dir.resolve()
    validate_research_dir(PR406, ("french-industry", "sw-industry", "country-etf"))
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    p2a = run_part2a_french()
    print("=== PART 2A: FRENCH 49 SANITY & NONLINEAR ===")
    print("MOM 1m IC (1927-2015, expect ~0.0740):", p2a["sanity_mom_1m_ic_main"])
    print("LOWVOL 3x3 MI mbit (expect ~10.65):", p2a["sanity_lowvol_3x3_mi_mbit"])
    print("LOWVOL 3x3 cond prob (rows Bottom/Mid/Top, cols Lose/Mid/Win):", p2a["tertile_3x3"]["LOWVOL"]["cond_prob_pct_rows_BottomMidTop_cols_LoseMidWin"])
    print("LOWVOL tier stats:", p2a["tertile_3x3"]["LOWVOL"]["tier_stats"])
    print("MOM 3x3 cond prob:", p2a["tertile_3x3"]["MOM"]["cond_prob_pct_rows_BottomMidTop_cols_LoseMidWin"])
    print("Horizons 1927-2015:")
    for fk in ("MOM", "LOWVOL", "VALUE"):
        print(" ", fk, p2a["ic_horizons"][fk]["main"])
    print("French Regime Portfolios:")
    for wl, wd in p2a["regime_portfolios"].items():
        print(" ", wl)
        for k, v in wd.items():
            print(f"    {k:13s}: CAGR={v['cagr_pct']:5.2f}% Vol={v['vol_pct']:5.2f}% Sh={v['sharpe']:4.2f} EqV={v.get('eq_vol_cagr_pct')} MDD={v['mdd_pct']:6.2f}% Calm={v['calm_ann_mean_pct']} Stress={v['stress_ann_mean_pct']}")

    p2b = run_part2b_sw()
    print("\n=== PART 2B: SHENWAN L1 & L2 ===")
    for lvl in ("level1", "level2"):
        print(f"--- {lvl} --- counts={p2b[lvl]['industry_count_by_year_sample']}")
        for fk, fdat in p2b[lvl]["ic_horizons"].items():
            print(f"  {fk:8s} main={fdat['main']}  hold={fdat['holdout']}")
    print("SW L1 BP 3x3:", p2b["level1"]["tertile_3x3"]["BP"])
    print("SW L1 Regime Portfolios:")
    for wl, wd in p2b["level1"]["regime_portfolios"].items():
        print(" ", wl)
        for k, v in wd.items():
            print(f"    {k:15s}: CAGR={v['cagr_pct']:5.2f}% Vol={v['vol_pct']:5.2f}% Sh={v['sharpe']:4.2f} EqV={v.get('eq_vol_cagr_pct')} MDD={v['mdd_pct']:6.2f}% TO={v.get('avg_monthly_turnover_pct')}% Calm={v['calm_ann_mean_pct']} Stress={v['stress_ann_mean_pct']}")

    p2c = run_part2c_countries()
    print("\n=== PART 2C: 33 COUNTRY ETFs ===")
    print("Breadth:", p2c["breadth"])
    print("MOM IC:", p2c["ic_mom_1999_2015"])
    for wl, wd in p2c["portfolios"].items():
        print(" ", wl)
        for k, v in wd.items():
            print(f"    {k:13s}: CAGR={v['cagr_pct']:5.2f}% Vol={v['vol_pct']:5.2f}% Sh={v['sharpe']:4.2f} EqV={v.get('eq_vol_cagr_pct')} MDD={v['mdd_pct']:6.2f}%")

    out_path.write_text(json.dumps({"part2a_french49": p2a, "part2b_sw": p2b, "part2c_countries": p2c}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
