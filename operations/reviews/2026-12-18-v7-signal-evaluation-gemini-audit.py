#!/usr/bin/env python3
"""Independent read-only forensic & statistical audit for PR #412 (Gemini Review).

Strict research boundaries:
- Read-only verification only: opens market.sqlite with mode=ro&immutable=1 + query_only=ON.
- All database queries are strictly capped at date <= '2026-09-30'.
- Does NOT run 12-1 or any strategy/factor return screening on 513100/513500.
- Does NOT reuse compute_ic_series from operations/reviews/diag/v4/v4-r1b-orchestrator-ic-recompute.py;
  recomputes all 119 rows x 5 Rank IC columns independently from scratch.

Modes:
  python3 operations/reviews/2026-12-18-v7-signal-evaluation-gemini-audit.py
      -> Runs offline arithmetic counterexamples + vectorized 5,000-sim Monte Carlo power/bias audit (NumPy only).
  python3 operations/reviews/2026-12-18-v7-signal-evaluation-gemini-audit.py --db data/market.sqlite
      -> Also verifies pinned DB SHA-256 and runs all forensic DB, QDII premium, holiday gap,
         state S migration, and independent Rank IC checks (requires pandas).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import runpy
import sqlite3
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PAIR_CSV = ROOT / "results" / "v7-signal-evaluation" / "pair.csv"
RIC_CSV = ROOT / "results" / "v7-signal-evaluation" / "rank-ic.csv"
BLEND_PY = ROOT / "src" / "report" / "blend.py"
DB_SHA = "0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8"

# Hardcoded V4 17-index panel (do not import compute_ic_series from V4 script)
CN_INDEX = {
    "H00300": "沪深300",
    "H00905": "中证500",
    "H00852": "中证1000",
    "H00922": "中证红利",
    "H00986": "能源",
    "H00987": "原材料",
    "H00988": "工业",
    "H00989": "可选消费",
    "H00990": "主要消费",
    "H00991": "医药",
    "H00992": "金融地产",
    "H00993": "信息技术",
    "H00994": "通信",
    "H00995": "公用事业",
}
OVERSEAS = {
    "HSI": "恒生指数",
    "XNDX": "纳指100",
    "^SP500TR": "标普500",
}


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def run_offline_scoring_and_power() -> None:
    print("================ OFFLINE 1. ARITHMETIC COUNTEREXAMPLES ================")

    def eval_example(
        name: str,
        y_list: list[float],
        g_list: list[int],
        p0: float = 0.50,
        p1_pos: float = 0.75,
        p1_neg: float = 0.25,
    ) -> tuple[float, float, float]:
        bits, briers, payoffs = [], [], []
        for y, g in zip(y_list, g_list):
            d = 1 if y > 0 else 0
            p1 = p1_pos if g > 0 else p1_neg
            q0 = p0 if d == 1 else (1.0 - p0)
            q1 = p1 if d == 1 else (1.0 - p1)
            bits.append(math.log2(q1 / q0))
            briers.append((d - p0) ** 2 - (d - p1) ** 2)
            a = 1.0 if g > 0 else -1.0
            payoffs.append(a * y / 2.0)
        mean_bits = float(np.mean(bits))
        mean_brier = float(np.mean(briers))
        sum_payoff = float(np.sum(payoffs))
        hit = sum((y > 0) == (g > 0) for y, g in zip(y_list, g_list)) / len(y_list)
        print(
            f"  {name}:\n"
            f"    Hit={hit:.0%} | mean log2(q1/q0)={mean_bits:+.4f} bits | "
            f"Brier gain={mean_brier:+.4f} | 4-period gross payoff vs 50/50={sum_payoff:+.2%}"
        )
        return mean_bits, mean_brier, sum_payoff

    b1, br1, py1 = eval_example(
        "PR #412 75%-hit NEGATIVE-EV trap (3 wins +1%, 1 loss -5%)",
        [+0.01, +0.01, -0.01, +0.05],
        [+1, +1, -1, -1],
        p0=0.50,
        p1_pos=0.75,
        p1_neg=0.25,
    )
    check(abs(b1 - 0.18872187554) < 1e-6 and abs(br1 - 0.0625) < 1e-9 and abs(py1 - (-0.01)) < 1e-9, "75%-hit mismatch")

    b2, br2, py2 = eval_example(
        "Mirror 1: 50%-hit Magnitude-only POSITIVE-EV (+4% win / -1% loss)",
        [+0.04, -0.01, -0.04, +0.01],
        [+1, +1, -1, -1],
        p0=0.50,
        p1_pos=0.50,
        p1_neg=0.50,
    )
    check(abs(b2) < 1e-12 and abs(br2) < 1e-12 and abs(py2 - 0.03) < 1e-9, "magnitude mirror mismatch")

    p_hit = 0.40
    cmi_40 = 1.0 - (-p_hit * math.log2(p_hit) - (1.0 - p_hit) * math.log2(1.0 - p_hit))
    ev_follow = (0.40 * 0.05 - 0.60 * 0.015) / 2.0
    print(
        f"  Mirror 2: 40%-hit convex paradox (+5% win / -1.5% loss):\n"
        f"    Follow G earns {ev_follow*12:+.2%}/yr gross, yet P(D=1|G=+)=0.40 < 0.50 -> "
        f"binary log-score rewards -G (+{cmi_40:.4f} bits) which LOSES {-ev_follow*12:+.2%}/yr"
    )
    check(abs(ev_follow * 12 - 0.066) < 1e-9 and abs(cmi_40 - 0.0290494) < 1e-5, "40%-hit paradox mismatch")

    print("\n================ OFFLINE 2. VECTORIZED MONTE CARLO (N=140, 5000 SIMS, SEED=20261218) ================")
    rng = np.random.default_rng(20261218)

    def vec_pr412_sim(
        n_months: int,
        state_probs: np.ndarray,
        p_g_pos: float,
        base_p: float,
        edge_dp: float,
        n_sims: int = 5000,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        k_states = len(state_probs)
        states = rng.choice(k_states, size=(n_sims, n_months), p=state_probs)
        gs = (rng.random((n_sims, n_months)) < p_g_pos).astype(np.int32)
        p_pos = np.clip(base_p + edge_dp / 2.0, 0.02, 0.98)
        p_neg = np.clip(base_p - edge_dp / 2.0, 0.02, 0.98)
        ds = (rng.random((n_sims, n_months)) < np.where(gs == 1, p_pos, p_neg)).astype(np.int32)

        n_s = np.zeros((n_sims, k_states), dtype=np.int32)
        w_s = np.zeros((n_sims, k_states), dtype=np.int32)
        n_sg = np.zeros((n_sims, k_states, 2), dtype=np.int32)
        w_sg = np.zeros((n_sims, k_states, 2), dtype=np.int32)
        idx = np.arange(n_sims)
        scores = np.zeros((n_sims, n_months), dtype=np.float64)
        colds = np.zeros(n_sims, dtype=np.int32)
        for t in range(n_months):
            s = states[:, t]
            g = gs[:, t]
            d = ds[:, t]
            ns = n_s[idx, s]
            ws = w_s[idx, s]
            nsg = n_sg[idx, s, g]
            wsg = w_sg[idx, s, g]
            p0 = np.where(ns == 0, 0.5, (ws + 1.0) / (ns + 2.0))
            is_cold = nsg == 0
            p1 = np.where(is_cold, p0, (wsg + 1.0) / (nsg + 2.0))
            colds += is_cold.astype(np.int32)
            q0 = np.where(d == 1, p0, 1.0 - p0)
            q1 = np.where(d == 1, p1, 1.0 - p1)
            scores[:, t] = np.log2(q1 / q0)
            n_s[idx, s] += 1
            w_s[idx, s] += d
            n_sg[idx, s, g] += 1
            w_sg[idx, s, g] += d
        means = scores.mean(axis=1)
        ses = scores.std(axis=1, ddof=1) / math.sqrt(n_months)
        tstats = np.divide(means, ses, out=np.zeros_like(means), where=ses > 0)
        return means, tstats, colds / n_months

    p_s_old = np.array([24, 9, 36, 84], dtype=float)
    p_s_old /= p_s_old.sum()
    p_s_us = np.array([4, 6, 44, 99], dtype=float)
    p_s_us /= p_s_us.sum()
    p_s_1 = np.array([1.0])

    print("--- Null finite-sample negative bias (edge_dp=0, base_p=0.55) ---")
    for sname, sp in [
        ("4-state S_old (24/9/36/84)", p_s_old),
        ("4-state S_us (4/6/44/99)", p_s_us),
        ("1-state pooled (no S split)", p_s_1),
    ]:
        for pg in (0.50, 0.75):
            m, ts, cf = vec_pr412_sim(140, sp, pg, 0.55, 0.0, n_sims=5000)
            check(m.mean() < 0, f"expected negative finite-sample bias for {sname}")
            print(
                f"  {sname:28s} P(G=+1)={pg:.2f}: mean={m.mean():+.4f} bits, "
                f"p05={np.quantile(m, 0.05):+.4f}, p50={np.median(m):+.4f}, p95={np.quantile(m, 0.95):+.4f}, "
                f"P(>0)={(m>0).mean():.1%}, P(t>1.96)={(ts>1.96).mean():.2%}, cold={cf.mean():.1%}"
            )

    print("\n--- Minimum detectable directional edge (N=140, P(G=+1)=0.70, base_p=0.55) ---")
    for edge_dp in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        pg = 0.70
        p1 = 0.55 + edge_dp / 2.0
        p0 = 0.55 - edge_dp / 2.0
        pm = pg * p1 + (1.0 - pg) * p0
        h_d = -(pm * math.log2(pm) + (1.0 - pm) * math.log2(1.0 - pm))
        h_dg = pg * (-(p1 * math.log2(p1) + (1.0 - p1) * math.log2(1.0 - p1))) + (1.0 - pg) * (
            -(p0 * math.log2(p0) + (1.0 - p0) * math.log2(1.0 - p0))
        )
        true_cmi = h_d - h_dg
        m4, ts4, _ = vec_pr412_sim(140, p_s_old, pg, 0.55, edge_dp, n_sims=5000)
        m1, ts1, _ = vec_pr412_sim(140, p_s_1, pg, 0.55, edge_dp, n_sims=5000)
        print(
            f"  delta_p={edge_dp:+.0%} (true I={true_cmi:.4f} bits): "
            f"4-state mean={m4.mean():+.4f} Power(t>1.96)={(ts4>1.96).mean():5.1%} | "
            f"1-state mean={m1.mean():+.4f} Power(t>1.96)={(ts1>1.96).mean():5.1%}"
        )

    print("\n--- Power & false-accept/reject comparison (N=140, 5000 sims, sigma_y=3.5%/mo, t>1.96) ---")
    n_months, n_sims, sigma_y = 140, 5000, 0.035
    k_states = len(p_s_old)
    idx = np.arange(n_sims)

    def run_dgp(label: str, gen_fn) -> tuple[float, float, float, float]:
        states = rng.choice(k_states, size=(n_sims, n_months), p=p_s_old)
        x_arr, y_arr = gen_fn(n_sims, n_months)
        g_arr = (x_arr > 0).astype(np.int32)
        d_arr = (y_arr > 0).astype(np.int32)

        n_s = np.zeros((n_sims, k_states), np.int32)
        w_s = np.zeros((n_sims, k_states), np.int32)
        n_sg = np.zeros((n_sims, k_states, 2), np.int32)
        w_sg = np.zeros((n_sims, k_states, 2), np.int32)
        sc = np.zeros((n_sims, n_months))
        for t in range(n_months):
            s, g, d = states[:, t], g_arr[:, t], d_arr[:, t]
            ns, ws = n_s[idx, s], w_s[idx, s]
            nsg, wsg = n_sg[idx, s, g], w_sg[idx, s, g]
            p0 = np.where(ns == 0, 0.5, (ws + 1.0) / (ns + 2.0))
            p1 = np.where(nsg == 0, p0, (wsg + 1.0) / (nsg + 2.0))
            q0 = np.where(d == 1, p0, 1.0 - p0)
            q1 = np.where(d == 1, p1, 1.0 - p1)
            sc[:, t] = np.log2(q1 / q0)
            n_s[idx, s] += 1
            w_s[idx, s] += d
            n_sg[idx, s, g] += 1
            w_sg[idx, s, g] += d
        m_sc = sc.mean(axis=1)
        se_sc = sc.std(axis=1, ddof=1) / math.sqrt(n_months)
        t_sc = np.divide(m_sc, se_sc, out=np.zeros_like(m_sc), where=se_sc > 0)

        a = np.where(g_arr == 1, 1.0, -1.0)
        csum_a = np.cumsum(a, axis=1)
        a_bar_prev = np.zeros_like(a)
        a_bar_prev[:, 1:] = csum_a[:, :-1] / np.arange(1, n_months)[None, :]
        dr = 0.5 * (a[:, 1:] - a_bar_prev[:, 1:]) * y_arr[:, 1:]
        m_ev = dr.mean(axis=1)
        se_ev = dr.std(axis=1, ddof=1) / math.sqrt(n_months - 1)
        t_ev = np.divide(m_ev, se_ev, out=np.zeros_like(m_ev), where=se_ev > 0)

        pr_pass = float((t_sc > 1.96).mean())
        ev_pass = float((t_ev > 1.96).mean())
        print(
            f"  {label}:\n"
            f"    PR#412 8-cell log-score : mean={m_sc.mean():+.4f} bits | P(mean>0)={(m_sc>0).mean():5.1%} | Pass(t>1.96)={pr_pass:5.1%}\n"
            f"    Alt Economic Gain (GW)  : ann_EV={m_ev.mean()*12:+.2%}/yr | P(EV>0)={(m_ev>0).mean():5.1%} | Pass(t>1.96)={ev_pass:5.1%}"
        )
        return float(m_sc.mean()), pr_pass, float(m_ev.mean() * 12), ev_pass

    run_dgp(
        "DGP-0: Pure NULL + constant bias (+6%/yr favoring 513100, useless X)",
        lambda s, n: (rng.normal(0.5, 1.0, (s, n)), 0.005 + rng.normal(0.0, sigma_y, (s, n))),
    )
    m_c0, p_c0, ev_c0, ep_c0 = run_dgp(
        "DGP-C0: Constant signal (always 513100) + drift (+6%/yr)",
        lambda s, n: (np.ones((s, n)), 0.005 + rng.normal(0.0, sigma_y, (s, n))),
    )
    check(p_c0 == 0.0 and ep_c0 == 0.0 and m_c0 == 0.0 and ev_c0 == 0.0, "constant signal must pass 0%")

    _, p_a1, _, ep_a1 = run_dgp(
        "DGP-A1: Genuine linear edge (~+3.2%/yr gross vs static, true IC~0.20)",
        lambda s, n: (lambda x: (x, 0.004 + 0.0072 * x + rng.normal(0.0, sigma_y, (s, n))))(
            rng.normal(0.4, 1.0, (s, n))
        ),
    )
    run_dgp(
        "DGP-A2: Strong linear edge (~+5.2%/yr gross vs static, true IC~0.32)",
        lambda s, n: (lambda x: (x, 0.004 + 0.0120 * x + rng.normal(0.0, sigma_y, (s, n))))(
            rng.normal(0.4, 1.0, (s, n))
        ),
    )

    def gen_skew(s: int, n: int) -> tuple[np.ndarray, np.ndarray]:
        x = rng.choice([-1.0, 1.0], size=(s, n))
        hit = rng.random((s, n)) < 0.50
        mag = np.where(hit, rng.uniform(0.03, 0.06, (s, n)), rng.uniform(0.01, 0.026, (s, n)))
        return x, np.where(hit, x * mag, -x * mag)

    _, p_b, _, ep_b = run_dgp("DGP-B: Magnitude-only skewed edge (50% hit, 0 true bits, +8.1%/yr gross EV!)", gen_skew)
    check(p_b < 0.002 and ep_b > 0.99, "skewed magnitude signal should fail PR #412 and pass Alt test")

    def gen_trap(s: int, n: int) -> tuple[np.ndarray, np.ndarray]:
        x = rng.choice([-1.0, 1.0], size=(s, n))
        hit = rng.random((s, n)) < 0.75
        return x, np.where(hit, x * 0.01, -x * 0.05)

    _, p_c, _, ep_c = run_dgp("DGP-C: 75%-hit Negative-EV Trap (+1% win, -5% loss, -3.0%/yr gross EV!)", gen_trap)
    check(p_c > 0.80 and ep_c < 0.002, "75%-hit trap should pass PR #412 and fail Alt test")
    check(ep_a1 > p_a1, "Alt test should have higher power on +3.2%/yr linear edge")


def run_db_audit(db_path: Path) -> None:
    import pandas as pd

    with db_path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    check(digest == DB_SHA, f"market.sqlite SHA-256 mismatch: {digest} != {DB_SHA}")

    con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    con.execute("PRAGMA query_only=ON")

    try:
        print("\n================ DB 1. METADATA, CORP ACTIONS, SPLITS & NAV VISIBILITY (<=2026-09-30) ================")
        for tbl in ("cash_dividends", "v4_corp_action", "v4_event", "v4_move_check", "v4_carrier_block"):
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({tbl})").fetchall()]
            date_col = next((c for c in ("ex_date", "date") if c in cols), None)
            q = f"SELECT COUNT(*) FROM {tbl} WHERE code IN ('513100','513500')"
            if date_col:
                q += f" AND {date_col} <= '2026-09-30'"
            cnt = con.execute(q).fetchone()[0]
            print(f"  {tbl:18s}: count={cnt}")
            check(cnt == 0, f"expected 0 corporate-action rows in {tbl} for 513100/513500")

        cal_14_26 = [
            r[0]
            for r in con.execute(
                "SELECT date FROM calendar WHERE date BETWEEN '2014-01-15' AND '2026-09-30' ORDER BY date"
            ).fetchall()
        ]
        cal_set = set(cal_14_26)
        for code, exp_halt in (("513100", "2022-01-13"), ("513500", "2022-03-29")):
            df_r = pd.read_sql_query(
                "SELECT date, open, close, volume, amount FROM bars "
                "WHERE code=? AND adj='raw' AND date BETWEEN '2014-01-15' AND '2026-09-30' ORDER BY date",
                con,
                params=(code,),
            )
            df_h = pd.read_sql_query(
                "SELECT date, close FROM bars "
                "WHERE code=? AND adj='hfq' AND date BETWEEN '2014-01-15' AND '2026-09-30' ORDER BY date",
                con,
                params=(code,),
            )
            missing = sorted(cal_set - set(df_r["date"]))
            check(missing == [exp_halt], f"{code} missing halt days mismatch: {missing}")
            ratio = (df_h.set_index("date")["close"] / df_r.set_index("date")["close"]).dropna()
            jumps = ratio.pct_change().abs()
            jumps = jumps[jumps > 0.005]
            zero_amt = int(((df_r["amount"].isna()) | (df_r["amount"] <= 0)).sum())
            df_h["ret"] = df_h["close"].pct_change()
            lim = df_h[df_h["ret"].abs() >= 0.095][["date", "ret"]]
            print(
                f"  [{code}] cal={len(cal_14_26)}, missing={missing}, hfq/raw_jumps={jumps.to_dict()}, "
                f"zero_or_null_amount={zero_amt}, limit_moves={[(r['date'], round(r['ret'], 4)) for _, r in lim.iterrows()]}"
            )

        fx_dates = {
            r[0]
            for r in con.execute(
                "SELECT date FROM bars WHERE code='USDCNY' AND adj='raw' AND date BETWEEN '2006-01-04' AND '2026-09-30'"
            ).fetchall()
        }
        cal_06_26 = {
            r[0]
            for r in con.execute(
                "SELECT date FROM calendar WHERE date BETWEEN '2006-01-04' AND '2026-09-30'"
            ).fetchall()
        }
        fx_miss = len(cal_06_26 - fx_dates)
        check(fx_miss == 0, f"expected 0 missing USDCNY CN trading days, got {fx_miss}")
        print(f"  [USDCNY] CN trading days 2006..2026-09={len(cal_06_26)}, missing={fx_miss}")

        fx_s = (
            pd.read_sql_query(
                "SELECT date, close FROM bars WHERE code='USDCNY' AND adj='raw' AND date<='2026-09-30' ORDER BY date",
                con,
                parse_dates=["date"],
            )
            .set_index("date")["close"]
        )
        print("  --- fund_nav(d) correlation vs US index (2023-12-01..2026-09-30) ---")
        for etf, idx_code in (("513100", "XNDX"), ("513500", "^SP500TR")):
            nav = (
                pd.read_sql_query(
                    "SELECT date, unit_nav FROM fund_nav WHERE code=? AND date BETWEEN '2023-11-01' AND '2026-09-30' ORDER BY date",
                    con,
                    params=(etf,),
                    parse_dates=["date"],
                )
                .set_index("date")["unit_nav"]
            )
            us = (
                pd.read_sql_query(
                    "SELECT date, close FROM bars WHERE code=? AND adj='raw' AND date BETWEEN '2023-11-01' AND '2026-09-30' ORDER BY date",
                    con,
                    params=(idx_code,),
                    parse_dates=["date"],
                )
                .set_index("date")["close"]
            )
            r_nav = nav.loc["2023-12-01":].pct_change().dropna()
            r_same = (us.reindex(nav.index, method="ffill") * fx_s.reindex(nav.index, method="ffill")).pct_change()
            r_prev = (us.shift(1, freq="D").reindex(nav.index, method="ffill") * fx_s.reindex(nav.index, method="ffill")).pct_change()
            c_same = float(r_nav.corr(r_same.reindex(r_nav.index)))
            c_prev = float(r_nav.corr(r_prev.reindex(r_nav.index)))
            check(c_same > 0.999 and abs(c_prev) < 0.05, f"unexpected nav timing correlation for {etf}")
            st = con.execute(
                "SELECT subscribe_status, COUNT(*) FROM fund_nav "
                "WHERE code=? AND date BETWEEN '2023-12-01' AND '2026-09-30' GROUP BY subscribe_status ORDER BY subscribe_status",
                (etf,),
            ).fetchall()
            print(f"    {etf} vs {idx_code}: corr(same_US*FX)={c_same:.5f}, corr(prev_US*FX)={c_prev:+.5f}, subscribe_status={st}")

        print("\n================ DB 2. DECOMPOSITION OF PAIR.CSV (34 INTERVALS, 2023-12..2026-09) ================")
        with PAIR_CSV.open() as f:
            pair_rows = list(csv.DictReader(f))
        check(len(pair_rows) == 34, "expected 34 pair rows")

        bars_p, nav_p, us_p = {}, {}, {}
        for code in ("513100", "513500"):
            bars_p[code] = (
                pd.read_sql_query(
                    "SELECT date, open, close FROM bars WHERE code=? AND adj='raw' AND date BETWEEN '2023-11-20' AND '2026-09-30' ORDER BY date",
                    con,
                    params=(code,),
                )
                .set_index("date")
            )
            nav_p[code] = (
                pd.read_sql_query(
                    "SELECT date, unit_nav FROM fund_nav WHERE code=? AND date BETWEEN '2023-11-20' AND '2026-09-30' ORDER BY date",
                    con,
                    params=(code,),
                )
                .set_index("date")
            )
        for code in ("XNDX", "^SP500TR"):
            us_p[code] = (
                pd.read_sql_query(
                    "SELECT date, close FROM bars WHERE code=? AND adj='raw' AND date BETWEEN '2023-11-20' AND '2026-09-30' ORDER BY date",
                    con,
                    params=(code,),
                    parse_dates=["date"],
                )
                .set_index("date")["close"]
            )
        fx_p = (
            pd.read_sql_query(
                "SELECT date, close FROM bars WHERE code='USDCNY' AND adj='raw' AND date BETWEEN '2023-11-20' AND '2026-09-30' ORDER BY date",
                con,
                parse_dates=["date"],
            )
            .set_index("date")["close"]
        )
        cn_dates = pd.to_datetime(bars_p["513100"].index)
        idx_same_cny, idx_prev_cny = {}, {}
        for code in ("XNDX", "^SP500TR"):
            s = us_p[code]
            idx_same_cny[code] = s.reindex(cn_dates, method="ffill") * fx_p.reindex(cn_dates, method="ffill")
            idx_same_cny[code].index = idx_same_cny[code].index.strftime("%Y-%m-%d")
            idx_prev_cny[code] = s.shift(1, freq="D").reindex(cn_dates, method="ffill") * fx_p.reindex(cn_dates, method="ffill")
            idx_prev_cny[code].index = idx_prev_cny[code].index.strftime("%Y-%m-%d")

        all_cal = [
            r[0]
            for r in con.execute(
                "SELECT date FROM calendar WHERE date BETWEEN '2023-11-01' AND '2026-09-30' ORDER BY date"
            ).fetchall()
        ]
        cal_idx = {d: i for i, d in enumerate(all_cal)}

        recs = []
        for r in pair_rows:
            a, b = r["start"], r["end"]
            a_prev, b_prev = all_cal[cal_idx[a] - 1], all_cal[cal_idx[b] - 1]
            rc_500, rc_100 = float(r["return_513500"]), float(r["return_513100"])
            y_cls = rc_100 - rc_500
            y_opn = (bars_p["513100"].loc[b, "open"] / bars_p["513100"].loc[a, "open"] - 1.0) - (
                bars_p["513500"].loc[b, "open"] / bars_p["513500"].loc[a, "open"] - 1.0
            )
            rn_100 = nav_p["513100"].loc[b, "unit_nav"] / nav_p["513100"].loc[a, "unit_nav"] - 1.0
            rn_500 = nav_p["513500"].loc[b, "unit_nav"] / nav_p["513500"].loc[a, "unit_nav"] - 1.0
            y_nav = rn_100 - rn_500

            na_p_100 = nav_p["513100"].loc[:a_prev, "unit_nav"].iloc[-1]
            nb_p_100 = nav_p["513100"].loc[:b_prev, "unit_nav"].iloc[-1]
            na_p_500 = nav_p["513500"].loc[:a_prev, "unit_nav"].iloc[-1]
            nb_p_500 = nav_p["513500"].loc[:b_prev, "unit_nav"].iloc[-1]
            y_nav_p = (nb_p_100 / na_p_100 - 1.0) - (nb_p_500 / na_p_500 - 1.0)

            ri_p_100 = idx_prev_cny["XNDX"].loc[b] / idx_prev_cny["XNDX"].loc[a] - 1.0
            ri_p_500 = idx_prev_cny["^SP500TR"].loc[b] / idx_prev_cny["^SP500TR"].loc[a] - 1.0
            y_idx_p = ri_p_100 - ri_p_500

            ri_s_100 = idx_same_cny["XNDX"].loc[b] / idx_same_cny["XNDX"].loc[a] - 1.0
            ri_s_500 = idx_same_cny["^SP500TR"].loc[b] / idx_same_cny["^SP500TR"].loc[a] - 1.0
            y_idx_s = ri_s_100 - ri_s_500

            y_me = (bars_p["513100"].loc[b_prev, "close"] / bars_p["513100"].loc[a_prev, "close"] - 1.0) - (
                bars_p["513500"].loc[b_prev, "close"] / bars_p["513500"].loc[a_prev, "close"] - 1.0
            )

            iopv_100_a = na_p_100 * (idx_prev_cny["XNDX"].loc[a] / idx_same_cny["XNDX"].loc[a_prev])
            iopv_500_a = na_p_500 * (idx_prev_cny["^SP500TR"].loc[a] / idx_same_cny["^SP500TR"].loc[a_prev])
            iopv_100_b = nb_p_100 * (idx_prev_cny["XNDX"].loc[b] / idx_same_cny["XNDX"].loc[b_prev])
            iopv_500_b = nb_p_500 * (idx_prev_cny["^SP500TR"].loc[b] / idx_same_cny["^SP500TR"].loc[b_prev])
            p100_a = bars_p["513100"].loc[a, "close"] / iopv_100_a - 1.0
            p500_a = bars_p["513500"].loc[a, "close"] / iopv_500_a - 1.0
            p100_b = bars_p["513100"].loc[b, "close"] / iopv_100_b - 1.0
            p500_b = bars_p["513500"].loc[b, "close"] / iopv_500_b - 1.0
            d_rel_prem = (p100_b - p500_b) - (p100_a - p500_a)

            cal_gap = (pd.Timestamp(a) - pd.Timestamp(a_prev)).days
            us_between = int(
                ((us_p["^SP500TR"].index >= pd.Timestamp(a_prev)) & (us_p["^SP500TR"].index < pd.Timestamp(a))).sum()
            )
            recs.append(
                {
                    "a_prev": a_prev,
                    "a": a,
                    "b": b,
                    "cal_gap": cal_gap,
                    "us_between": us_between,
                    "rc_500": rc_500,
                    "rc_100": rc_100,
                    "rn_500": rn_500,
                    "rn_100": rn_100,
                    "ri_p_500": ri_p_500,
                    "ri_p_100": ri_p_100,
                    "y_cls": y_cls,
                    "y_opn": y_opn,
                    "y_me": y_me,
                    "y_nav": y_nav,
                    "y_nav_p": y_nav_p,
                    "y_idx_p": y_idx_p,
                    "y_idx_s": y_idx_s,
                    "p100_a": p100_a,
                    "p100_b": p100_b,
                    "p500_a": p500_a,
                    "p500_b": p500_b,
                    "d_rel_prem": d_rel_prem,
                }
            )
        pdf = pd.DataFrame(recs)
        for name, col in (
            ("ETF close (pair.csv)", "y_cls"),
            ("ETF open (same T+1 dates)", "y_opn"),
            ("ETF month-end close", "y_me"),
            ("Fund NAV (same dates)", "y_nav"),
            ("Fund NAV (prior CN day)", "y_nav_p"),
            ("US Index CNY (causal T-1)", "y_idx_p"),
            ("US Index CNY (same US date)", "y_idx_s"),
        ):
            w500 = int((pdf[col] < 0).sum())
            w100 = int((pdf[col] > 0).sum())
            ric = (w500 - w100) / len(pdf)
            flips = int(((pdf["y_cls"] > 0) != (pdf[col] > 0)).sum())
            mad = float((pdf["y_cls"] - pdf[col]).abs().mean())
            maxd = float((pdf["y_cls"] - pdf[col]).abs().max())
            corr = float(pdf["y_cls"].corr(pdf[col]))
            print(
                f"  {name:28s}: 513500={w500}/34, FixedSPX_IC={ric:+.6f} | flips={flips}/34 ({flips/34:.1%}) | "
                f"corr={corr:.3f} | MAD={mad:.2%}, Max={maxd:.2%}"
            )
        check(int(((pdf["y_cls"] > 0) != (pdf["y_idx_p"] > 0)).sum()) == 9, "expected 9/34 flips vs causal US index")

        for lbl, c500, c100 in (
            ("ETF close", "rc_500", "rc_100"),
            ("Fund NAV (same)", "rn_500", "rn_100"),
            ("US Index CNY (causal T-1)", "ri_p_500", "ri_p_100"),
        ):
            g500 = float((1.0 + pdf[c500]).prod() - 1.0)
            g100 = float((1.0 + pdf[c100]).prod() - 1.0)
            print(f"  Cum 2023-12..2026-09 {lbl:26s}: 513500={g500:+.2%}, 513100={g100:+.2%}, diff={g100-g500:+.2%}")

        print("  --- Daily causal IOPV-proxy premium extremes (2023-12-01..2026-09-30) ---")
        for etf, idx_code in (("513100", "XNDX"), ("513500", "^SP500TR")):
            prems = {}
            for d in bars_p[etf].index:
                if d < "2023-12-01":
                    continue
                dp = all_cal[cal_idx[d] - 1]
                if dp not in nav_p[etf].index:
                    continue
                iopv = nav_p[etf].loc[dp, "unit_nav"] * (idx_prev_cny[idx_code].loc[d] / idx_same_cny[idx_code].loc[dp])
                prems[d] = bars_p[etf].loc[d, "close"] / iopv - 1.0
            ps = pd.Series(prems)
            print(
                f"    {etf}: min={ps.min():+.2%} ({ps.idxmin()}), median={ps.median():+.2%}, "
                f"max={ps.max():+.2%} ({ps.idxmax()}), >5%={(ps>0.05).sum()}/{len(ps)}, >10%={(ps>0.10).sum()}/{len(ps)}"
            )

        print("  --- Highlighted 4 critical intervals in pair.csv ---")
        for key in ("2025-02-05", "2025-10-09", "2026-05-06", "2026-08-03"):
            r = pdf[pdf["a"] == key].iloc[0]
            print(
                f"    {r['a']}..{r['b']} (T={r['a_prev']}, gap={r['cal_gap']}d/{r['us_between']}US): "
                f"cls={r['y_cls']:+.2%}, opn={r['y_opn']:+.2%}, nav={r['y_nav']:+.2%}, idx={r['y_idx_p']:+.2%}, "
                f"dRelPrem={r['d_rel_prem']:+.2%}, p100={r['p100_a']:+.1%}->{r['p100_b']:+.1%}, p500={r['p500_a']:+.1%}->{r['p500_b']:+.1%}"
            )

        print("\n================ DB 3. HOLIDAY GAPS & STATE S MIGRATION (2014-01..2026-09) ================")
        us14_ts = pd.to_datetime(
            pd.read_sql_query(
                "SELECT date FROM bars WHERE code='^SP500TR' AND adj='raw' AND date BETWEEN '2014-01-01' AND '2026-09-30' ORDER BY date",
                con,
            )["date"]
        )
        ym_last: dict[str, tuple[int, str]] = {}
        for i, d in enumerate(cal_14_26):
            ym_last[d[:7]] = (i, d)
        gaps = []
        for ym in sorted(ym_last):
            i, t_day = ym_last[ym]
            if i + 1 >= len(cal_14_26):
                continue
            t1_day = cal_14_26[i + 1]
            us_cnt = int(((us14_ts >= pd.Timestamp(t_day)) & (us14_ts < pd.Timestamp(t1_day))).sum())
            gaps.append((t_day, t1_day, us_cnt))
        gdf = pd.DataFrame(gaps, columns=["T", "T1", "us_sessions"])
        ge2 = int((gdf["us_sessions"] >= 2).sum())
        ge4 = int((gdf["us_sessions"] >= 4).sum())
        max_us = int(gdf["us_sessions"].max())
        check(len(gdf) == 152 and ge2 == 37 and ge4 == 25 and max_us == 7, "holiday gap counts mismatch")
        print(f"  Month-end transitions 2014-01..2026-08: N={len(gdf)}, >=2 US sessions={ge2} ({ge2/len(gdf):.1%}), >=4 US={ge4}, max={max_us}")

        rebalance = runpy.run_path(str(BLEND_PY))["monthly_rebalance"]

        def load_close_all(code: str) -> pd.Series:
            df = pd.read_sql_query(
                "SELECT date, close FROM bars WHERE code=? AND adj='raw' AND date<='2026-09-30' ORDER BY date",
                con,
                params=(code,),
                parse_dates=["date"],
            )
            return df.set_index("date")["close"].astype(float)

        sessions = pd.to_datetime([d for d, in con.execute("SELECT date FROM calendar WHERE date<='2026-09-30' ORDER BY date")])
        h300, xndx, spx, fx = load_close_all("H00300"), load_close_all("XNDX"), load_close_all("^SP500TR"), load_close_all("USDCNY")

        mix_old = {
            "H00300": h300.reindex(sessions),
            "XNDX": xndx[xndx > 0].shift(1, freq="D").reindex(sessions, method="ffill") * fx[fx > 0].reindex(sessions, method="ffill"),
            "SPX": spx[spx > 0].shift(1, freq="D").reindex(sessions, method="ffill") * fx[fx > 0].reindex(sessions, method="ffill"),
        }
        parts_old = pd.DataFrame(mix_old).pct_change(fill_method=None).dropna()
        r_old, _ = rebalance(parts_old, {"H00300": 0.70, "XNDX": 0.15, "SPX": 0.15})
        lvl_old = (1.0 + r_old).cumprod()

        parts_us_cny = pd.DataFrame({"XNDX": mix_old["XNDX"], "SPX": mix_old["SPX"]}).pct_change(fill_method=None).dropna()
        r_us_cny, _ = rebalance(parts_us_cny, {"XNDX": 0.50, "SPX": 0.50})
        lvl_us_cny = (1.0 + r_us_cny).cumprod()

        mix_us_usd = {
            "XNDX": xndx[xndx > 0].shift(1, freq="D").reindex(sessions, method="ffill"),
            "SPX": spx[spx > 0].shift(1, freq="D").reindex(sessions, method="ffill"),
        }
        parts_us_usd = pd.DataFrame(mix_us_usd).pct_change(fill_method=None).dropna()
        r_us_usd, _ = rebalance(parts_us_usd, {"XNDX": 0.50, "SPX": 0.50})
        lvl_us_usd = (1.0 + r_us_usd).cumprod()

        mix_look = {
            "H00300": h300.reindex(sessions),
            "XNDX": xndx[xndx > 0].reindex(sessions, method="ffill") * fx[fx > 0].reindex(sessions, method="ffill"),
            "SPX": spx[spx > 0].reindex(sessions, method="ffill") * fx[fx > 0].reindex(sessions, method="ffill"),
        }
        parts_look = pd.DataFrame(mix_look).pct_change(fill_method=None).dropna()
        r_look, _ = rebalance(parts_look, {"H00300": 0.70, "XNDX": 0.15, "SPX": 0.15})
        lvl_look = (1.0 + r_look).cumprod()

        def to_state(lvl: pd.Series) -> pd.Series:
            x = lvl.pct_change(250, fill_method=None)
            y = lvl.pct_change(20, fill_method=None)
            lbl = pd.Series(index=lvl.index, dtype="object")
            for dt in lvl.index:
                if pd.notna(x.loc[dt]) and pd.notna(y.loc[dt]):
                    lbl.loc[dt] = ("+" if x.loc[dt] > 0 else "-") + ("+" if y.loc[dt] > 0 else "-")
            return lbl

        me_dates = pd.to_datetime([ym_last[ym][1] for ym in sorted(ym_last)])
        sdf = pd.DataFrame(
            {
                "S_old": to_state(lvl_old).reindex(me_dates),
                "S_us_cny": to_state(lvl_us_cny).reindex(me_dates),
                "S_us_usd": to_state(lvl_us_usd).reindex(me_dates),
                "S_look": to_state(lvl_look).reindex(me_dates),
            }
        ).dropna()
        dis_all = int((sdf["S_old"] != sdf["S_us_cny"]).sum())
        dis_21_24 = int((sdf.loc["2021-01-01":"2024-12-31", "S_old"] != sdf.loc["2021-01-01":"2024-12-31", "S_us_cny"]).sum())
        dis_lt = int((sdf["S_old"].str[0] != sdf["S_us_cny"].str[0]).sum())
        dis_fx = int((sdf["S_us_cny"] != sdf["S_us_usd"]).sum())
        dis_lok = int((sdf["S_old"] != sdf["S_look"]).sum())
        check(len(sdf) == 153 and dis_all == 53 and dis_21_24 == 20 and dis_lt == 23 and dis_fx == 16 and dis_lok == 6, "state mismatch")

        p14 = parts_old.loc["2014-01-15":]
        w = np.array([0.70, 0.15, 0.15])
        cov = p14[["H00300", "XNDX", "SPX"]].cov().values
        mrc = (cov @ w) * w / (w @ cov @ w)
        corr_300 = float(r_old.loc["2014-01-15":].corr(p14["H00300"]))
        corr_us = float(r_old.loc["2014-01-15":].corr(r_us_cny.loc["2014-01-15":]))
        print(f"  S_old vs S_us_cny disagree={dis_all}/153 ({dis_all/153:.1%}), 2021..2024={dis_21_24}/48 ({dis_21_24/48:.1%}), 250d={dis_lt}/153 ({dis_lt/153:.1%})")
        print(f"  FX-driven state diff={dis_fx}/153 ({dis_fx/153:.1%}), causal vs lookahead={dis_lok}/153 ({dis_lok/153:.1%})")
        print(f"  S_old variance share: H00300={mrc[0]:.1%}, XNDX={mrc[1]:.1%}, SPX={mrc[2]:.1%} | corr_H300={corr_300:.3f}, corr_US5050={corr_us:.3f}")
        print(f"  S_old counts: {sdf['S_old'].value_counts().reindex(['--','-+','+-','++']).to_dict()}")
        print(f"  S_us  counts: {sdf['S_us_cny'].value_counts().reindex(['--','-+','+-','++']).to_dict()}")

        print("\n================ DB 4. INDEPENDENT FROM-SCRATCH RECOMPUTATION OF RANK-IC.CSV (119 ROWS) ================")
        def close_15(code: str) -> pd.Series:
            df = pd.read_sql_query(
                "SELECT date, close FROM bars WHERE code=? AND adj='raw' AND date<='2015-12-31' ORDER BY date",
                con,
                params=(code,),
                parse_dates=["date"],
            )
            return df.set_index("date")["close"].astype(float)

        panel = {name: close_15(code) for code, name in CN_INDEX.items()}
        cal = panel["沪深300"].loc["2005-01-01":].index
        fx15, hk15 = close_15("USDCNY"), close_15("HKDCNY")
        foreign15 = {name: close_15(code) for code, name in OVERSEAS.items()}
        for name, s in foreign15.items():
            panel[name] = s.shift(1, freq="D").reindex(cal, method="ffill") * fx15.reindex(cal, method="ffill")
        prices = pd.DataFrame({k: v.reindex(cal, method="ffill") for k, v in panel.items()}).where(lambda x: x > 0).ffill()
        rets = prices.pct_change(fill_method=None)

        panel_hk = dict(panel)
        panel_hk["恒生指数"] = foreign15["恒生指数"].shift(1, freq="D").reindex(cal, method="ffill") * hk15.reindex(cal, method="ffill")
        prices_hk = pd.DataFrame({k: v.reindex(cal, method="ffill") for k, v in panel_hk.items()}).where(lambda x: x > 0).ffill()
        rets_hk = prices_hk.pct_change(fill_method=None)

        def spearman_scratch(a: pd.Series, b: pd.Series) -> float:
            ra = np.array(a.rank(method="average").values, dtype=float, copy=True)
            rb = np.array(b.rank(method="average").values, dtype=float, copy=True)
            ra -= ra.mean()
            rb -= rb.mean()
            denom = math.sqrt(float((ra * ra).sum() * (rb * rb).sum()))
            return float((ra * rb).sum() / denom) if denom > 0 else float("nan")

        with RIC_CSV.open() as f:
            ric_ref = list(csv.DictReader(f))
        check(len(ric_ref) == 119, "expected 119 rows in rank-ic.csv")

        max_diffs = {k: 0.0 for k in ("ic20", "ic60", "ic120", "ic250", "ic_blend")}
        hk_diffs = []
        for row in ric_ref:
            k = cal.get_loc(pd.Timestamp(row["asof"]))
            check(str(cal[k + 20].date()) == row["label_end"], f"label_end mismatch at {row['asof']}")
            fwd = (prices.iloc[k + 20] / prices.iloc[k] - 1.0).dropna()
            rfs = []
            for w in (20, 60, 120, 250):
                ret_w = prices.iloc[k] / prices.iloc[k - w] - 1.0
                vol_w = rets.iloc[k - w + 1 : k + 1].std(ddof=1) * math.sqrt(w)
                sig = (ret_w / vol_w).replace([np.inf, -np.inf], np.nan).dropna()
                common = sig.index.intersection(fwd.index)
                ic_w = spearman_scratch(sig.loc[common], fwd.loc[common])
                max_diffs[f"ic{w}"] = max(max_diffs[f"ic{w}"], abs(ic_w - float(row[f"ic{w}"])))
                rfs.append((ret_w / vol_w).rank())
            comb = pd.concat(rfs, axis=1).mean(axis=1).dropna()
            common_b = comb.index.intersection(fwd.index)
            ic_b = spearman_scratch(comb.loc[common_b], fwd.loc[common_b])
            max_diffs["ic_blend"] = max(max_diffs["ic_blend"], abs(ic_b - float(row["ic_blend"])))

            fwd_hk = (prices_hk.iloc[k + 20] / prices_hk.iloc[k] - 1.0).dropna()
            rfs_hk = [
                ((prices_hk.iloc[k] / prices_hk.iloc[k - w] - 1.0) / (rets_hk.iloc[k - w + 1 : k + 1].std(ddof=1) * math.sqrt(w))).rank()
                for w in (20, 60, 120, 250)
            ]
            comb_hk = pd.concat(rfs_hk, axis=1).mean(axis=1).dropna()
            ch = comb_hk.index.intersection(fwd_hk.index)
            hk_diffs.append(abs(spearman_scratch(comb_hk.loc[ch], fwd_hk.loc[ch]) - float(row["ic_blend"])))

        check(max(max_diffs.values()) < 1e-9, f"independent Rank IC diff too large: {max_diffs}")
        print("  Independent Rank IC max abs diff (119 rows):", {k: f"{v:.2e}" for k, v in max_diffs.items()})
        print(
            f"  HSI*HKDCNY vs HSI*USDCNY on ic_blend: mean|diff|={np.mean(hk_diffs):.5f}, "
            f"max|diff|={np.max(hk_diffs):.5f}, changed_months={(np.array(hk_diffs)>1e-9).sum()}/119"
        )
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Read-only audit against pinned market.sqlite")
    args = parser.parse_args()
    run_offline_scoring_and_power()
    if args.db:
        run_db_audit(args.db)
    print("\nALL GEMINI AUDIT CHECKS PASSED.")


if __name__ == "__main__":
    main()
