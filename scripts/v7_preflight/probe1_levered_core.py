"""Step 1 Probe 1: Engine ① Base-Core + Vol-Targeted Moderate Margin (1.0x - 1.5x @ 5% rate).

Strictly read-only on repository inputs. Outputs JSON to results/v7-step1-exploration/probe1.json by default.
Uses pure Python 3.12 standard library.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
from statistics import mean, stdev

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT_JSON = REPO / "results" / "v7-step1-exploration" / "probe1.json"
RETURNS_CSV = REPO / "results" / "v6" / "oneshot" / "returns-daily.csv"

RF_ANNUAL = 0.025


def load_returns_daily() -> dict[str, list]:
    dates = []
    cols: dict[str, list[float]] = {}
    with RETURNS_CSV.open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for k in reader.fieldnames[1:]:
            cols[k] = []
        for row in reader:
            dates.append(row["date"])
            for k in reader.fieldnames[1:]:
                cols[k].append(float(row[k]))
    return {"dates": dates, "cols": cols}


def reconstruct_ndx(dates: list[str], cols: dict[str, list[float]]) -> tuple[list[float], float]:
    """Reconstruct daily NDX TR returns from BM-同仓位 (0.40, 0.30, 0.30) and cross-check via BM-主 (0.70, 0.15, 0.15)."""
    c = cols["沪深300全收益"]
    s = cols["标普500全收益"]
    bm_same = cols["BM-同仓位"]
    bm_main = cols["BM-主"]

    ndx_same: list[float] = []
    ndx_main: list[float] = []

    hc, hn, hs = 0.40, 0.30, 0.30
    mc, mn, ms = 0.70, 0.15, 0.15
    prev_ym = None
    max_diff = 0.0

    for t, d in enumerate(dates):
        ym = d[:7]
        if prev_ym is None or ym != prev_ym:
            hc, hn, hs = 0.40, 0.30, 0.30
            mc, mn, ms = 0.70, 0.15, 0.15

        n1 = (bm_same[t] - hc * c[t] - hs * s[t]) / hn
        n2 = (bm_main[t] - mc * c[t] - ms * s[t]) / mn
        diff = abs(n1 - n2)
        if diff > max_diff:
            max_diff = diff
        ndx_same.append(n1)
        ndx_main.append(n2)

        g1 = bm_same[t]
        hc = hc * (1.0 + c[t]) / (1.0 + g1)
        hn = hn * (1.0 + n1) / (1.0 + g1)
        hs = hs * (1.0 + s[t]) / (1.0 + g1)

        g2 = bm_main[t]
        mc = mc * (1.0 + c[t]) / (1.0 + g2)
        mn = mn * (1.0 + n2) / (1.0 + g2)
        ms = ms * (1.0 + s[t]) / (1.0 + g2)
        prev_ym = ym

    return ndx_same, max_diff


def monthly_blend(dates: list[str], legs: list[list[float]], weights: list[float]) -> list[float]:
    assert abs(sum(weights) - 1.0) < 1e-9
    held = list(weights)
    prev_ym = None
    out: list[float] = []
    for t, d in enumerate(dates):
        ym = d[:7]
        if prev_ym is None or ym != prev_ym:
            held = list(weights)
        vals = [leg[t] for leg in legs]
        g = sum(h * v for h, v in zip(held, vals))
        out.append(g)
        scale = 1.0 + g
        if scale != 0.0:
            held = [h * (1.0 + v) / scale for h, v in zip(held, vals)]
        prev_ym = ym
    return out


def compute_metrics(
    dates: list[str],
    rets: list[float],
    ref_vol: float | None = None,
    lev_series: list[float] | None = None,
    debt_ratio_series: list[float | None] | None = None,
    interest_paid_pct_per_yr: float = 0.0,
) -> dict:
    n = len(rets)
    nav = 1.0
    peak = 1.0
    mdd = 0.0
    by_year: dict[str, float] = {}
    for d, r in zip(dates, rets):
        nav *= 1.0 + r
        if nav > peak:
            peak = nav
        dd = nav / peak - 1.0
        if dd < mdd:
            mdd = dd
        y = d[:4]
        by_year[y] = (by_year.get(y, 1.0)) * (1.0 + r)

    # Exact calendar years
    from datetime import date
    d0 = date.fromisoformat(dates[0])
    d1 = date.fromisoformat(dates[-1])
    cal_years = (d1 - d0).days / 365.2425
    td_years = n / 252.0

    cagr_252 = nav ** (1.0 / td_years) - 1.0
    cagr_cal = nav ** (1.0 / cal_years) - 1.0

    mu = sum(rets) / n
    var = sum((r - mu) ** 2 for r in rets) / (n - 1)
    vol = math.sqrt(var * 252.0)
    sharpe = (mu * 252.0 - RF_ANNUAL) / vol if vol > 1e-9 else 0.0
    calmar = cagr_252 / abs(mdd) if mdd < -1e-9 else 0.0

    yearly_rets = {y: v - 1.0 for y, v in by_year.items()}
    worst_yr = min(yearly_rets.items(), key=lambda kv: kv[1])

    eq_vol_cagr = None
    if ref_vol is not None and vol > 1e-9:
        k = ref_vol / vol
        rf_d = RF_ANNUAL / 252.0
        eq_nav = 1.0
        for r in rets:
            eq_nav *= max(1e-6, 1.0 + rf_d + k * (r - rf_d))
        eq_vol_cagr = round((eq_nav ** (1.0 / td_years) - 1.0) * 100.0, 2)

    out = {
        "cagr_252_pct": round(cagr_252 * 100.0, 2),
        "cagr_cal_pct": round(cagr_cal * 100.0, 2),
        "vol_pct": round(vol * 100.0, 2),
        "sharpe": round(sharpe, 2),
        "eq_vol_cagr_pct": eq_vol_cagr,
        "mdd_pct": round(mdd * 100.0, 2),
        "calmar": round(calmar, 2),
        "min_100w": round(100.0 * (1.0 + mdd), 1),
        "worst_year": f"{worst_yr[0]} ({worst_yr[1]*100:+.1f}%)",
        "final_mult": round(nav, 2),
    }
    if lev_series is not None:
        on_margin = [l for l in lev_series if l > 1.0001]
        out["avg_lev"] = round(sum(lev_series) / len(lev_series), 3)
        out["pct_days_margin"] = round(100.0 * len(on_margin) / len(lev_series), 1)
        out["interest_drag_pct_yr"] = round(interest_paid_pct_per_yr, 2)
    if debt_ratio_series is not None:
        valid_ratios = [x for x in debt_ratio_series if x is not None]
        out["min_maint_ratio_pct"] = round(min(valid_ratios) * 100.0, 1) if valid_ratios else None
    return out


def run_vol_managed_margin(
    base_rets: list[float],
    cap: float,
    target_vol: float,
    rate: float,
    cost_one_way: float = 0.0005,
    dd_clamp: float = -0.08,
) -> tuple[list[float], list[float], list[float | None], float]:
    """Strictly causal vol-targeted margin overlay: L in [1.0, cap].
    Uses ONLY returns up to t-1 to decide L_t on day t.
    Tracks true end-of-day asset/debt maintenance ratio (assets / debt).
    """
    n = len(base_rets)
    net_rets: list[float] = []
    levs: list[float] = []
    maint_ratios: list[float | None] = []
    total_interest_drag = 0.0

    # Trailing tracking on unlevered base nav (strictly <= t-1)
    base_nav = 1.0
    base_peak = 1.0
    prev_L = 1.0
    ring: list[float] = []

    for t in range(n):
        # Decide L_t strictly from information up to t-1
        if t < 20 or cap <= 1.0001:
            L_t = 1.0
        else:
            dd = base_nav / base_peak - 1.0
            if dd <= dd_clamp:
                L_t = 1.0
            else:
                mu = sum(ring) / 20.0
                var = sum((x - mu) ** 2 for x in ring) / 19.0
                v20 = math.sqrt(var * 252.0)
                L_t = max(1.0, min(cap, target_vol / max(v20, 0.04)))

        borrow = max(0.0, L_t - 1.0)
        interest_d = borrow * (rate / 252.0)
        rebal_fee = cost_one_way * abs(L_t - prev_L)
        r_base = base_rets[t]

        # Intra-day asset / debt maintenance ratio after day t return
        if borrow > 1e-8:
            assets_end = L_t * (1.0 + r_base)
            debt_end = borrow * (1.0 + rate / 252.0)
            maint_ratios.append(assets_end / debt_end)
        else:
            maint_ratios.append(None)

        r_net = L_t * r_base - interest_d - rebal_fee
        net_rets.append(r_net)
        levs.append(L_t)
        total_interest_drag += interest_d

        # Update history AFTER observing day t
        base_nav *= 1.0 + r_base
        if base_nav > base_peak:
            base_peak = base_nav
        ring.append(r_base)
        if len(ring) > 20:
            ring.pop(0)
        prev_L = L_t

    ann_interest = (total_interest_drag / (n / 252.0)) * 100.0
    return net_rets, levs, maint_ratios, ann_interest


def slice_window(dates, series_list, start, end):
    idx = [i for i, d in enumerate(dates) if start <= d <= end]
    sub_dates = [dates[i] for i in idx]
    sub_series = [[s[i] for i in idx] for s in series_list]
    return sub_dates, sub_series


def part1a_real_20yr() -> dict:
    raw = load_returns_daily()
    dates = raw["dates"]
    cols = raw["cols"]
    ndx, max_diff = reconstruct_ndx(dates, cols)
    spx = cols["标普500全收益"]
    csi = cols["沪深300全收益"]
    us5050 = monthly_blend(dates, [spx, ndx], [0.50, 0.50])
    k2a = cols["K2A"]
    a2 = cols["A2"]
    k2a_a2_blend = monthly_blend(dates, [k2a, a2], [0.70, 0.30])

    # Precompute reference vols for each window
    windows = {
        "full_2006_2026": ("2006-01-01", "2026-09-30"),
        "design_2006_2015": ("2006-01-01", "2015-12-31"),
        "exam_2016_2026": ("2016-01-01", "2026-09-30"),
    }

    series_map = {
        "标普500全收益": spx,
        "纳指100全收益(反推)": ndx,
        "50%标普+50%纳指": us5050,
        "BM-同仓位": cols["BM-同仓位"],
        "现行配置": cols["现行配置"],
        "A2(五腿10月线)": a2,
        "K2A(50美+50A防守)": k2a,
        "70%K2A+30%A2": k2a_a2_blend,
    }

    out = {
        "ndx_reconstruct_max_abs_diff": max_diff,
        "windows": {},
        "rate_sensitivity_50_vs_40_60": {},
    }

    for wname, (w0, w1) in windows.items():
        wd, (w_us5050,) = slice_window(dates, [us5050], w0, w1)
        m_ref = compute_metrics(wd, w_us5050)
        ref_vol = m_ref["vol_pct"] / 100.0
        wres = {}

        # Base unlevered lines
        for name, ser in series_map.items():
            sd, (ss,) = slice_window(dates, [ser], w0, w1)
            wres[name] = compute_metrics(sd, ss, ref_vol=ref_vol)

        # Vol-managed margin lines at base rate 5.0%
        margin_configs = [
            ("K2A_1.3x(@5%)", k2a, 1.3, 0.16, 0.05),
            ("K2A_1.5x(@5%)", k2a, 1.5, 0.16, 0.05),
            ("A2_1.3x(@5%)", a2, 1.3, 0.12, 0.05),
            ("A2_1.5x(@5%)", a2, 1.5, 0.12, 0.05),
            ("70K2A+30A2_1.3x(@5%)", k2a_a2_blend, 1.3, 0.14, 0.05),
            ("70K2A+30A2_1.5x(@5%)", k2a_a2_blend, 1.5, 0.14, 0.05),
        ]
        for label, base_ser, cap, tvol, rate in margin_configs:
            net, levs, ratios, idrag = run_vol_managed_margin(base_ser, cap, tvol, rate)
            sd, (s_net, s_lev, s_rat) = slice_window(dates, [net, levs, ratios], w0, w1)
            # recompute interest drag inside window accurately
            w_drag = sum(max(0.0, l - 1.0) * (rate / 252.0) for l in s_lev) / (len(s_lev) / 252.0) * 100.0
            wres[label] = compute_metrics(sd, s_net, ref_vol=ref_vol, lev_series=s_lev, debt_ratio_series=s_rat, interest_paid_pct_per_yr=w_drag)

        out["windows"][wname] = wres

    # Rate sensitivity across 4%, 5%, 6% for K2A_1.5x and A2_1.5x
    for base_name, base_ser, tvol in [("K2A_1.5x", k2a, 0.16), ("A2_1.5x", a2, 0.12), ("70K2A+30A2_1.5x", k2a_a2_blend, 0.14)]:
        out["rate_sensitivity_50_vs_40_60"][base_name] = {}
        for rate in (0.04, 0.05, 0.06):
            net, levs, ratios, _ = run_vol_managed_margin(base_ser, 1.5, tvol, rate)
            r_key = f"rate_{int(rate*100)}pct"
            out["rate_sensitivity_50_vs_40_60"][base_name][r_key] = {}
            for wname, (w0, w1) in windows.items():
                sd, (s_net, s_lev, s_rat) = slice_window(dates, [net, levs, ratios], w0, w1)
                w_drag = sum(max(0.0, l - 1.0) * (rate / 252.0) for l in s_lev) / (len(s_lev) / 252.0) * 100.0
                out["rate_sensitivity_50_vs_40_60"][base_name][r_key][wname] = compute_metrics(
                    sd, s_net, lev_series=s_lev, debt_ratio_series=s_rat, interest_paid_pct_per_yr=w_drag
                )

    return out


# ==============================================================================
# PART 1B: Pure Synthetic 6-World Cross-Asset Stress Test (400 paths x 10 yrs)
# ==============================================================================
def gen_cross_asset_world(wid: str, n_years: int = 10, dpm: int = 21):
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
        # Defaults: W1 Normal US bull + A-share flat
        mu_s, v_s = 0.095, 0.16
        alpha_n = 0.022
        mu_a, v_a = 0.065, 0.165  # A-Div TR
        mu_g, v_g = 0.060, 0.145  # Gold RMB
        mu_b, v_b = 0.036, 0.055  # 30Y CGB
        rho_us_a = 0.25
        rho_us_g = -0.05
        rho_us_b = -0.15

        if wid == "W2":
            # US flat / Tech reversal + Gold & Value strong
            mu_s, v_s = 0.030, 0.17
            alpha_n = -0.025
            mu_a, v_a = 0.090, 0.165
            mu_g, v_g = 0.095, 0.150
        elif wid == "W3":
            # 2008-like 18m global slow bear (months 30..48), Gold + CGB hedge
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
            # 2020-like 2m V-crash + 4m rapid V-rebound (months 48..54)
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
            # 2022-like 12m global inflation / US tech bear (-30%) + Gold (+10%) + CGB (+4%)
            if 42 <= m < 54:
                mu_s, v_s = -0.24, 0.24
                alpha_n = -0.10
                mu_a, v_a = -0.06, 0.18
                mu_g, v_g = 0.10, 0.15
                mu_b, v_b = 0.04, 0.06
                rho_us_a = 0.35
                rho_us_b = 0.10
        elif wid == "W6":
            # Worst-case stress: simultaneous equity + gold + bond correlation spike (months 48..60)
            if 48 <= m < 60:
                mu_s, v_s = -0.22, 0.24
                alpha_n = -0.04
                mu_a, v_a = -0.18, 0.21
                mu_g, v_g = -0.10, 0.18
                mu_b, v_b = -0.05, 0.09
                rho_us_a = 0.65
                rho_us_g = 0.55
                rho_us_b = 0.55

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


def eval_synth_path(rets: list[float], ref_vol: float | None = None) -> tuple[float, float, float, float, float | None]:
    n = len(rets)
    yrs = n / 252.0
    nav = 1.0
    peak = 1.0
    mdd = 0.0
    for r in rets:
        nav *= 1.0 + r
        if nav > peak:
            peak = nav
        dd = nav / peak - 1.0
        if dd < mdd:
            mdd = dd
    cagr = nav ** (1.0 / yrs) - 1.0
    mu = sum(rets) / n
    var = sum((x - mu) ** 2 for x in rets) / (n - 1)
    vol = math.sqrt(var * 252.0)
    sharpe = (mu * 252.0 - RF_ANNUAL) / vol if vol > 1e-9 else 0.0
    eq_cagr = None
    if ref_vol is not None and vol > 1e-9:
        k = ref_vol / vol
        rf_d = RF_ANNUAL / 252.0
        enav = 1.0
        for r in rets:
            enav *= max(1e-6, 1.0 + rf_d + k * (r - rf_d))
        eq_cagr = enav ** (1.0 / yrs) - 1.0
    return cagr, vol, sharpe, mdd, eq_cagr


def run_synth_cross_asset(spx, ndx, adiv, gold, cgb, cost=0.0010, rate=0.05) -> dict:
    n = len(spx)
    dpm = 21
    qtr = 63

    # 1. 100% SPX
    # 2. 50/50 US (monthly rebalanced)
    # 3. RMB Core 1.0x: [0.225 SPX, 0.225 NDX, 0.20 A_DIV, 0.20 GOLD, 0.15 CGB] quarterly rebalanced
    def run_static(w_tgt, rebal_period):
        w = list(w_tgt)
        rets = [0.0] * n
        for t in range(n):
            rv = (spx[t], ndx[t], adiv[t], gold[t], cgb[t])
            g = sum(w[i] * rv[i] for i in range(5))
            inv = 1.0 / (1.0 + g)
            w = [w[i] * (1.0 + rv[i]) * inv for i in range(5)]
            if (t + 1) % rebal_period == 0 and t + 1 < n:
                tr = sum(abs(w_tgt[i] - w[i]) for i in range(5)) * 0.5
                g = (1.0 + g) * (1.0 - tr * 2.0 * cost) - 1.0
                w = list(w_tgt)
            rets[t] = g
        return rets

    r_spx = spx[:]
    r_us50 = run_static([0.50, 0.50, 0.0, 0.0, 0.0], dpm)
    w_core = [0.225, 0.225, 0.20, 0.20, 0.15]
    r_core1x = run_static(w_core, qtr)

    # Collateral-smart Vol-Managed RMB Core:
    # NEVER borrow at 5% to hold 3% CGB!
    # Keep 15% self-funded CGB; scale the 85% risk-assets sleeve (SPX, NDX, A_DIV, GOLD)
    # ONLY when risk-sleeve > 210d SMA AND trailing 20d core vol < target_vol, AND dd > -8%.
    # Target total leverage cap = 1.3x or 1.5x (meaning risk-sleeve weight goes from 0.85 up to cap - 0.15 = 1.15 or 1.35).
    def run_smart_margin(cap: float, target_vol: float = 0.14):
        # Compute strictly causal cumulative nav of the risk sleeve (renormalized 0.85 weights)
        w_risk_unit = [0.225 / 0.85, 0.225 / 0.85, 0.20 / 0.85, 0.20 / 0.85]
        risk_nav = [1.0] * (n + 1)
        ps_risk = [0.0] * (n + 2)
        ps_risk[1] = 1.0
        for t in range(n):
            rg = (
                w_risk_unit[0] * spx[t]
                + w_risk_unit[1] * ndx[t]
                + w_risk_unit[2] * adiv[t]
                + w_risk_unit[3] * gold[t]
            )
            risk_nav[t + 1] = risk_nav[t] * (1.0 + rg)
            ps_risk[t + 2] = ps_risk[t + 1] + risk_nav[t + 1]

        # Run strategy strictly causally using <= t-1 info
        core_nav = 1.0
        core_peak = 1.0
        ring = []
        rets = [0.0] * n
        prev_L = 1.0
        min_maint = 99.0
        breach_140 = False
        breach_130 = False

        for t in range(n):
            if t < 210:
                L_t = 1.0
            else:
                dd = core_nav / core_peak - 1.0
                sma210 = (ps_risk[t + 1] - ps_risk[t - 209]) / 210.0
                above_sma = risk_nav[t] >= sma210
                if dd <= -0.08 or not above_sma:
                    L_t = 1.0
                else:
                    mu = sum(ring) / 20.0
                    var = sum((x - mu) ** 2 for x in ring) / 19.0
                    v20 = math.sqrt(var * 252.0)
                    L_t = max(1.0, min(cap, target_vol / max(v20, 0.04)))

            borrow = max(0.0, L_t - 1.0)
            # Allocate borrow strictly onto the risk sleeve; CGB remains 0.15
            risk_alloc = 0.85 + borrow
            rg = (
                w_risk_unit[0] * spx[t]
                + w_risk_unit[1] * ndx[t]
                + w_risk_unit[2] * adiv[t]
                + w_risk_unit[3] * gold[t]
            )
            gross_asset_ret = risk_alloc * rg + 0.15 * cgb[t]
            interest_d = borrow * (rate / 252.0)
            rebal_fee = cost * abs(L_t - prev_L)
            # quarterly base rebalance fee approx
            q_fee = (0.0005 * 2 * cost) if ((t + 1) % qtr == 0) else 0.0

            if borrow > 1e-8:
                assets_end = L_t + gross_asset_ret
                debt_end = borrow * (1.0 + rate / 252.0)
                ratio = assets_end / debt_end
                if ratio < min_maint:
                    min_maint = ratio
                if ratio < 1.40:
                    breach_140 = True
                if ratio < 1.30:
                    breach_130 = True

            net = gross_asset_ret - interest_d - rebal_fee - q_fee
            rets[t] = net

            # Update causal state on core 1x proxy + ring
            r_1x = 0.85 * rg + 0.15 * cgb[t]
            core_nav *= 1.0 + r_1x
            if core_nav > core_peak:
                core_peak = core_nav
            ring.append(r_1x)
            if len(ring) > 20:
                ring.pop(0)
            prev_L = L_t

        return rets, min_maint, breach_140, breach_130

    r_core13, mm13, b140_13, b130_13 = run_smart_margin(1.3, 0.14)
    r_core15, mm15, b140_15, b130_15 = run_smart_margin(1.5, 0.14)
    return {
        "SPX": (r_spx, None, False, False),
        "US50_50": (r_us50, None, False, False),
        "Core_1.0x": (r_core1x, None, False, False),
        "Core_1.3x": (r_core13, mm13, b140_13, b130_13),
        "Core_1.5x": (r_core15, mm15, b140_15, b130_15),
    }


def part1b_synthetic_worlds(n_paths: int = 400) -> dict:
    random.seed(20261214)
    worlds = ["W1", "W2", "W3", "W4", "W5", "W6"]
    names = ["SPX", "US50_50", "Core_1.0x", "Core_1.3x", "Core_1.5x"]
    out = {}

    for wid in worlds:
        acc = {
            k: {"cagr": [], "vol": [], "sharpe": [], "eq_cagr": [], "mdd": [], "mm": [], "b140": 0, "b130": 0, "beat_spx": 0, "beat_us50": 0}
            for k in names
        }
        for _ in range(n_paths):
            data = gen_cross_asset_world(wid)
            res = run_synth_cross_asset(*data)
            c_spx, _, _, _, _ = eval_synth_path(res["SPX"][0])
            c_us, v_us, _, _, _ = eval_synth_path(res["US50_50"][0])
            for k in names:
                rets, mm, b140, b130 = res[k]
                c, v, sh, mdd, eqc = eval_synth_path(rets, ref_vol=v_us)
                acc[k]["cagr"].append(c)
                acc[k]["vol"].append(v)
                acc[k]["sharpe"].append(sh)
                acc[k]["eq_cagr"].append(eqc)
                acc[k]["mdd"].append(mdd)
                if mm is not None and mm < 90.0:
                    acc[k]["mm"].append(mm)
                if b140:
                    acc[k]["b140"] += 1
                if b130:
                    acc[k]["b130"] += 1
                if c > c_spx:
                    acc[k]["beat_spx"] += 1
                if c > c_us:
                    acc[k]["beat_us50"] += 1

        out[wid] = {}
        for k in names:
            d = acc[k]
            mdd_sorted = sorted(d["mdd"])
            p90_mdd = mdd_sorted[int(0.10 * n_paths)]
            mm_sorted = sorted(d["mm"])
            out[wid][k] = {
                "cagr_pct": round(mean(d["cagr"]) * 100.0, 2),
                "vol_pct": round(mean(d["vol"]) * 100.0, 2),
                "sharpe": round(mean(d["sharpe"]), 2),
                "eq_vol_cagr_pct": round(mean(d["eq_cagr"]) * 100.0, 2),
                "mdd_pct": round(mean(d["mdd"]) * 100.0, 1),
                "p90_mdd_pct": round(p90_mdd * 100.0, 1),
                "beat_spx_pct": round(100.0 * d["beat_spx"] / n_paths, 0),
                "beat_us50_pct": round(100.0 * d["beat_us50"] / n_paths, 0),
                "worst10_maint_ratio_pct": round(mm_sorted[max(0, int(0.10 * len(mm_sorted)))] * 100.0, 1) if mm_sorted else None,
                "breach_140_pct": round(100.0 * d["b140"] / n_paths, 1),
                "breach_130_pct": round(100.0 * d["b130"] / n_paths, 1),
            }
    return out


def main():
    parser = argparse.ArgumentParser(description="Step 1 Probe 1: Base-Core + Vol-Targeted Moderate Margin")
    parser.add_argument("--out", type=pathlib.Path, default=OUT_JSON, help="Output JSON path")
    args = parser.parse_args()
    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    p1a = part1a_real_20yr()
    print("=== PART 1A SANITY CHECK ===")
    print("NDX cross-check max_abs_diff:", p1a["ndx_reconstruct_max_abs_diff"])
    for wname in ["full_2006_2026", "design_2006_2015", "exam_2016_2026"]:
        print(f"\n--- {wname} ---")
        for k, v in p1a["windows"][wname].items():
            print(
                f"  {k:22s}: 252={v['cagr_252_pct']:5.2f}% (cal={v['cagr_cal_pct']:5.2f}%) "
                f"vol={v['vol_pct']:5.2f}% sh={v['sharpe']:4.2f} eqV={v['eq_vol_cagr_pct']:5.2f}% "
                f"mdd={v['mdd_pct']:6.2f}% min100={v['min_100w']:5.1f} ratio={v.get('min_maint_ratio_pct')} drag={v.get('interest_drag_pct_yr')}"
            )

    p1b = part1b_synthetic_worlds(400)
    print("\n=== PART 1B SYNTHETIC 6-WORLD STRESS TEST (400 paths x 10y, 5% rate, 0.1% cost) ===")
    for wid, wres in p1b.items():
        print(f"\n--- {wid} ---")
        for k, v in wres.items():
            print(
                f"  {k:10s}: CAGR={v['cagr_pct']:5.2f}% Vol={v['vol_pct']:5.2f}% Sh={v['sharpe']:4.2f} "
                f"EqV={v['eq_vol_cagr_pct']:5.2f}% MDD={v['mdd_pct']:5.1f}% (P90={v['p90_mdd_pct']:5.1f}%) "
                f"WinSPX={v['beat_spx_pct']:3.0f}% WinUS50={v['beat_us50_pct']:3.0f}% "
                f"MaintP10={v['worst10_maint_ratio_pct']} B140={v['breach_140_pct']}% B130={v['breach_130_pct']}%"
            )

    out_path.write_text(json.dumps({"part1a_real_20yr": p1a, "part1b_synthetic_6w": p1b}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
