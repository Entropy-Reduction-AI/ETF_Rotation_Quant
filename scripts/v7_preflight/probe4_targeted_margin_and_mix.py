"""Step 2A Probe 4: Counter-Argument Stress Test on Asymmetric Equity Margin Overlay & Growth-Tilted Cross-Asset Mix.

Addresses Red-Team Targets #2, #3, #4 (zero parameter tuning; standard literature defaults only):
  - Part A: Long-history causal test (1928-2025 ^GSPC raw & +2%/yr proxy, 1965-2025 ^N225, 1987-2025 ^HSI,
            and 2006-2026 RMB 50/50 US TR) comparing BH_1.0x, STATIC_1.3x, STATIC_1.5x,
            Moreira-Muir VM_SYMMETRIC [0.5x..1.5x], and ASYM_OVERLAY [1.0x..1.5x] (never deleverages core < 1.0x).
  - Part B: 7-World synthetic stress test (400 paths x 10 yrs, seed=20261215), adding W7 (1970s/2022 Bond Bear & Stagflation),
            comparing US_50_50, Arch1_Balanced (1.0x), Arch2_GrowthCore (1.0x), Arch2_FullCore_1.3x,
            and Arch2_EquityOnly_AsymOverlay (1.0x base + [0..+0.40x] US equity-only low-vol overlay).

Strictly pure Python 3.12 stdlib. Read-only on repository inputs.
Outputs results/v7-step1-exploration/probe4.json by default.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
from statistics import mean, median

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT_JSON = REPO / "results" / "v7-step1-exploration" / "probe4.json"
LONG_HIST_DIR = REPO / "data" / "research" / "long-history" / "raw"
RETURNS_CSV = REPO / "results" / "v6" / "oneshot" / "returns-daily.csv"

RF_ANNUAL = 0.025


def percentile_sorted(xs_sorted: list[float], p: float) -> float:
    if not xs_sorted:
        return 0.0
    if len(xs_sorted) == 1:
        return xs_sorted[0]
    pos = max(0.0, min(1.0, p)) * (len(xs_sorted) - 1)
    lo = int(math.floor(pos))
    hi = min(len(xs_sorted) - 1, lo + 1)
    frac = pos - lo
    return xs_sorted[lo] * (1.0 - frac) + xs_sorted[hi] * frac


# ==============================================================================
# PART A: Long-History Asymmetric Margin Overlay vs Symmetric Vol-Managed
# ==============================================================================

def load_long_hist_returns(
    ticker: str,
    end_date: str = "2025-12-31",
    annual_div_proxy: float = 0.0,
) -> tuple[list[str], list[float]]:
    path = LONG_HIST_DIR / f"{ticker}.csv"
    rows: list[tuple[str, float]] = []
    with path.open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            d = (row.get("date") or "").strip()
            cs = (row.get("close") or "").strip()
            if not d or not cs or d > end_date:
                continue
            try:
                c = float(cs)
            except ValueError:
                continue
            if not math.isfinite(c) or c <= 0.0:
                continue
            rows.append((d, c))

    rows.sort(key=lambda x: x[0])
    div_d = annual_div_proxy / 252.0
    dates: list[str] = []
    rets: list[float] = []
    for i in range(1, len(rows)):
        d = rows[i][0]
        r_p = rows[i][1] / rows[i - 1][1] - 1.0
        r_tot = (1.0 + r_p) * (1.0 + div_d) - 1.0 if div_d != 0.0 else r_p
        dates.append(d)
        rets.append(r_tot)
    return dates, rets


def load_rmb_us50_returns() -> tuple[list[str], list[float]]:
    """Reconstruct daily RMB total return of 50% SPX TR + 50% NDX TR (monthly rebalanced)."""
    dates: list[str] = []
    c_col: list[float] = []
    s_col: list[float] = []
    bm_same: list[float] = []
    with RETURNS_CSV.open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            dates.append(row["date"])
            c_col.append(float(row["沪深300全收益"]))
            s_col.append(float(row["标普500全收益"]))
            bm_same.append(float(row["BM-同仓位"]))

    # Reconstruct NDX daily returns exactly as in probe1
    ndx: list[float] = []
    hc, hn, hs = 0.40, 0.30, 0.30
    prev_ym = None
    for t, d in enumerate(dates):
        ym = d[:7]
        if prev_ym is None or ym != prev_ym:
            hc, hn, hs = 0.40, 0.30, 0.30
        n_r = (bm_same[t] - hc * c_col[t] - hs * s_col[t]) / hn
        ndx.append(n_r)
        port_r = bm_same[t]
        denom = 1.0 + port_r
        hc = hc * (1.0 + c_col[t]) / denom
        hn = hn * (1.0 + n_r) / denom
        hs = hs * (1.0 + s_col[t]) / denom
        prev_ym = ym

    # Monthly rebalanced 50% SPX + 50% NDX
    w_s, w_n = 0.50, 0.50
    us50: list[float] = []
    prev_ym = None
    for t, d in enumerate(dates):
        ym = d[:7]
        if prev_ym is None or ym != prev_ym:
            w_s, w_n = 0.50, 0.50
        r = w_s * s_col[t] + w_n * ndx[t]
        us50.append(r)
        denom = 1.0 + r
        w_s = w_s * (1.0 + s_col[t]) / denom
        w_n = w_n * (1.0 + ndx[t]) / denom
        prev_ym = ym
    return dates, us50


def run_single_asset_margin_rules(
    dates: list[str],
    rets: list[float],
    rate: float = 0.05,
    cost: float = 0.0010,
) -> dict[str, dict]:
    """Run 5 fixed causal rules on one return series and return daily telemetry."""
    n = len(rets)
    # Build causal underlying price index for SMA_200 and trailing sigma_20d
    u_nav = [1.0] * (n + 1)
    ps_u = [0.0] * (n + 2)
    ps_u[1] = 1.0
    for t in range(n):
        u_nav[t + 1] = u_nav[t] * (1.0 + rets[t])
        ps_u[t + 2] = ps_u[t + 1] + u_nav[t + 1]

    def simulate(mode: str) -> dict:
        eq = 1.0
        peak = 1.0
        asset = 1.0
        cash = 0.0
        debt = 0.0
        prev_ym = None

        overlay_active = False
        cooldown = 0

        net_rets = [0.0] * n
        levs = [1.0] * n
        turns = [0.0] * n
        int_drags = [0.0] * n
        maint_ratios: list[float | None] = [None] * n

        for t in range(n):
            ym = dates[t][:7]
            eq_before = asset + cash - debt
            if eq_before <= 1e-9:
                eq_before = 1e-9
                asset = 1e-9
                cash = 0.0
                debt = 0.0
            if eq_before > peak:
                peak = eq_before

            # Trailing 20d realized vol using [t-20..t-1]
            v20 = None
            if t >= 20:
                sl = rets[t - 20 : t]
                mu = sum(sl) / 20.0
                var = sum((x - mu) ** 2 for x in sl) / 19.0
                v20 = math.sqrt(var * 252.0)

            above_sma200 = True
            if t >= 200:
                sma200 = (ps_u[t + 1] - ps_u[t - 199]) / 200.0
                above_sma200 = u_nav[t] > sma200

            port_dd = eq_before / peak - 1.0
            actual_L_prev = asset / eq_before

            target_L: float | None = None
            if mode == "BH_1.0x":
                if t == 0:
                    target_L = 1.0
                else:
                    target_L = None  # Pure buy and hold without forced monthly trades
            elif mode == "STATIC_1.3x":
                if prev_ym is None or ym != prev_ym:
                    target_L = 1.3
            elif mode == "STATIC_1.5x":
                if prev_ym is None or ym != prev_ym:
                    target_L = 1.5
            elif mode == "VM_SYMMETRIC":
                if t < 20:
                    target_L = 1.0 if t == 0 else None
                else:
                    raw_L = max(0.5, min(1.5, 0.16 / max(v20, 0.04)))
                    if abs(raw_L - actual_L_prev) >= 0.15:
                        target_L = raw_L
            elif mode == "ASYM_OVERLAY":
                if t < 200:
                    target_L = 1.0 if t == 0 else None
                else:
                    trig_off = (v20 >= 0.20) or (not above_sma200) or (port_dd <= -0.08)
                    if overlay_active:
                        if trig_off:
                            overlay_active = False
                            cooldown = 5
                            if abs(actual_L_prev - 1.0) > 1e-6:
                                target_L = 1.0
                        else:
                            raw_L = max(1.0, min(1.5, 0.16 / max(v20, 0.04)))
                            if abs(raw_L - actual_L_prev) >= 0.10:
                                target_L = raw_L
                    else:
                        if cooldown > 0:
                            cooldown -= 1
                        if cooldown == 0 and (v20 < 0.16) and above_sma200 and (port_dd > -0.08):
                            overlay_active = True
                            raw_L = max(1.0, min(1.5, 0.16 / max(v20, 0.04)))
                            if abs(raw_L - actual_L_prev) >= 1e-6:
                                target_L = raw_L
                        elif abs(actual_L_prev - 1.0) >= 0.10:
                            target_L = 1.0

            if target_L is not None:
                desired_asset = target_L * eq_before
                trade_notional = abs(desired_asset - asset)
                fee = cost * trade_notional
                eq_start = max(1e-9, eq_before - fee)
                asset_start = target_L * eq_start
                debt_start = max(0.0, asset_start - eq_start)
                cash_start = max(0.0, eq_start - asset_start)
                turn_t = trade_notional / eq_before
            else:
                eq_start = eq_before
                asset_start = asset
                cash_start = cash
                debt_start = debt
                turn_t = 0.0

            # Day t market evolution
            asset_end = asset_start * (1.0 + rets[t])
            cash_end = cash_start * (1.0 + RF_ANNUAL / 252.0)
            int_t = debt_start * (rate / 252.0)
            debt_end = debt_start + int_t
            eq_end = asset_end + cash_end - debt_end

            if debt_end > 1e-12:
                maint_ratios[t] = (asset_end + cash_end) / debt_end

            net_rets[t] = eq_end / eq_before - 1.0
            levs[t] = asset_start / eq_start
            turns[t] = turn_t
            int_drags[t] = int_t / eq_before

            asset = asset_end
            cash = cash_end
            debt = debt_end
            eq = eq_end
            prev_ym = ym

        return {
            "net_rets": net_rets,
            "levs": levs,
            "turns": turns,
            "int_drags": int_drags,
            "maint_ratios": maint_ratios,
        }

    return {
        m: simulate(m)
        for m in ("BH_1.0x", "STATIC_1.3x", "STATIC_1.5x", "VM_SYMMETRIC", "ASYM_OVERLAY")
    }


def eval_part_a_window(
    dates: list[str],
    series_map: dict[str, dict],
    w0: str,
    w1: str,
) -> dict[str, dict]:
    idx = [i for i, d in enumerate(dates) if w0 <= d <= w1]
    if len(idx) < 30:
        return {}
    i0, i1 = idx[0], idx[-1] + 1

    # Reference vol = BH_1.0x vol in this exact window
    bh_r = series_map["BH_1.0x"]["net_rets"][i0:i1]
    n = len(bh_r)
    bh_mu = sum(bh_r) / n
    bh_vol = math.sqrt(sum((x - bh_mu) ** 2 for x in bh_r) / (n - 1) * 252.0)

    out = {}
    yrs = n / 252.0
    rf_d = RF_ANNUAL / 252.0
    for mode, sim in series_map.items():
        r = sim["net_rets"][i0:i1]
        lv = sim["levs"][i0:i1]
        to = sim["turns"][i0:i1]
        dr = sim["int_drags"][i0:i1]
        mr = sim["maint_ratios"][i0:i1]

        nav = 1.0
        peak = 1.0
        mdd = 0.0
        busted = False
        for x in r:
            if nav <= 1e-6:
                busted = True
            nav *= max(1e-6, 1.0 + x)
            if nav > peak:
                peak = nav
            dd = nav / peak - 1.0
            if dd < mdd:
                mdd = dd

        cagr = nav ** (1.0 / yrs) - 1.0
        mu = sum(r) / n
        vol = math.sqrt(sum((x - mu) ** 2 for x in r) / (n - 1) * 252.0)
        sharpe = (mu * 252.0 - RF_ANNUAL) / vol if vol > 1e-9 else 0.0

        eq_vol_cagr = None
        if vol > 1e-9:
            k = bh_vol / vol
            enav = 1.0
            for x in r:
                enav *= max(1e-6, 1.0 + rf_d + k * (x - rf_d))
            eq_vol_cagr = round((enav ** (1.0 / yrs) - 1.0) * 100.0, 2)

        valid_mr = [m for m in mr if m is not None]
        b140_days = sum(1 for m in valid_mr if m < 1.40)
        b130_days = sum(1 for m in valid_mr if m < 1.30)
        active_days = sum(1 for l in lv if l > 1.001)

        out[mode] = {
            "days": n,
            "years": round(yrs, 2),
            "cagr_252_pct": round(cagr * 100.0, 2),
            "vol_pct": round(vol * 100.0, 2),
            "sharpe": round(sharpe, 2),
            "eq_vol_cagr_pct": eq_vol_cagr,
            "mdd_pct": round(mdd * 100.0, 2),
            "avg_leverage": round(mean(lv), 3),
            "active_margin_pct": round(100.0 * active_days / n, 1),
            "ann_turnover_x": round(sum(to) / yrs, 2),
            "interest_drag_pct_yr": round(sum(dr) / yrs * 100.0, 2),
            "min_maint_ratio_pct": round(min(valid_mr) * 100.0, 1) if valid_mr else None,
            "breach_140_days": b140_days,
            "breach_130_days": b130_days,
            "busted": busted,
        }
    return out


def run_part_a() -> dict:
    datasets = {}

    # 1. ^GSPC raw price (1928-2025) & +2%/yr dividend proxy
    gd_raw, gr_raw = load_long_hist_returns("^GSPC", "2025-12-31", 0.0)
    gd_prx, gr_prx = load_long_hist_returns("^GSPC", "2025-12-31", 0.02)
    gspc_subwindows = [
        ("full_1928_2025", "1928-01-01", "2025-12-31"),
        ("seg_1928_1955", "1928-01-01", "1955-12-31"),
        ("seg_1956_1985_incl_stagflation", "1956-01-01", "1985-12-31"),
        ("seg_1986_2015", "1986-01-01", "2015-12-31"),
        ("seg_2016_2025_contaminated", "2016-01-01", "2025-12-31"),
    ]
    for label, dates, rets, is_proxy in [
        ("gspc_price_only", gd_raw, gr_raw, False),
        ("gspc_tr_proxy_plus2pct", gd_prx, gr_prx, True),
    ]:
        sim_5 = run_single_asset_margin_rules(dates, rets, rate=0.05)
        wins = {wn: eval_part_a_window(dates, sim_5, w0, w1) for wn, w0, w1 in gspc_subwindows}
        # Rate sensitivity on full span for ASYM_OVERLAY & STATIC_1.3x
        rsens = {}
        for r_val in (0.04, 0.05, 0.06):
            s_r = run_single_asset_margin_rules(dates, rets, rate=r_val)
            rsens[f"{int(r_val*100)}pct"] = eval_part_a_window(dates, s_r, "1928-01-01", "2025-12-31")
        datasets[label] = {
            "is_proxy": is_proxy,
            "note": (
                "Added fixed +2.0%/yr dividend proxy to raw ^GSPC price index to avoid zero-dividend bias vs 5% borrowing."
                if is_proxy
                else "Raw ^GSPC price index (excludes dividends; understates true total return carry vs 5% margin)."
            ),
            "windows": wins,
            "rate_sensitivity_full": rsens,
        }

    # 2. ^N225 raw price (1965-2025, incl. 1990-2020 30-year bear)
    nd, nr = load_long_hist_returns("^N225", "2025-12-31", 0.0)
    sim_n225 = run_single_asset_margin_rules(nd, nr, rate=0.05)
    datasets["n225_price_only"] = {
        "is_proxy": False,
        "note": "Raw ^N225 price index (excludes ~1.5-2% dividends); tests multi-decade Japan bear market (1990-2020).",
        "windows": {
            "full_1965_2025": eval_part_a_window(nd, sim_n225, "1965-01-01", "2025-12-31"),
            "lost30_1990_2020": eval_part_a_window(nd, sim_n225, "1990-01-01", "2020-12-31"),
        },
    }

    # 3. ^HSI raw price (1987-2025)
    hd, hr = load_long_hist_returns("^HSI", "2025-12-31", 0.0)
    sim_hsi = run_single_asset_margin_rules(hd, hr, rate=0.05)
    datasets["hsi_price_only"] = {
        "is_proxy": False,
        "note": "Raw ^HSI price index (excludes ~3-3.5% dividends).",
        "windows": {
            "full_1987_2025": eval_part_a_window(hd, sim_hsi, "1987-01-01", "2025-12-31"),
            "pre2015_1987_2015": eval_part_a_window(hd, sim_hsi, "1987-01-01", "2015-12-31"),
            "contaminated_2016_2025": eval_part_a_window(hd, sim_hsi, "2016-01-01", "2025-12-31"),
        },
    }

    # 4. RMB Total Return 50% SPX + 50% NDX (2006-2026)
    ud, ur = load_rmb_us50_returns()
    rsens_rmb = {}
    for r_val in (0.04, 0.05, 0.06):
        s_r = run_single_asset_margin_rules(ud, ur, rate=r_val)
        rsens_rmb[f"{int(r_val*100)}pct"] = {
            "full_2006_2026": eval_part_a_window(ud, s_r, "2006-01-04", "2026-09-30"),
            "design_2006_2015": eval_part_a_window(ud, s_r, "2006-01-04", "2015-12-31"),
            "contaminated_exam_2016_2026": eval_part_a_window(ud, s_r, "2016-01-01", "2026-09-30"),
        }
    datasets["rmb_us50_50_tr"] = {
        "is_proxy": False,
        "note": "50% SPX TR + 50% NDX TR in RMB (monthly rebalanced); 2016-2026 explicitly labeled as contaminated exam reference.",
        "windows": rsens_rmb["5pct"],
        "rate_sensitivity": rsens_rmb,
    }
    return datasets


# ==============================================================================
# PART B: Pure Synthetic 7-World Stress Test (incl. W7 1970s/2022 Bond Bear)
# ==============================================================================

def gen_world_7(wid: str, n_years: int = 10, dpm: int = 21):
    n_months = n_years * 12
    n_days = n_months * dpm
    dt = 1.0 / 252.0
    sq = math.sqrt(dt)
    gnorm = random.gauss
    exp = math.exp

    spx = [0.0] * n_days
    ndx = [0.0] * n_days
    adiv = [0.0] * n_days
    gold = [0.0] * n_days
    cgb = [0.0] * n_days

    for m in range(n_months):
        # W1 Normal US bull + A-share flat (matches probe1_levered_core.py)
        mu_s, v_s = 0.095, 0.16
        alpha_n = 0.022
        mu_a, v_a = 0.065, 0.165
        mu_g, v_g = 0.060, 0.145
        mu_b, v_b = 0.036, 0.055
        rho_us_a = 0.25
        rho_us_g = -0.05
        rho_us_b = -0.15

        if wid == "W2":
            mu_s, v_s = 0.030, 0.17
            alpha_n = -0.025
            mu_a, v_a = 0.090, 0.165
            mu_g, v_g = 0.095, 0.150
        elif wid == "W3":
            if 30 <= m < 48:
                mu_s, v_s = -0.42, 0.28
                alpha_n = -0.04
                mu_a, v_a = -0.22, 0.21
                mu_g, v_g = 0.12, 0.19
                mu_b, v_b = 0.11, 0.08
                rho_us_a = 0.45
                rho_us_b = -0.35
            elif 48 <= m < 60:
                mu_s, v_s = 0.22, 0.20
                alpha_n = 0.03
                mu_a, v_a = 0.14, 0.17
        elif wid == "W4":
            if 48 <= m < 50:
                mu_s, v_s = -1.75, 0.46
                alpha_n = 0.04
                mu_a, v_a = -0.28, 0.22
                mu_g, v_g = 0.05, 0.20
                mu_b, v_b = 0.12, 0.09
                rho_us_a = 0.40
            elif 50 <= m < 54:
                mu_s, v_s = 1.05, 0.26
                alpha_n = 0.12
                mu_a, v_a = 0.16, 0.17
        elif wid == "W5":
            if 42 <= m < 54:
                mu_s, v_s = -0.24, 0.24
                alpha_n = -0.10
                mu_a, v_a = -0.06, 0.18
                mu_g, v_g = 0.10, 0.15
                mu_b, v_b = 0.04, 0.06
                rho_us_a = 0.35
                rho_us_b = 0.10
        elif wid == "W6":
            if 48 <= m < 60:
                mu_s, v_s = -0.22, 0.24
                alpha_n = -0.04
                mu_a, v_a = -0.18, 0.21
                mu_g, v_g = -0.10, 0.18
                mu_b, v_b = -0.05, 0.09
                rho_us_a = 0.65
                rho_us_g = 0.55
                rho_us_b = 0.55
        elif wid == "W7":
            # NEW W7: 1970s/2022 Structural Bond Bear & Stagflation (persistent high-rate regime)
            # 30Y CGB -6%/yr vol 12%, US +2%/yr vol 22%, Gold +10%/yr vol 18%, A-Div +6%/yr vol 16%,
            # Stock-bond correlation flips positive (+0.35) throughout the 10-year stagflation/rate shock.
            mu_s, v_s = 0.020, 0.22
            alpha_n = -0.020
            mu_a, v_a = 0.060, 0.16
            mu_g, v_g = 0.100, 0.18
            mu_b, v_b = -0.060, 0.12
            rho_us_a = 0.25
            rho_us_g = -0.10
            rho_us_b = 0.35

        d_s = (mu_s - 0.5 * v_s * v_s) * dt
        s_s = v_s * sq
        d_n = (alpha_n - 0.5 * 0.08 * 0.08) * dt
        s_n = 0.08 * sq
        d_a = (mu_a - 0.5 * v_a * v_a) * dt
        s_a = v_a * sq
        d_g = (mu_g - 0.5 * v_g * v_g) * dt
        s_g = v_g * sq
        d_b = (mu_b - 0.5 * v_b * v_b) * dt
        s_b = v_b * sq

        sa2 = math.sqrt(max(0.0, 1.0 - rho_us_a ** 2))
        sg2 = math.sqrt(max(0.0, 1.0 - rho_us_g ** 2))
        sb2 = math.sqrt(max(0.0, 1.0 - rho_us_b ** 2))

        base = m * dpm
        for d in range(dpm):
            t = base + d
            zu = gnorm(0.0, 1.0)
            zn = gnorm(0.0, 1.0)
            za = gnorm(0.0, 1.0)
            zg = gnorm(0.0, 1.0)
            zb = gnorm(0.0, 1.0)

            rs = d_s + s_s * zu
            rn = 1.15 * rs + d_n + s_n * zn
            ra = d_a + s_a * (rho_us_a * zu + sa2 * za)
            rg = d_g + s_g * (rho_us_g * zu + sg2 * zg)
            rb = d_b + s_b * (rho_us_b * zu + sb2 * zb)

            spx[t] = exp(rs) - 1.0
            ndx[t] = exp(rn) - 1.0
            adiv[t] = exp(ra) - 1.0
            gold[t] = exp(rg) - 1.0
            cgb[t] = exp(rb) - 1.0

    return spx, ndx, adiv, gold, cgb


def run_synth_prototypes(
    spx,
    ndx,
    adiv,
    gold,
    cgb,
    rate: float = 0.05,
    cost: float = 0.0010,
    only_levered: bool = False,
) -> dict:
    n = len(spx)
    dpm = 21
    daily_rate = rate / 252.0

    def run_static_basket(weights: list[float], lev: float = 1.0):
        w0, w1, w2, w3, w4 = weights
        lw0, lw1, lw2, lw3, lw4 = w0 * lev, w1 * lev, w2 * lev, w3 * lev, w4 * lev
        h0, h1, h2, h3, h4 = lw0, lw1, lw2, lw3, lw4
        debt = lev - 1.0 if lev > 1.0 else 0.0
        has_lev = debt > 1e-12
        peak = 1.0
        mdd = 0.0
        rets = [0.0] * n
        drag_sum = 0.0
        min_maint = 99.0
        b140 = False
        b130 = False

        for t in range(n):
            eq_before = h0 + h1 + h2 + h3 + h4 - debt
            if t > 0 and t % dpm == 0:
                trade_notional = (
                    abs(lw0 * eq_before - h0)
                    + abs(lw1 * eq_before - h1)
                    + abs(lw2 * eq_before - h2)
                    + abs(lw3 * eq_before - h3)
                    + abs(lw4 * eq_before - h4)
                )
                fee = cost * trade_notional
                eq_start = eq_before - fee
                if eq_start < 1e-9:
                    eq_start = 1e-9
                h0 = lw0 * eq_start
                h1 = lw1 * eq_start
                h2 = lw2 * eq_start
                h3 = lw3 * eq_start
                h4 = lw4 * eq_start
                debt = (lev - 1.0) * eq_start if lev > 1.0 else 0.0

            h0 = h0 * (1.0 + spx[t])
            h1 = h1 * (1.0 + ndx[t])
            h2 = h2 * (1.0 + adiv[t])
            h3 = h3 * (1.0 + gold[t])
            h4 = h4 * (1.0 + cgb[t])
            asset_end = h0 + h1 + h2 + h3 + h4
            if has_lev or debt > 1e-12:
                int_t = debt * daily_rate
                debt = debt + int_t
                drag_sum += int_t / eq_before
                mr = asset_end / debt
                if mr < min_maint:
                    min_maint = mr
                if mr < 1.40:
                    b140 = True
                if mr < 1.30:
                    b130 = True

            eq_end = asset_end - debt
            if eq_end < 1e-9:
                eq_end = 1e-9

            rets[t] = eq_end / eq_before - 1.0
            if eq_end > peak:
                peak = eq_end
            dd = eq_end / peak - 1.0
            if dd < mdd:
                mdd = dd

        return rets, drag_sum, mdd, (min_maint if min_maint < 90.0 else None), b140, b130, (lev - 1.0)

    def run_arch2_equity_only_asym():
        bw0, bw1, bw2, bw3, bw4 = 0.30, 0.30, 0.15, 0.15, 0.10

        # Precompute strictly causal US 50/50 monthly-rebalanced v20 and SMA200 using O(1) rolling sums
        v20_arr = [0.25] * n
        above_arr = [True] * n
        us_r = [0.0] * n
        us_nav = [1.0] * n
        ws, wn = 0.5, 0.5
        cur_nav = 1.0
        s1 = 0.0
        s2 = 0.0
        nav_sum200 = 1.0
        sqrt_252_div_19 = math.sqrt(252.0 / 19.0)

        for t in range(n):
            if t >= 20:
                var_term = s2 - (s1 * s1) * 0.05
                v20_arr[t] = math.sqrt(var_term) * sqrt_252_div_19 if var_term > 0.0 else 0.0
            if t >= 200:
                above_arr[t] = cur_nav > (nav_sum200 / 200.0)

            if t > 0 and t % dpm == 0:
                ws, wn = 0.5, 0.5
            rs_t, rn_t = spx[t], ndx[t]
            r = ws * rs_t + wn * rn_t
            us_r[t] = r
            inv = 1.0 / (1.0 + r)
            ws = ws * (1.0 + rs_t) * inv
            wn = wn * (1.0 + rn_t) * inv

            # Update rolling 20d sums for step t+1
            s1 += r
            s2 += r * r
            if t >= 20:
                old_r = us_r[t - 20]
                s1 -= old_r
                s2 -= old_r * old_r

            # Update rolling 200d SMA sum for step t+1
            cur_nav *= 1.0 + r
            us_nav[t] = cur_nav
            nav_sum200 += cur_nav
            if t >= 200:
                old_nav = us_nav[t - 200]
                nav_sum200 -= old_nav
            elif t == 199:
                # Initially nav_sum200 included us_nav[-1]=1.0; subtract initial 1.0 now that 200 post-step values sit in window
                nav_sum200 -= 1.0

        h0, h1, h2, h3, h4 = bw0, bw1, bw2, bw3, bw4
        debt = 0.0
        peak = 1.0
        mdd = 0.0
        overlay_active = False
        cooldown = 0
        prev_borrow = 0.0

        rets = [0.0] * n
        drag_sum = 0.0
        borrow_sum = 0.0
        min_maint = 99.0
        b140 = False
        b130 = False

        for t in range(n):
            eq_before = h0 + h1 + h2 + h3 + h4 - debt
            if eq_before > peak:
                peak = eq_before
            port_dd = eq_before / peak - 1.0

            new_borrow = prev_borrow
            if t < 200:
                new_borrow = 0.0
            else:
                v20_us = v20_arr[t]
                above_sma200_us = above_arr[t]
                trig_off = (v20_us >= 0.20) or (not above_sma200_us) or (port_dd <= -0.08)
                if overlay_active:
                    if trig_off:
                        overlay_active = False
                        cooldown = 5
                        new_borrow = 0.0
                    else:
                        raw_b = 0.16 / (v20_us if v20_us > 0.04 else 0.04) - 1.0
                        if raw_b < 0.0:
                            raw_b = 0.0
                        elif raw_b > 0.40:
                            raw_b = 0.40
                        if abs(raw_b - prev_borrow) >= 0.08:
                            new_borrow = raw_b
                else:
                    if cooldown > 0:
                        cooldown -= 1
                    if cooldown == 0 and (v20_us < 0.16) and above_sma200_us and (port_dd > -0.08):
                        overlay_active = True
                        raw_b = 0.16 / (v20_us if v20_us > 0.04 else 0.04) - 1.0
                        new_borrow = 0.0 if raw_b < 0.0 else (0.40 if raw_b > 0.40 else raw_b)
                    else:
                        new_borrow = 0.0

            monthly_reset = t > 0 and t % dpm == 0
            borrow_changed = abs(new_borrow - prev_borrow) > 1e-6
            if monthly_reset:
                tw0 = bw0 + 0.5 * new_borrow
                tw1 = bw1 + 0.5 * new_borrow
                trade_notional = (
                    abs(tw0 * eq_before - h0)
                    + abs(tw1 * eq_before - h1)
                    + abs(bw2 * eq_before - h2)
                    + abs(bw3 * eq_before - h3)
                    + abs(bw4 * eq_before - h4)
                )
                fee = cost * trade_notional
                eq_start = eq_before - fee
                if eq_start < 1e-9:
                    eq_start = 1e-9
                h0 = tw0 * eq_start
                h1 = tw1 * eq_start
                h2 = bw2 * eq_start
                h3 = bw3 * eq_start
                h4 = bw4 * eq_start
                debt = new_borrow * eq_start
            elif borrow_changed:
                tgt_us_half = 0.5 * (0.60 + new_borrow) * eq_before
                trade_notional = abs(tgt_us_half - h0) + abs(tgt_us_half - h1)
                fee = cost * trade_notional
                eq_start = eq_before - fee
                if eq_start < 1e-9:
                    eq_start = 1e-9
                non_us = h2 + h3 + h4
                us_half_after = 0.5 * ((1.0 + new_borrow) * eq_start - non_us)
                h0 = us_half_after
                h1 = us_half_after
                debt = new_borrow * eq_start

            h0 = h0 * (1.0 + spx[t])
            h1 = h1 * (1.0 + ndx[t])
            h2 = h2 * (1.0 + adiv[t])
            h3 = h3 * (1.0 + gold[t])
            h4 = h4 * (1.0 + cgb[t])
            asset_end = h0 + h1 + h2 + h3 + h4

            if debt > 1e-12:
                int_t = debt * daily_rate
                debt = debt + int_t
                drag_sum += int_t / eq_before
                mr = asset_end / debt
                if mr < min_maint:
                    min_maint = mr
                if mr < 1.40:
                    b140 = True
                if mr < 1.30:
                    b130 = True

            eq_end = asset_end - debt
            if eq_end < 1e-9:
                eq_end = 1e-9

            rets[t] = eq_end / eq_before - 1.0
            borrow_sum += new_borrow
            prev_borrow = new_borrow
            if eq_end > peak:
                peak = eq_end
            dd = eq_end / peak - 1.0
            if dd < mdd:
                mdd = dd

        return rets, drag_sum, mdd, (min_maint if min_maint < 90.0 else None), b140, b130, borrow_sum / n

    out = {
        "Arch2_FullCore_1.3x": run_static_basket([0.30, 0.30, 0.15, 0.15, 0.10], 1.3),
        "Arch2_EquityOnly_AsymOverlay": run_arch2_equity_only_asym(),
    }
    if not only_levered:
        out["US_50_50"] = run_static_basket([0.50, 0.50, 0.0, 0.0, 0.0], 1.0)
        out["Arch1_Balanced_1.0x"] = run_static_basket([0.225, 0.225, 0.20, 0.20, 0.15], 1.0)
        out["Arch2_GrowthCore_1.0x"] = run_static_basket([0.30, 0.30, 0.15, 0.15, 0.10], 1.0)
    return out


def eval_path_stats(rets: list[float], ref_vol: float | None = None) -> tuple[float, float, float, float | None]:
    n = len(rets)
    yrs = n / 252.0
    nav = 1.0
    s1 = 0.0
    s2 = 0.0
    for r in rets:
        v = 1.0 + r
        nav *= v if v > 1e-6 else 1e-6
        s1 += r
        s2 += r * r
    cagr = nav ** (1.0 / yrs) - 1.0
    mu = s1 / n
    var = max(0.0, (s2 - s1 * s1 / n) / (n - 1))
    vol = math.sqrt(var * 252.0)
    sharpe = (mu * 252.0 - RF_ANNUAL) / vol if vol > 1e-9 else 0.0
    eq_cagr = None
    if ref_vol is not None and vol > 1e-9:
        k = ref_vol / vol
        rf_d = RF_ANNUAL / 252.0
        base = 1.0 + rf_d - k * rf_d
        enav = 1.0
        for r in rets:
            v = base + k * r
            enav *= v if v > 1e-6 else 1e-6
        eq_cagr = enav ** (1.0 / yrs) - 1.0
    return cagr, vol, sharpe, eq_cagr


def run_part_b(n_paths: int = 400) -> dict:
    worlds = ["W1", "W2", "W3", "W4", "W5", "W6", "W7"]
    unlevered_names = ("US_50_50", "Arch1_Balanced_1.0x", "Arch2_GrowthCore_1.0x")
    levered_names = ("Arch2_FullCore_1.3x", "Arch2_EquityOnly_AsymOverlay")
    all_names = list(unlevered_names) + list(levered_names)

    # Pre-generate all paths deterministically per world
    cached_paths = {}
    for idx, wid in enumerate(worlds):
        random.seed(20261215 + idx)
        cached_paths[wid] = [gen_world_7(wid) for _ in range(n_paths)]

    def summarize_acc(d: dict) -> dict:
        mdd_sorted = sorted(d["mdd"])
        mm_sorted = sorted(d["mm"])
        return {
            "median_cagr_pct": round(median(d["cagr"]) * 100.0, 2),
            "mean_cagr_pct": round(mean(d["cagr"]) * 100.0, 2),
            "median_vol_pct": round(median(d["vol"]) * 100.0, 2),
            "median_sharpe": round(median(d["sharpe"]), 2),
            "median_eq_vol_cagr_pct": round(median(d["eq_cagr"]) * 100.0, 2),
            "median_mdd_pct": round(median(d["mdd"]) * 100.0, 1),
            "p90_worst_mdd_pct": round(percentile_sorted(mdd_sorted, 0.10) * 100.0, 1),
            "beat_us50_pct": round(100.0 * d["beat_us50"] / n_paths, 1),
            "avg_leverage": round(1.0 + mean(d["avg_bor"]), 3),
            "avg_interest_drag_pct_yr": round(mean(d["drag"]), 2),
            "p10_min_maint_ratio_pct": round(percentile_sorted(mm_sorted, 0.10) * 100.0, 1) if mm_sorted else None,
            "breach_140_pct_paths": round(100.0 * d["b140"] / n_paths, 1),
            "breach_130_pct_paths": round(100.0 * d["b130"] / n_paths, 1),
        }

    # 1. Primary run at 5.0% rate (all 7 worlds, caching US_50_50 path baselines & unlevered results)
    worlds_5pct = {}
    cached_us_ref: dict[str, list[tuple[float, float]]] = {}
    cached_unlevered_summary: dict[str, dict[str, dict]] = {}

    for wid in worlds:
        acc = {
            k: {"cagr": [], "vol": [], "sharpe": [], "eq_cagr": [], "mdd": [], "mm": [], "b140": 0, "b130": 0, "drag": [], "avg_bor": [], "beat_us50": 0}
            for k in all_names
        }
        us_refs = []
        for data in cached_paths[wid]:
            res = run_synth_prototypes(*data, rate=0.05, only_levered=False)
            c_us, v_us, _, _ = eval_path_stats(res["US_50_50"][0])
            us_refs.append((c_us, v_us))
            for k in all_names:
                rets, drag_sum, mdd, mm, b140, b130, avg_bor = res[k]
                c, v, sh, eqc = eval_path_stats(rets, ref_vol=v_us)
                acc[k]["cagr"].append(c)
                acc[k]["vol"].append(v)
                acc[k]["sharpe"].append(sh)
                acc[k]["eq_cagr"].append(eqc)
                acc[k]["mdd"].append(mdd)
                acc[k]["drag"].append(drag_sum / 10.0 * 100.0)
                acc[k]["avg_bor"].append(avg_bor)
                if mm is not None:
                    acc[k]["mm"].append(mm)
                if b140:
                    acc[k]["b140"] += 1
                if b130:
                    acc[k]["b130"] += 1
                if c > c_us:
                    acc[k]["beat_us50"] += 1

        cached_us_ref[wid] = us_refs
        wdict = {k: summarize_acc(acc[k]) for k in all_names}
        cached_unlevered_summary[wid] = {k: wdict[k] for k in unlevered_names}
        worlds_5pct[wid] = wdict

    # 2. Rate sensitivity (4% & 6%) on W1, W2, W3, W7: reuse cached unlevered summaries + recompute levered sleeves
    def eval_rate_sens(rate: float) -> dict:
        wout = {}
        for wid in ("W1", "W2", "W3", "W7"):
            acc = {
                k: {"cagr": [], "vol": [], "sharpe": [], "eq_cagr": [], "mdd": [], "mm": [], "b140": 0, "b130": 0, "drag": [], "avg_bor": [], "beat_us50": 0}
                for k in levered_names
            }
            for data, (c_us, v_us) in zip(cached_paths[wid], cached_us_ref[wid]):
                res = run_synth_prototypes(*data, rate=rate, only_levered=True)
                for k in levered_names:
                    rets, drag_sum, mdd, mm, b140, b130, avg_bor = res[k]
                    c, v, sh, eqc = eval_path_stats(rets, ref_vol=v_us)
                    acc[k]["cagr"].append(c)
                    acc[k]["vol"].append(v)
                    acc[k]["sharpe"].append(sh)
                    acc[k]["eq_cagr"].append(eqc)
                    acc[k]["mdd"].append(mdd)
                    acc[k]["drag"].append(drag_sum / 10.0 * 100.0)
                    acc[k]["avg_bor"].append(avg_bor)
                    if mm is not None:
                        acc[k]["mm"].append(mm)
                    if b140:
                        acc[k]["b140"] += 1
                    if b130:
                        acc[k]["b130"] += 1
                    if c > c_us:
                        acc[k]["beat_us50"] += 1

            wdict = dict(cached_unlevered_summary[wid])
            for k in levered_names:
                wdict[k] = summarize_acc(acc[k])
            wout[wid] = wdict
        return wout

    return {
        "worlds_at_5pct_rate": worlds_5pct,
        "rate_sensitivity_w1_w2_w3_w7": {
            "4pct": eval_rate_sens(0.04),
            "6pct": eval_rate_sens(0.06),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Step 2A Probe 4: Counter-Argument Stress Test")
    parser.add_argument("--out", type=pathlib.Path, default=OUT_JSON, help="Output JSON path")
    parser.add_argument("--paths", type=int, default=400, help="Synthetic paths per world (default: 400)")
    args = parser.parse_args()
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    p4a = run_part_a()
    print("=== PART A: LONG-HISTORY NON-SYMMETRIC MARGIN OVERLAY (RATE=5%, COST=10bps) ===", flush=True)
    for dkey in ("gspc_price_only", "gspc_tr_proxy_plus2pct", "n225_price_only", "hsi_price_only", "rmb_us50_50_tr"):
        print(f"\n--- {dkey} ---", flush=True)
        for wn, wdat in p4a[dkey]["windows"].items():
            print(f"  [{wn}]", flush=True)
            for mk, mv in wdat.items():
                print(
                    f"    {mk:13s}: CAGR={mv['cagr_252_pct']:6.2f}% Vol={mv['vol_pct']:5.2f}% "
                    f"Sh={mv['sharpe']:5.2f} EqV={mv['eq_vol_cagr_pct']:6.2f}% MDD={mv['mdd_pct']:7.2f}% "
                    f"AvgL={mv['avg_leverage']:.3f} Act={mv['active_margin_pct']:4.1f}% "
                    f"TO={mv['ann_turnover_x']:4.2f}x Drag={mv['interest_drag_pct_yr']:4.2f}% "
                    f"MinMR={mv['min_maint_ratio_pct']} B130={mv['breach_130_days']}",
                    flush=True,
                )

    p4b = run_part_b(args.paths)
    print(f"\n=== PART B: SYNTHETIC 7-WORLD TEST ({args.paths} paths x 10y, seed=20261215, 5% rate, 10bps) ===", flush=True)
    for wid, wdat in p4b["worlds_at_5pct_rate"].items():
        print(f"\n--- {wid} ---", flush=True)
        for mk, mv in wdat.items():
            print(
                f"  {mk:28s}: MedCAGR={mv['median_cagr_pct']:5.2f}% MedVol={mv['median_vol_pct']:5.2f}% "
                f"MedSh={mv['median_sharpe']:5.2f} EqV={mv['median_eq_vol_cagr_pct']:5.2f}% "
                f"MedMDD={mv['median_mdd_pct']:5.1f}% (P90={mv['p90_worst_mdd_pct']:5.1f}%) "
                f"WinUS={mv['beat_us50_pct']:5.1f}% AvgL={mv['avg_leverage']:.3f} Drag={mv['avg_interest_drag_pct_yr']:4.2f}% "
                f"MRp10={mv['p10_min_maint_ratio_pct']} B130={mv['breach_130_pct_paths']}%",
                flush=True,
            )

    payload = {
        "meta": {
            "description": "Step 2A Red-Team Counter-Argument Probe (Targets #2, #3, #4)",
            "seed": 20261215,
            "default_margin_rate_annual": 0.05,
            "one_way_cost_bps": 10.0,
            "contamination_policy": "2016-2026 windows strictly labeled as contaminated exam reference; never used for tuning.",
        },
        "part_a_long_history": p4a,
        "part_b_synthetic_7worlds": p4b,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {out_path}", flush=True)


if __name__ == "__main__":
    main()
