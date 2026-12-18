#!/usr/bin/env python3
"""Independent reproducible verification package for PR #414 (Gemini line).

Zero external dependencies (Python 3.11+ standard library only).

Strict research boundaries:
- Database queries are strictly capped at date <= '2026-09-30' and opened read-only
  (mode=ro&immutable=1 + PRAGMA query_only=ON).
- NEVER evaluates trading signals, 12-1 momentum, or real returns on 2014-01..2026-09.
- usability_2014_2026.csv intentionally excludes all return/spread columns.

Modes:
  python3 results/v7-factor-research/gemini/reproduce.py
      -> Offline verification: recomputes synthetic counterexamples & trade ledger,
         verifies analytical break-even bounds, checks sources.csv schema, verifies
         all 34-interval identities against pair.csv, and audits 2014-2026 usability.
  python3 results/v7-factor-research/gemini/reproduce.py --db /path/to/market.sqlite
      -> Runs offline checks PLUS verifies DB SHA-256 and recomputes every row of
         pair34_attribution.csv and usability_2014_2026.csv from raw SQLite tables.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import math
import sqlite3
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAIR_CSV = ROOT / "results" / "v7-signal-evaluation" / "pair.csv"

EXPECTED_DB_SHA256 = "0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8"
EXPECTED_BASE_SHA = "a9702a80e90fecc258f51021d86de95fd98c41f3"

INIT_CAPITAL = 100000.0
CUTOFF_DATE = "2026-09-30"
COMMON_START_DATE = "2014-01-15"

SYNTHETIC_PATHS: dict[str, dict[str, Any]] = {
    "P1_whipsaw": {
        "scenario": "short_whipsaw_and_recover",
        "rA": [0.030, 0.020, 0.015, 0.020],
        "rB": [0.010, 0.015, 0.010, 0.015],
        "winner": ["B", "A", "A", "A"],
        "score_margin": [0.005, 0.025, 0.030, 0.035],
    },
    "P2_trend": {
        "scenario": "sustained_trend_expansion",
        "rA": [0.010, 0.010, 0.005, 0.005],
        "rB": [0.040, 0.035, 0.030, 0.025],
        "winner": ["B", "B", "B", "B"],
        "score_margin": [0.005, 0.035, 0.060, 0.085],
    },
}


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def last_le(sorted_dates: list[str], target: str) -> str | None:
    lo, hi = 0, len(sorted_dates) - 1
    ans = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if sorted_dates[mid] <= target:
            ans = sorted_dates[mid]
            lo = mid + 1
        else:
            hi = mid - 1
    return ans


def last_lt(sorted_dates: list[str], target: str) -> str | None:
    lo, hi = 0, len(sorted_dates) - 1
    ans = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if sorted_dates[mid] < target:
            ans = sorted_dates[mid]
            lo = mid + 1
        else:
            hi = mid - 1
    return ans


def simulate_synthetic_strategy(
    path_id: str,
    strategy: str,
    targets_wA: list[float | None],
    init_wA: float,
    fee_bps_oneway: int,
) -> list[dict[str, Any]]:
    """Exact share-based self-financing trade ledger with drifted pre-trade weights.

    If targets_wA[t] is None, no rebalance is triggered on period t (positions drift).
    When rebalancing to wA_tgt != wA_drift:
      - Sell proceeds S net of fee S*(1 - c) exactly fund Buy notional B gross of fee B*(1 + c),
        so B = S * (1 - c) / (1 + c) and V_post = V_pre - (sell_fee + buy_fee).
    """
    pdata = SYNTHETIC_PATHS[path_id]
    c = fee_bps_oneway / 10000.0
    pA, pB = 1.0, 1.0
    qA = (INIT_CAPITAL * init_wA) / pA
    qB = (INIT_CAPITAL * (1.0 - init_wA)) / pB
    rows: list[dict[str, Any]] = []

    for t in range(len(pdata["rA"])):
        vA_pre = qA * pA
        vB_pre = qB * pB
        V_pre = vA_pre + vB_pre
        wA_drift = vA_pre / V_pre
        tgt = targets_wA[t]

        sell_asset = "NONE"
        buy_asset = "NONE"
        sell_notional = 0.0
        buy_notional = 0.0
        sell_fee = 0.0
        buy_fee = 0.0
        legs = 0

        if tgt is not None and abs(tgt - wA_drift) > 1e-12:
            k = (2.0 * c) / (1.0 + c)
            if tgt < wA_drift:
                sell_notional = (vA_pre - tgt * V_pre) / (1.0 - tgt * k)
                buy_notional = sell_notional * (1.0 - c) / (1.0 + c)
                sell_fee = c * sell_notional
                buy_fee = c * buy_notional
                sell_asset, buy_asset = "A(513100)", "B(513500)"
                qA -= sell_notional / pA
                qB += buy_notional / pB
            else:
                wB_tgt = 1.0 - tgt
                sell_notional = (vB_pre - wB_tgt * V_pre) / (1.0 - wB_tgt * k)
                buy_notional = sell_notional * (1.0 - c) / (1.0 + c)
                sell_fee = c * sell_notional
                buy_fee = c * buy_notional
                sell_asset, buy_asset = "B(513500)", "A(513100)"
                qB -= sell_notional / pB
                qA += buy_notional / pA
            legs = 2
            # Exact zero tolerance on share rounding because synthetic shares are continuous
            if abs(qA) < 1e-11:
                qA = 0.0
            if abs(qB) < 1e-11:
                qB = 0.0
            check(
                abs((sell_notional - sell_fee) - (buy_notional + buy_fee)) < 1e-9,
                f"Cash balance violated for {path_id} {strategy} t={t}",
            )

        tot_fee = sell_fee + buy_fee
        V_post = qA * pA + qB * pB
        check(
            abs(V_post - (V_pre - tot_fee)) < 1e-8,
            f"Wealth conservation violated for {path_id} {strategy} t={t}",
        )
        if tgt is not None:
            check(
                abs(qA * pA / V_post - tgt) < 1e-9,
                f"Target weight mismatch for {path_id} {strategy} t={t}",
            )

        wA_post = qA * pA / V_post
        rA = pdata["rA"][t]
        rB = pdata["rB"][t]
        pA_next = pA * (1.0 + rA)
        pB_next = pB * (1.0 + rB)
        V_end = qA * pA_next + qB * pB_next

        rows.append(
            {
                "path_id": path_id,
                "strategy": strategy,
                "fee_bps_oneway": fee_bps_oneway,
                "period_t": t,
                "holding_month": f"m{t + 1}",
                "signal_winner": pdata["winner"][t],
                "score_margin": round(pdata["score_margin"][t], 6),
                "pA_trade": round(pA, 8),
                "pB_trade": round(pB, 8),
                "V_pre": round(V_pre, 6),
                "wA_drifted": round(wA_drift, 8),
                "target_wA": "" if tgt is None else round(tgt, 6),
                "trade_legs": legs,
                "sell_asset": sell_asset,
                "sell_notional": round(sell_notional, 6),
                "sell_fee": round(sell_fee, 6),
                "buy_asset": buy_asset,
                "buy_notional": round(buy_notional, 6),
                "buy_fee": round(buy_fee, 6),
                "total_fee": round(tot_fee, 6),
                "V_post": round(V_post, 6),
                "wA_post": round(wA_post, 8),
                "rA_next": round(rA, 6),
                "rB_next": round(rB, 6),
                "V_end": round(V_end, 6),
                "qA_end": round(qA, 6),
                "qB_end": round(qB, 6),
            }
        )
        pA, pB = pA_next, pB_next

    return rows


def build_synthetic_tables() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    path_rows: list[dict[str, Any]] = []
    for path_id, pdata in SYNTHETIC_PATHS.items():
        pA, pB = 1.0, 1.0
        for t in range(len(pdata["rA"])):
            pA_next = pA * (1.0 + pdata["rA"][t])
            pB_next = pB * (1.0 + pdata["rB"][t])
            path_rows.append(
                {
                    "path_id": path_id,
                    "scenario": pdata["scenario"],
                    "period_t": t,
                    "holding_month": f"m{t + 1}",
                    "t0_incumbent": "A(513100)",
                    "signal_winner": pdata["winner"][t],
                    "score_margin": round(pdata["score_margin"][t], 6),
                    "pA_start": round(pA, 8),
                    "pB_start": round(pB, 8),
                    "rA_month": round(pdata["rA"][t], 6),
                    "rB_month": round(pdata["rB"][t], 6),
                    "pA_end": round(pA_next, 8),
                    "pB_end": round(pB_next, 8),
                }
            )
            pA, pB = pA_next, pB_next

    ledger_rows: list[dict[str, Any]] = []
    for path_id, pdata in SYNTHETIC_PATHS.items():
        imm_full = [0.0 if w == "B" else 1.0 for w in pdata["winner"]]
        hyst_full: list[float] = []
        curr = 1.0
        for w, m in zip(pdata["winner"], pdata["score_margin"]):
            tgt = 0.0 if w == "B" else 1.0
            if abs(tgt - curr) > 1e-12 and m >= 0.020:
                curr = tgt
            hyst_full.append(curr)
        lock_full = [1.0, 1.0, 1.0, 1.0]

        # Half-position: trade ONLY when recommended side changes; hold drifted weights otherwise
        imm_half: list[float | None] = []
        hyst_half: list[float | None] = []
        prev_side_i = "A"
        prev_side_h = "A"
        for w, hw in zip(pdata["winner"], hyst_full):
            if w != prev_side_i:
                imm_half.append(0.25 if w == "B" else 0.75)
                prev_side_i = w
            else:
                imm_half.append(None)

            h_side = "B" if hw == 0.0 else "A"
            if h_side != prev_side_h:
                hyst_half.append(0.25 if h_side == "B" else 0.75)
                prev_side_h = h_side
            else:
                hyst_half.append(None)

        bm50 = [0.5, 0.5, 0.5, 0.5]

        specs = [
            ("Full_Immediate", imm_full, 1.0),
            ("Full_Hysteresis_2pct", hyst_full, 1.0),
            ("Full_Lock_100pctA", lock_full, 1.0),
            ("Half_Immediate_TradeOnFlip", imm_half, 0.75),
            ("Half_Hysteresis_TradeOnFlip", hyst_half, 0.75),
            ("BM_50_50_Monthly", bm50, 0.50),
        ]
        for bps in (0, 5, 20):
            for sname, tgts, init_w in specs:
                ledger_rows.extend(simulate_synthetic_strategy(path_id, sname, tgts, init_w, bps))

    return path_rows, ledger_rows


def build_attribution_and_usability_from_db(
    db_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    check(sha256_file(db_path) == EXPECTED_DB_SHA256, "market.sqlite SHA-256 mismatch")
    con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    con.execute("PRAGMA query_only=ON")

    try:
        def load_bars(code: str, adj: str, d0: str, d1: str) -> dict[str, dict[str, float | None]]:
            check(d1 <= CUTOFF_DATE, f"Forbidden date beyond cutoff: {d1}")
            return {
                r[0]: {
                    "open": r[1],
                    "high": r[2],
                    "low": r[3],
                    "close": r[4],
                    "volume": r[5],
                    "amount": r[6],
                }
                for r in con.execute(
                    "SELECT date, open, high, low, close, volume, amount FROM bars "
                    "WHERE code=? AND adj=? AND date BETWEEN ? AND ? ORDER BY date",
                    (code, adj, d0, d1),
                ).fetchall()
            }

        def load_nav(code: str, d0: str, d1: str) -> dict[str, dict[str, Any]]:
            check(d1 <= CUTOFF_DATE, f"Forbidden date beyond cutoff: {d1}")
            return {
                r[0]: {
                    "unit_nav": r[1],
                    "accum_nav": r[2],
                    "sub": r[3],
                    "red": r[4],
                }
                for r in con.execute(
                    "SELECT date, unit_nav, accum_nav, subscribe_status, redeem_status FROM fund_nav "
                    "WHERE code=? AND date BETWEEN ? AND ? ORDER BY date",
                    (code, d0, d1),
                ).fetchall()
            }

        # --- Part A: 34-interval attribution from pair.csv ---
        with PAIR_CSV.open() as f:
            pair_rows = list(csv.DictReader(f))
        check(len(pair_rows) == 34, f"Expected 34 rows in pair.csv, got {len(pair_rows)}")

        cal_23_26 = [
            r[0]
            for r in con.execute(
                "SELECT date FROM calendar WHERE date BETWEEN '2023-11-01' AND ? ORDER BY date",
                (CUTOFF_DATE,),
            ).fetchall()
        ]
        cal_23_idx = {d: i for i, d in enumerate(cal_23_26)}

        b100 = load_bars("513100", "raw", "2023-11-01", CUTOFF_DATE)
        b500 = load_bars("513500", "raw", "2023-11-01", CUTOFF_DATE)
        b100_h = load_bars("513100", "hfq", "2023-11-01", CUTOFF_DATE)
        b500_h = load_bars("513500", "hfq", "2023-11-01", CUTOFF_DATE)
        n100 = load_nav("513100", "2023-11-01", CUTOFF_DATE)
        n500 = load_nav("513500", "2023-11-01", CUTOFF_DATE)
        xndx = load_bars("XNDX", "raw", "2023-11-01", CUTOFF_DATE)
        spx = load_bars("^SP500TR", "raw", "2023-11-01", CUTOFF_DATE)
        fx = load_bars("USDCNY", "raw", "2023-11-01", CUTOFF_DATE)

        xndx_d = sorted(xndx.keys())
        spx_d = sorted(spx.keys())
        fx_d = sorted(fx.keys())
        n100_d = sorted(n100.keys())
        n500_d = sorted(n500.keys())

        def idx_cny(us_dict: dict[str, Any], us_dates: list[str], cn_d: str, causal: bool) -> tuple[float, str, str]:
            ud = last_lt(us_dates, cn_d) if causal else last_le(us_dates, cn_d)
            fd = last_le(fx_d, cn_d)
            check(ud is not None and fd is not None, f"Missing index/FX on {cn_d}")
            return float(us_dict[ud]["close"]) * float(fx[fd]["close"]), ud, fd  # type: ignore[index]

        attr_rows: list[dict[str, Any]] = []
        for idx_i, pr in enumerate(pair_rows, 1):
            a, b = pr["start"], pr["end"]
            check(b <= CUTOFF_DATE, f"Cutoff breached: {b}")
            t_dec = cal_23_26[cal_23_idx[a] - 1]
            b_prev = cal_23_26[cal_23_idx[b] - 1]

            rc500_csv = float(pr["return_513500"])
            rc100_csv = float(pr["return_513100"])
            rc100 = float(b100_h[b]["close"]) / float(b100_h[a]["close"]) - 1.0  # type: ignore[arg-type]
            rc500 = float(b500_h[b]["close"]) / float(b500_h[a]["close"]) - 1.0  # type: ignore[arg-type]
            check(abs(rc100 - rc100_csv) < 1e-9 and abs(rc500 - rc500_csv) < 1e-9, f"pair.csv mismatch at row {idx_i}")

            ro100 = float(b100_h[b]["open"]) / float(b100_h[a]["open"]) - 1.0  # type: ignore[arg-type]
            ro500 = float(b500_h[b]["open"]) / float(b500_h[a]["open"]) - 1.0  # type: ignore[arg-type]

            rn100 = float(n100[b]["unit_nav"]) / float(n100[a]["unit_nav"]) - 1.0
            rn500 = float(n500[b]["unit_nav"]) / float(n500[a]["unit_nav"]) - 1.0

            na_p100 = last_le(n100_d, t_dec)
            nb_p100 = last_le(n100_d, b_prev)
            na_p500 = last_le(n500_d, t_dec)
            nb_p500 = last_le(n500_d, b_prev)
            check(all(x is not None for x in (na_p100, nb_p100, na_p500, nb_p500)), "Missing prior NAV")
            rnp100 = float(n100[nb_p100]["unit_nav"]) / float(n100[na_p100]["unit_nav"]) - 1.0  # type: ignore[index]
            rnp500 = float(n500[nb_p500]["unit_nav"]) / float(n500[na_p500]["unit_nav"]) - 1.0  # type: ignore[index]

            ix100_a, ux_ca, fx_a = idx_cny(xndx, xndx_d, a, causal=True)
            ix100_b, ux_cb, fx_b = idx_cny(xndx, xndx_d, b, causal=True)
            ix500_a, us_ca, _ = idx_cny(spx, spx_d, a, causal=True)
            ix500_b, us_cb, _ = idx_cny(spx, spx_d, b, causal=True)
            ri100 = ix100_b / ix100_a - 1.0
            ri500 = ix500_b / ix500_a - 1.0

            sx100_a, ux_sa, _ = idx_cny(xndx, xndx_d, a, causal=False)
            sx100_b, ux_sb, _ = idx_cny(xndx, xndx_d, b, causal=False)
            sx500_a, us_sa, _ = idx_cny(spx, spx_d, a, causal=False)
            sx500_b, us_sb, _ = idx_cny(spx, spx_d, b, causal=False)
            rsi100 = sx100_b / sx100_a - 1.0
            rsi500 = sx500_b / sx500_a - 1.0

            # Causal IOPV proxy at CN 15:00 close: nav(d_prev) * (causal_idx(d) / same_idx(d_prev))
            sx100_ap, _, _ = idx_cny(xndx, xndx_d, na_p100, causal=False)  # type: ignore[arg-type]
            sx100_bp, _, _ = idx_cny(xndx, xndx_d, nb_p100, causal=False)  # type: ignore[arg-type]
            sx500_ap, _, _ = idx_cny(spx, spx_d, na_p500, causal=False)    # type: ignore[arg-type]
            sx500_bp, _, _ = idx_cny(spx, spx_d, nb_p500, causal=False)    # type: ignore[arg-type]

            iopv100_a = float(n100[na_p100]["unit_nav"]) * (ix100_a / sx100_ap)  # type: ignore[index]
            iopv100_b = float(n100[nb_p100]["unit_nav"]) * (ix100_b / sx100_bp)  # type: ignore[index]
            iopv500_a = float(n500[na_p500]["unit_nav"]) * (ix500_a / sx500_ap)  # type: ignore[index]
            iopv500_b = float(n500[nb_p500]["unit_nav"]) * (ix500_b / sx500_bp)  # type: ignore[index]

            riopv100 = iopv100_b / iopv100_a - 1.0
            riopv500 = iopv500_b / iopv500_a - 1.0

            p100_a = float(b100[a]["close"]) / iopv100_a - 1.0  # type: ignore[arg-type]
            p100_b = float(b100[b]["close"]) / iopv100_b - 1.0  # type: ignore[arg-type]
            p500_a = float(b500[a]["close"]) / iopv500_a - 1.0  # type: ignore[arg-type]
            p500_b = float(b500[b]["close"]) / iopv500_b - 1.0  # type: ignore[arg-type]

            psame100_a = float(b100[a]["close"]) / float(n100[a]["unit_nav"]) - 1.0  # type: ignore[arg-type]
            psame100_b = float(b100[b]["close"]) / float(n100[b]["unit_nav"]) - 1.0  # type: ignore[arg-type]
            psame500_a = float(b500[a]["close"]) / float(n500[a]["unit_nav"]) - 1.0  # type: ignore[arg-type]
            psame500_b = float(b500[b]["close"]) / float(n500[b]["unit_nav"]) - 1.0  # type: ignore[arg-type]

            prem_f100 = (1.0 + p100_b) / (1.0 + p100_a)
            prem_f500 = (1.0 + p500_b) / (1.0 + p500_a)
            offset_f100 = (1.0 + riopv100) / (1.0 + rn100)
            offset_f500 = (1.0 + riopv500) / (1.0 + rn500)
            track_f100 = (1.0 + riopv100) / (1.0 + ri100)
            track_f500 = (1.0 + riopv500) / (1.0 + ri500)

            y_cls = rc100 - rc500
            y_opn = ro100 - ro500
            y_nav = rn100 - rn500
            y_nav_p = rnp100 - rnp500
            y_iopv = riopv100 - riopv500
            y_idx = ri100 - ri500
            y_idx_s = rsi100 - rsi500

            us_gap_start = sum(1 for u in spx_d if t_dec <= u < a)
            attr_rows.append(
                {
                    "interval_idx": idx_i,
                    "interval_type": "complete_month" if idx_i <= 33 else "partial_tail_20d",
                    "decision_T_1500BJT": t_dec,
                    "start_T1_1500BJT": a,
                    "end_1500BJT": b,
                    "end_prev_T_1500BJT": b_prev,
                    "us_sessions_T_to_T1": us_gap_start,
                    "causal_us_start_prev_night": ux_ca,
                    "causal_us_end_prev_night": ux_cb,
                    "sameday_us_start_expost": ux_sa,
                    "sameday_us_end_expost": ux_sb,
                    "fx_start_0915BJT": fx_a,
                    "fx_end_0915BJT": fx_b,
                    "nav_visibility_note": "fund_nav_no_pub_ts_in_db;published_T+1_night_or_T+2_expost_only",
                    "sub100_start": n100[a]["sub"],
                    "sub500_start": n500[a]["sub"],
                    "ret_513100_close": round(rc100, 10),
                    "ret_513500_close": round(rc500, 10),
                    "ret_513100_open": round(ro100, 10),
                    "ret_513500_open": round(ro500, 10),
                    "ret_513100_nav_same": round(rn100, 10),
                    "ret_513500_nav_same": round(rn500, 10),
                    "ret_513100_nav_prev": round(rnp100, 10),
                    "ret_513500_nav_prev": round(rnp500, 10),
                    "ret_513100_iopv_causal": round(riopv100, 10),
                    "ret_513500_iopv_causal": round(riopv500, 10),
                    "ret_XNDX_cny_causal": round(ri100, 10),
                    "ret_SP500TR_cny_causal": round(ri500, 10),
                    "ret_XNDX_cny_same": round(rsi100, 10),
                    "ret_SP500TR_cny_same": round(rsi500, 10),
                    "y_etf_close": round(y_cls, 10),
                    "y_etf_open": round(y_opn, 10),
                    "y_nav_same": round(y_nav, 10),
                    "y_nav_prev": round(y_nav_p, 10),
                    "y_iopv_causal": round(y_iopv, 10),
                    "y_idx_causal": round(y_idx, 10),
                    "y_idx_same": round(y_idx_s, 10),
                    "p100_causal_start": round(p100_a, 8),
                    "p100_causal_end": round(p100_b, 8),
                    "p500_causal_start": round(p500_a, 8),
                    "p500_causal_end": round(p500_b, 8),
                    "p100_sameday_nav_start": round(psame100_a, 8),
                    "p100_sameday_nav_end": round(psame100_b, 8),
                    "p500_sameday_nav_start": round(psame500_a, 8),
                    "p500_sameday_nav_end": round(psame500_b, 8),
                    "d_rel_prem_causal": round((p100_b - p500_b) - (p100_a - p500_a), 10),
                    "prem_factor_513100": round(prem_f100, 10),
                    "prem_factor_513500": round(prem_f500, 10),
                    "offset_factor_513100": round(offset_f100, 10),
                    "offset_factor_513500": round(offset_f500, 10),
                    "track_factor_513100": round(track_f100, 10),
                    "track_factor_513500": round(track_f500, 10),
                    "flip_vs_open": int((y_cls > 0) != (y_opn > 0)),
                    "flip_vs_nav_same": int((y_cls > 0) != (y_nav > 0)),
                    "flip_vs_iopv_causal": int((y_cls > 0) != (y_iopv > 0)),
                    "flip_vs_idx_causal": int((y_cls > 0) != (y_idx > 0)),
                }
            )

        # --- Part B: 2014-01..2026-09 USABILITY ONLY (ZERO returns) ---
        cal_full = [
            r[0]
            for r in con.execute(
                "SELECT date FROM calendar WHERE date BETWEEN '2014-01-01' AND ? ORDER BY date",
                (CUTOFF_DATE,),
            ).fetchall()
        ]
        cal_common = [d for d in cal_full if d >= COMMON_START_DATE]
        cal_full_idx = {d: i for i, d in enumerate(cal_full)}
        us_spx_full = [
            r[0]
            for r in con.execute(
                "SELECT date FROM bars WHERE code='^SP500TR' AND adj='raw' AND date BETWEEN '2014-01-01' AND ? ORDER BY date",
                (CUTOFF_DATE,),
            ).fetchall()
        ]
        raw_100 = load_bars("513100", "raw", COMMON_START_DATE, CUTOFF_DATE)
        raw_500 = load_bars("513500", "raw", COMMON_START_DATE, CUTOFF_DATE)
        hfq_100 = load_bars("513100", "hfq", COMMON_START_DATE, CUTOFF_DATE)
        hfq_500 = load_bars("513500", "hfq", COMMON_START_DATE, CUTOFF_DATE)
        nav_100 = load_nav("513100", COMMON_START_DATE, CUTOFF_DATE)
        nav_500 = load_nav("513500", COMMON_START_DATE, CUTOFF_DATE)
        fx_full = load_bars("USDCNY", "raw", "2014-01-01", CUTOFF_DATE)

        ym_last: dict[str, str] = {}
        for d in cal_full:
            ym_last[d[:7]] = d
        yms = sorted(ym_last.keys())
        check(len(yms) == 153, f"Expected 153 months in 2014-01..2026-09, got {len(yms)}")

        # Precompute close/intraday limit flags (strictly boolean event markers, NO returns exported!)
        def compute_limit_sets(hfq_map: dict[str, dict[str, float | None]]) -> tuple[set[str], set[str]]:
            ds = sorted(hfq_map.keys())
            close_lim: set[str] = set()
            intraday_lim: set[str] = set()
            for i in range(1, len(ds)):
                d, dp = ds[i], ds[i - 1]
                pc = float(hfq_map[dp]["close"])     # type: ignore[arg-type]
                hi = float(hfq_map[d]["high"])       # type: ignore[arg-type]
                lo = float(hfq_map[d]["low"])        # type: ignore[arg-type]
                cl = float(hfq_map[d]["close"])      # type: ignore[arg-type]
                if abs(cl / pc - 1.0) >= 0.095:
                    close_lim.add(d)
                if (hi / pc - 1.0) >= 0.095 or (lo / pc - 1.0) <= -0.095:
                    intraday_lim.add(d)
            return close_lim, intraday_lim

        lim_c100, lim_i100 = compute_limit_sets(hfq_100)
        lim_c500, lim_i500 = compute_limit_sets(hfq_500)

        # Precompute long holiday transitions (>=4 US sessions) across all consecutive CN days
        long_hol_transitions: list[tuple[str, str, int, int]] = []
        for i in range(1, len(cal_common)):
            dp, dc = cal_common[i - 1], cal_common[i]
            n_us = sum(1 for u in us_spx_full if dp <= u < dc)
            if n_us >= 4:
                cgap = (datetime.date.fromisoformat(dc) - datetime.date.fromisoformat(dp)).days
                long_hol_transitions.append((dp, dc, cgap, n_us))

        usability_rows: list[dict[str, Any]] = []
        for m_idx, ym in enumerate(yms, 1):
            t_dec = ym_last[ym]
            t_pos = cal_full_idx[t_dec]
            has_t1 = (t_pos + 1) < len(cal_full)
            t1_date = cal_full[t_pos + 1] if has_t1 else ""

            has_complete_hold = False
            hold_end_date = ""
            if has_t1 and m_idx + 1 <= len(yms):
                next_t = ym_last[yms[m_idx]]
                nt_pos = cal_full_idx[next_t]
                if nt_pos + 1 < len(cal_full):
                    has_complete_hold = True
                    hold_end_date = cal_full[nt_pos + 1]
                elif t1_date < CUTOFF_DATE:
                    hold_end_date = CUTOFF_DATE  # partial trailing stub

            us_t_to_t1 = sum(1 for u in us_spx_full if t_dec <= u < t1_date) if has_t1 else 0
            cal_t_to_t1 = (
                (datetime.date.fromisoformat(t1_date) - datetime.date.fromisoformat(t_dec)).days if has_t1 else 0
            )

            # Collect events strictly inside holding interval (t1_date < d < hold_end_date)
            if has_t1 and hold_end_date:
                inner_days = [d for d in cal_common if t1_date < d < hold_end_date]
            else:
                inner_days = []

            halt_in_hold_100 = [d for d in inner_days if d not in raw_100]
            halt_in_hold_500 = [d for d in inner_days if d not in raw_500]
            lim_c_in_hold_100 = [d for d in inner_days if d in lim_c100]
            lim_c_in_hold_500 = [d for d in inner_days if d in lim_c500]
            lim_i_in_hold_100 = [d for d in inner_days if d in lim_i100]
            lim_i_in_hold_500 = [d for d in inner_days if d in lim_i500]
            hol_in_hold = [
                f"{dp}->{dc}({nus}US)"
                for dp, dc, _, nus in long_hol_transitions
                if t1_date and dp > t1_date and (not hold_end_date or dc < hold_end_date)
            ]

            def zero_amt(bmap: dict[str, Any], d: str) -> int:
                if not d or d not in bmap:
                    return 0
                a = bmap[d]["amount"]
                return 1 if (a is None or float(a) <= 0.0) else 0

            usability_rows.append(
                {
                    "month_idx": m_idx,
                    "ym": ym,
                    "decision_date_T": t_dec,
                    "in_denom_T": 1,
                    "ref_date_T1": t1_date if has_t1 else "EXCLUDED_POST_2026_09",
                    "in_denom_T1": int(has_t1),
                    "hold_interval_end": hold_end_date if hold_end_date else "NONE",
                    "in_denom_complete_hold": int(has_complete_hold),
                    "hold_segment_type": (
                        "complete_hold"
                        if has_complete_hold
                        else ("trailing_partial_20d" if has_t1 else "cutoff_no_T1")
                    ),
                    "T1_cal_gap_days": cal_t_to_t1,
                    "T1_us_sessions_skipped": us_t_to_t1,
                    "T1_holiday_ge2_us": int(has_t1 and us_t_to_t1 >= 2),
                    "T1_holiday_ge4_us": int(has_t1 and us_t_to_t1 >= 4),
                    "bar_ok_T_513100": int(t_dec in raw_100),
                    "bar_ok_T_513500": int(t_dec in raw_500),
                    "bar_ok_T1_513100": int(has_t1 and t1_date in raw_100),
                    "bar_ok_T1_513500": int(has_t1 and t1_date in raw_500),
                    "fx_ok_T": int(t_dec in fx_full),
                    "fx_ok_T1": int(has_t1 and t1_date in fx_full),
                    "nav_ok_T_513100": int(t_dec in nav_100),
                    "nav_ok_T_513500": int(t_dec in nav_500),
                    "nav_ok_T1_513100": int(has_t1 and t1_date in nav_100),
                    "nav_ok_T1_513500": int(has_t1 and t1_date in nav_500),
                    "zero_amt_T_513100": zero_amt(raw_100, t_dec),
                    "zero_amt_T_513500": zero_amt(raw_500, t_dec),
                    "zero_amt_T1_513100": zero_amt(raw_100, t1_date) if has_t1 else 0,
                    "zero_amt_T1_513500": zero_amt(raw_500, t1_date) if has_t1 else 0,
                    "limit_close_T1_513100": int(has_t1 and t1_date in lim_c100),
                    "limit_close_T1_513500": int(has_t1 and t1_date in lim_c500),
                    "limit_intraday_T1_513100": int(has_t1 and t1_date in lim_i100),
                    "limit_intraday_T1_513500": int(has_t1 and t1_date in lim_i500),
                    "split_halt_inside_hold_513100": ";".join(halt_in_hold_100) if halt_in_hold_100 else "NONE",
                    "split_halt_inside_hold_513500": ";".join(halt_in_hold_500) if halt_in_hold_500 else "NONE",
                    "limit_close_inside_hold_days": ";".join(sorted(set(lim_c_in_hold_100 + lim_c_in_hold_500))) or "NONE",
                    "limit_intraday_inside_hold_days": ";".join(sorted(set(lim_i_in_hold_100 + lim_i_in_hold_500))) or "NONE",
                    "long_holiday_inside_hold_ge4us": ";".join(hol_in_hold) if hol_in_hold else "NONE",
                    "daily_ohlc_fill_note": "daily_ohlc_cannot_prove_both_legs_filled_or_failed",
                }
            )

        return attr_rows, usability_rows
    finally:
        con.close()


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    check(len(rows) > 0, f"Refusing to write empty CSV: {path}")
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def compare_tables(expected: list[dict[str, Any]], actual: list[dict[str, str]], label: str, tol: float = 1e-8) -> None:
    check(len(expected) == len(actual), f"{label} row count mismatch: {len(expected)} != {len(actual)}")
    exp_keys = list(expected[0].keys())
    act_keys = list(actual[0].keys())
    check(exp_keys == act_keys, f"{label} columns mismatch: {exp_keys} != {act_keys}")
    for i, (er, ar) in enumerate(zip(expected, actual)):
        for k in exp_keys:
            ev = er[k]
            av = ar[k]
            if isinstance(ev, (int, float)) and not isinstance(ev, bool):
                check(av != "" and abs(float(ev) - float(av)) <= tol, f"{label} row {i} col {k}: {ev} != {av}")
            else:
                check(str(ev) == str(av), f"{label} row {i} col {k}: {ev!r} != {av!r}")


def verify_synthetic_assertions(ledger: list[dict[str, Any]]) -> None:
    def summarize(path_id: str, strategy: str, bps: int) -> dict[str, Any]:
        sub = [r for r in ledger if r["path_id"] == path_id and r["strategy"] == strategy and int(r["fee_bps_oneway"]) == bps]
        check(len(sub) == 4, f"Missing rows for {path_id} {strategy} {bps}bps")
        return {
            "end_v": float(sub[-1]["V_end"]),
            "ret": float(sub[-1]["V_end"]) / INIT_CAPITAL - 1.0,
            "tot_fee": sum(float(r["total_fee"]) for r in sub),
            "tot_legs": sum(int(r["trade_legs"]) for r in sub),
            "qA": float(sub[-1]["qA_end"]),
            "qB": float(sub[-1]["qB_end"]),
        }

    # Verify exact analytical break-even boundaries (labeled arithmetic boundaries)
    for bps in (5, 20):
        c = bps / 10000.0
        dr_star = (1.0 + c) / (1.0 - c) - 1.0
        p_sym = 0.02 / (0.02 + 0.02 + 4.0 * c)
        p_case = 0.03 / (0.03 + 0.02 + 4.0 * c)
        if bps == 5:
            check(abs(dr_star - 0.0010005003) < 1e-9, "5bps breakeven mismatch")
            check(abs(p_sym - 0.02 / 0.042) < 1e-9, "5bps p_sym mismatch")
            check(abs(p_case - 0.03 / 0.052) < 1e-9, "5bps p_case mismatch")
        else:
            check(abs(dr_star - 0.004008016) < 1e-9, "20bps breakeven mismatch")
            check(abs(p_sym - 0.02 / 0.048) < 1e-9, "20bps p_sym mismatch")
            check(abs(p_case - 0.03 / 0.058) < 1e-9, "20bps p_case mismatch")

    p1_fi_5 = summarize("P1_whipsaw", "Full_Immediate", 5)
    p1_fh_5 = summarize("P1_whipsaw", "Full_Hysteresis_2pct", 5)
    p1_fi_20 = summarize("P1_whipsaw", "Full_Immediate", 20)
    p1_fh_20 = summarize("P1_whipsaw", "Full_Hysteresis_2pct", 20)
    p1_hi_5 = summarize("P1_whipsaw", "Half_Immediate_TradeOnFlip", 5)
    p1_hi_20 = summarize("P1_whipsaw", "Half_Immediate_TradeOnFlip", 20)

    check(p1_fi_5["tot_legs"] == 4 and abs(p1_fi_5["tot_fee"] - 200.80) < 0.02, "P1 Full_Immediate 5bps fee mismatch")
    check(p1_fi_20["tot_legs"] == 4 and abs(p1_fi_20["tot_fee"] - 800.79) < 0.02, "P1 Full_Immediate 20bps fee mismatch")
    check(p1_hi_5["tot_legs"] == 4 and 98.0 < p1_hi_5["tot_fee"] < 103.0, "P1 Half_Immediate 5bps fee mismatch")
    check(p1_hi_20["tot_legs"] == 4 and 395.0 < p1_hi_20["tot_fee"] < 405.0, "P1 Half_Immediate 20bps fee mismatch")
    check(p1_fh_5["end_v"] - p1_fi_5["end_v"] > 2300.0, "P1 Hysteresis should beat Immediate at 5bps")
    check(p1_fh_20["end_v"] - p1_fi_20["end_v"] > 2900.0, "P1 Hysteresis should beat Immediate at 20bps")

    p2_fi_5 = summarize("P2_trend", "Full_Immediate", 5)
    p2_fh_5 = summarize("P2_trend", "Full_Hysteresis_2pct", 5)
    p2_fl_5 = summarize("P2_trend", "Full_Lock_100pctA", 5)
    p2_fi_20 = summarize("P2_trend", "Full_Immediate", 20)
    p2_fh_20 = summarize("P2_trend", "Full_Hysteresis_2pct", 20)
    p2_fl_20 = summarize("P2_trend", "Full_Lock_100pctA", 20)

    check(abs((p2_fh_5["ret"] - p2_fi_5["ret"]) - (-0.0327483)) < 1e-4, "P2 Hysteresis loss at 5bps mismatch")
    check(abs((p2_fh_20["ret"] - p2_fi_20["ret"]) - (-0.0326502)) < 1e-4, "P2 Hysteresis loss at 20bps mismatch")
    check(abs((p2_fl_5["ret"] - p2_fi_5["ret"]) - (-0.1049470)) < 1e-4, "P2 Lock loss at 5bps mismatch")
    check(abs((p2_fl_20["ret"] - p2_fi_20["ret"]) - (-0.1015462)) < 1e-4, "P2 Lock loss at 20bps mismatch")

    print("[PASS] Synthetic paths & double-leg trade ledger verified (all 0/5/20 bps checks & break-even bounds).")


def verify_attribution_assertions(attr_rows: list[dict[str, str]]) -> None:
    check(len(attr_rows) == 34, f"Expected 34 attribution rows, got {len(attr_rows)}")
    with PAIR_CSV.open() as f:
        pair_rows = list(csv.DictReader(f))
    check(len(pair_rows) == 34, "Expected 34 rows in results/v7-signal-evaluation/pair.csv")

    for i, (ar, pr) in enumerate(zip(attr_rows, pair_rows), 1):
        check(ar["start_T1_1500BJT"] == pr["start"] and ar["end_1500BJT"] == pr["end"], f"Date mismatch row {i}")
        check(ar["end_1500BJT"] <= CUTOFF_DATE, f"Cutoff breached row {i}")
        rc100 = float(ar["ret_513100_close"])
        rc500 = float(ar["ret_513500_close"])
        check(abs(rc100 - float(pr["return_513100"])) < 1e-9, f"513100 close return mismatch row {i}")
        check(abs(rc500 - float(pr["return_513500"])) < 1e-9, f"513500 close return mismatch row {i}")
        check(abs(float(ar["y_etf_close"]) - (rc100 - rc500)) < 1e-9, f"y_etf_close identity mismatch row {i}")

        # Exact multiplicative identities
        id_100 = (
            (1.0 + float(ar["ret_XNDX_cny_causal"]))
            * float(ar["track_factor_513100"])
            * float(ar["prem_factor_513100"])
            - (1.0 + rc100)
        )
        id_500 = (
            (1.0 + float(ar["ret_SP500TR_cny_causal"]))
            * float(ar["track_factor_513500"])
            * float(ar["prem_factor_513500"])
            - (1.0 + rc500)
        )
        id_nav100 = (
            (1.0 + float(ar["ret_513100_nav_same"]))
            * float(ar["offset_factor_513100"])
            * float(ar["prem_factor_513100"])
            - (1.0 + rc100)
        )
        id_nav500 = (
            (1.0 + float(ar["ret_513500_nav_same"]))
            * float(ar["offset_factor_513500"])
            * float(ar["prem_factor_513500"])
            - (1.0 + rc500)
        )
        check(max(abs(id_100), abs(id_500), abs(id_nav100), abs(id_nav500)) < 1e-7, f"Factor identity mismatch row {i}")

    def prod(sub: list[dict[str, str]], col: str) -> float:
        v = 1.0
        for r in sub:
            v *= 1.0 + float(r[col])
        return v - 1.0

    for label, n, exp_pp, exp_flips_idx in (
        ("33_complete", 33, 5.9492, 9),
        ("34_all_with_partial", 34, 11.0067, 9),
    ):
        sub = attr_rows[:n]
        d_etf = prod(sub, "ret_513100_close") - prod(sub, "ret_513500_close")
        d_nav = prod(sub, "ret_513100_nav_same") - prod(sub, "ret_513500_nav_same")
        d_iopv = prod(sub, "ret_513100_iopv_causal") - prod(sub, "ret_513500_iopv_causal")
        d_idx = prod(sub, "ret_XNDX_cny_causal") - prod(sub, "ret_SP500TR_cny_causal")
        gap_pp = (d_etf - d_nav) * 100.0
        flips_idx = sum(int(r["flip_vs_idx_causal"]) for r in sub)
        flips_iopv = sum(int(r["flip_vs_iopv_causal"]) for r in sub)
        flips_nav = sum(int(r["flip_vs_nav_same"]) for r in sub)
        check(abs(gap_pp - exp_pp) < 0.002, f"{label} etf-nav gap mismatch: {gap_pp:.4f} != {exp_pp}")
        check(flips_idx == exp_flips_idx, f"{label} causal_idx flips mismatch: {flips_idx} != {exp_flips_idx}")
        check(flips_iopv == exp_flips_idx, f"{label} causal_iopv flips mismatch: {flips_iopv} != {exp_flips_idx}")
        print(
            f"[PASS] Attribution {label:20s}: (ETF-NAV)={gap_pp:+.4f} pp | "
            f"PurePrem={(d_etf-d_iopv)*100:+.4f} pp | Offset={(d_iopv-d_nav)*100:+.4f} pp | "
            f"Track={(d_iopv-d_idx)*100:+.4f} pp | flips(idx/iopv/nav)={flips_idx}/{flips_iopv}/{flips_nav}"
        )


def verify_usability_assertions(urows: list[dict[str, str]]) -> None:
    check(len(urows) == 153, f"Expected 153 months, got {len(urows)}")
    forbidden = ("return", "ret_", "spread", "pnl", "cum_", "alpha", "excess")
    for col in urows[0].keys():
        low = col.lower()
        check(not any(tok in low for tok in forbidden), f"Forbidden return-like column in usability table: {col}")
    for r in urows:
        check(r["decision_date_T"] <= CUTOFF_DATE, f"Decision date beyond cutoff: {r['decision_date_T']}")
        if int(r["in_denom_T1"]) == 1:
            check(r["ref_date_T1"] <= CUTOFF_DATE, f"T+1 date beyond cutoff: {r['ref_date_T1']}")

    denom_t = sum(int(r["in_denom_T"]) for r in urows)
    denom_t1 = sum(int(r["in_denom_T1"]) for r in urows)
    denom_hold = sum(int(r["in_denom_complete_hold"]) for r in urows)
    hol_ge2 = sum(int(r["T1_holiday_ge2_us"]) for r in urows)
    hol_ge4 = sum(int(r["T1_holiday_ge4_us"]) for r in urows)
    split_t1 = sum(1 for r in urows if int(r["in_denom_T1"]) == 1 and (int(r["bar_ok_T1_513100"]) == 0 or int(r["bar_ok_T1_513500"]) == 0))
    split_hold = sum(1 for r in urows if r["split_halt_inside_hold_513100"] != "NONE" or r["split_halt_inside_hold_513500"] != "NONE")
    lim_c_t1 = sum(int(r["limit_close_T1_513100"]) + int(r["limit_close_T1_513500"]) for r in urows)
    lim_i_t1 = sum(int(r["limit_intraday_T1_513100"]) + int(r["limit_intraday_T1_513500"]) for r in urows)

    check(denom_t == 153 and denom_t1 == 152 and denom_hold == 151, f"Denom mismatch: {denom_t}/{denom_t1}/{denom_hold}")
    check(hol_ge2 == 37 and hol_ge4 == 25, f"Holiday gap mismatch: ge2={hol_ge2}, ge4={hol_ge4}")
    check(split_t1 == 0 and split_hold == 2, f"Split landing mismatch: t1={split_t1}, hold={split_hold}")
    check(lim_c_t1 == 0 and lim_i_t1 == 1, f"T+1 limit landing mismatch: close={lim_c_t1}, intraday={lim_i_t1}")
    print(
        f"[PASS] Usability 2014-01..2026-09 (ZERO returns): "
        f"Denoms(T/T+1/CompleteHold)={denom_t}/{denom_t1}/{denom_hold} | "
        f"Holiday(>=2/>=4 US on T->T+1)={hol_ge2}/{hol_ge4} | "
        f"Splits(T+1/Hold)={split_t1}/{split_hold} | LimitT+1(Close/Intraday)={lim_c_t1}/{lim_i_t1}"
    )


def verify_sources_csv() -> None:
    src_path = HERE / "sources.csv"
    rows = read_csv(src_path)
    req_cols = {
        "source_id",
        "rule_group",
        "title",
        "version_or_date",
        "pages_or_sections",
        "url",
        "evidence_type",
        "data_window",
        "reproducibility_status",
        "key_gap_or_counterevidence",
    }
    check(len(rows) >= 13, f"Expected >= 13 primary sources, got {len(rows)}")
    check(req_cols.issubset(set(rows[0].keys())), f"sources.csv missing required columns: {req_cols - set(rows[0].keys())}")
    for r in rows:
        check(bool(r["source_id"]) and bool(r["title"]) and bool(r["url"]) and bool(r["evidence_type"]), f"Blank required field in {r}")
    print(f"[PASS] Primary source index sources.csv verified ({len(rows)} entries).")


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify PR #414 Gemini research deliverables")
    ap.add_argument("--db", type=Path, default=None, help="Optional read-only path to market.sqlite (SHA-256 checked)")
    ap.add_argument("--write", action="store_true", help="Generate/overwrite CSV tables from deterministic logic and DB")
    args = ap.parse_args()

    path_rows, ledger_rows = build_synthetic_tables()
    verify_synthetic_assertions(ledger_rows)

    if args.write:
        check(args.db is not None, "--write requires --db <path_to_market.sqlite>")
        attr_rows, usability_rows = build_attribution_and_usability_from_db(args.db)
        write_csv(HERE / "synthetic_paths.csv", path_rows)
        write_csv(HERE / "switch_vs_hold_ledger.csv", ledger_rows)
        write_csv(HERE / "pair34_attribution.csv", attr_rows)
        write_csv(HERE / "usability_2014_2026.csv", usability_rows)
        print("[WRITE] Wrote synthetic_paths.csv, switch_vs_hold_ledger.csv, pair34_attribution.csv, usability_2014_2026.csv")

    # Offline verification of committed files
    compare_tables(path_rows, read_csv(HERE / "synthetic_paths.csv"), "synthetic_paths.csv")
    compare_tables(ledger_rows, read_csv(HERE / "switch_vs_hold_ledger.csv"), "switch_vs_hold_ledger.csv")
    attr_csv = read_csv(HERE / "pair34_attribution.csv")
    verify_attribution_assertions(attr_csv)
    usab_csv = read_csv(HERE / "usability_2014_2026.csv")
    verify_usability_assertions(usab_csv)
    verify_sources_csv()

    # Source-level DB verification
    if args.db is not None and not args.write:
        attr_db, usab_db = build_attribution_and_usability_from_db(args.db)
        compare_tables(attr_db, attr_csv, "pair34_attribution.csv (vs DB)", tol=1e-9)
        compare_tables(usab_db, usab_csv, "usability_2014_2026.csv (vs DB)", tol=1e-9)
        print("[PASS] Source-level DB recomputation matched committed CSVs within 1e-9.")

    print("ALL_CHECKS_PASSED")


if __name__ == "__main__":
    main()
