"""Independent recheck of Gemini's switch-vs-hold ledger (PR #415).

Own implementation, written from the cost rule in the brief and the strategy
definitions in Gemini's report section 3, not from Gemini's code:

  * one-way cost c; selling S yields cash S(1-c); buying B costs cash B(1+c);
    a rebalance is self-financing, so S(1-c) = B(1+c).
  * the amount to sell is found by bisection on the post-trade weight, then
    checked against the closed form S = (v_sell - w_keep*V) / (1 - w_keep*k),
    k = 2c/(1+c).  The closed form is only a check here.

Usage (from the repo root):
  python3 -I results/v7-factor-research/opus/recheck_gemini_ledger.py \
      <gemini switch_vs_hold_ledger.csv> <gemini synthetic_paths.csv> <out_dir>

Writes <out_dir>/gemini_ledger_recheck.csv (one row per Gemini ledger row,
with our value next to theirs) and <out_dir>/gemini_ledger_summary.csv (one
row per path x strategy x fee).  Prints the reconciliation and ends with
'ledger recheck finished' whatever the outcome; mismatches are listed above it.
"""
import csv
import sys
from pathlib import Path

CAP = 100_000.0
# Paths as written in Gemini's report section 3 (monthly returns, signal winner, margin).
PATHS = {
    "P1_whipsaw": dict(rA=[0.030, 0.020, 0.015, 0.020], rB=[0.010, 0.015, 0.010, 0.015],
                       win=["B", "A", "A", "A"], margin=[0.005, 0.025, 0.030, 0.035]),
    "P2_trend": dict(rA=[0.010, 0.010, 0.005, 0.005], rB=[0.040, 0.035, 0.030, 0.025],
                     win=["B", "B", "B", "B"], margin=[0.005, 0.035, 0.060, 0.085]),
}
FEES = (0, 5, 20)
BAND = 0.02  # hysteresis band in the report; a synthetic parameter, not a proposal


def targets(strategy, win, margin):
    """Target weight of A at each decision; None = no trade (let weights drift)."""
    out, side = [], "A"  # incumbent at t=0 is A for every strategy
    for w, m in zip(win, margin):
        if strategy == "Full_Immediate":
            side = w
            out.append(1.0 if side == "A" else 0.0)
        elif strategy == "Full_Hysteresis_2pct":
            if w != side and m >= BAND:
                side = w
            out.append(1.0 if side == "A" else 0.0)
        elif strategy == "Full_Lock_100pctA":
            out.append(1.0)
        elif strategy in ("Half_Immediate_TradeOnFlip", "Half_Hysteresis_TradeOnFlip"):
            new = w if (strategy.startswith("Half_Immediate") or m >= BAND) else side
            out.append(None if new == side else (0.75 if new == "A" else 0.25))
            side = new
        elif strategy == "BM_50_50_Monthly":
            out.append(0.5)
        else:
            raise ValueError(strategy)
    return out


INIT = {"Full_Immediate": 1.0, "Full_Hysteresis_2pct": 1.0, "Full_Lock_100pctA": 1.0,
        "Half_Immediate_TradeOnFlip": 0.75, "Half_Hysteresis_TradeOnFlip": 0.75,
        "BM_50_50_Monthly": 0.5}


def rebalance(vA, vB, w, c):
    """Return (sell_side, S, B) that moves A's weight to w under S(1-c)=B(1+c)."""
    V = vA + vB
    if abs(vA / V - w) < 1e-12:
        return None, 0.0, 0.0
    if vA / V > w:
        sell_side, v_sell, keep = "A", vA, w
    else:
        sell_side, v_sell, keep = "B", vB, 1.0 - w

    def post_weight_of_seller(S):
        Bq = S * (1 - c) / (1 + c)
        return (v_sell - S) / (V - S + Bq)

    lo, hi = 0.0, v_sell
    for _ in range(200):
        mid = (lo + hi) / 2
        if post_weight_of_seller(mid) > keep:
            lo = mid
        else:
            hi = mid
    S = (lo + hi) / 2
    k = 2 * c / (1 + c)
    closed = (v_sell - keep * V) / (1 - keep * k)
    assert abs(S - closed) < 1e-6, (S, closed)
    return sell_side, S, S * (1 - c) / (1 + c)


def run(path, strategy, bps):
    p = PATHS[path]
    c = bps / 10_000
    qA = CAP * INIT[strategy]
    qB = CAP - qA
    pA = pB = 1.0
    rows = []
    for t, tgt in enumerate(targets(strategy, p["win"], p["margin"])):
        vA, vB = qA * pA, qB * pB
        V_pre = vA + vB
        side, S, Bq = (None, 0.0, 0.0) if tgt is None else rebalance(vA, vB, tgt, c)
        if side == "A":
            qA -= S / pA
            qB += Bq / pB
        elif side == "B":
            qB -= S / pB
            qA += Bq / pA
        fee = c * S + c * Bq
        V_post = qA * pA + qB * pB
        assert abs(V_post - (V_pre - fee)) < 1e-7
        assert abs(S * (1 - c) - Bq * (1 + c)) < 1e-7
        pA *= 1 + p["rA"][t]
        pB *= 1 + p["rB"][t]
        rows.append(dict(t=t, V_pre=V_pre, wA_drifted=vA / V_pre, legs=2 if side else 0,
                         sell=S, buy=Bq, sell_fee=c * S, buy_fee=c * Bq, fee=fee,
                         V_post=V_post, V_end=qA * pA + qB * pB, qA=qA, qB=qB))
    return rows


def main(ledger_path, paths_path, out_dir):
    out_dir = Path(out_dir)
    problems = []

    # 1. the synthetic paths file matches the report text
    for r in csv.DictReader(open(paths_path, encoding="utf-8")):
        p, t = PATHS[r["path_id"]], int(r["period_t"])
        if (abs(float(r["rA_month"]) - p["rA"][t]) > 1e-12 or abs(float(r["rB_month"]) - p["rB"][t]) > 1e-12
                or r["signal_winner"] != p["win"][t] or abs(float(r["score_margin"]) - p["margin"][t]) > 1e-12):
            problems.append(f"paths file differs from report at {r['path_id']} t={t}")

    # 2. every ledger row against ours
    ours = {(path, s, b): run(path, s, b) for path in PATHS for s in INIT for b in FEES}
    gem = list(csv.DictReader(open(ledger_path, encoding="utf-8")))
    cols = [("V_pre", "V_pre"), ("wA_drifted", "wA_drifted"), ("trade_legs", "legs"),
            ("sell_notional", "sell"), ("buy_notional", "buy"), ("sell_fee", "sell_fee"),
            ("buy_fee", "buy_fee"), ("total_fee", "fee"), ("V_post", "V_post"),
            ("V_end", "V_end"), ("qA_end", "qA"), ("qB_end", "qB")]
    out, worst = [], 0.0
    for g in gem:
        key = (g["path_id"], g["strategy"], int(g["fee_bps_oneway"]))
        o = ours[key][int(g["period_t"])]
        row = dict(path_id=key[0], strategy=key[1], fee_bps_oneway=key[2], period_t=g["period_t"])
        status = "match"
        for gc, oc in cols:
            gv, ov = float(g[gc]), float(o[oc])
            d = abs(gv - ov)
            tol = 1e-6 if gc.startswith("wA") else 1e-5  # Gemini rounds money to 1e-6, weights to 1e-8
            worst = max(worst, d if not gc.startswith("wA") else 0.0)
            row[f"gemini_{gc}"], row[f"opus_{gc}"] = g[gc], f"{ov:.6f}"
            if d > tol:
                status = "MISMATCH"
                problems.append(f"{key} t={g['period_t']} {gc}: gemini {gv} vs ours {ov:.6f}")
        row["status"] = status
        out.append(row)
    with open(out_dir / "gemini_ledger_recheck.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    # 3. per path x strategy x fee: legs, turnover, fees, end value, attribution
    summ = []
    for path in PATHS:
        for b in FEES:
            bm = ours[(path, "BM_50_50_Monthly", b)]
            fi = ours[(path, "Full_Immediate", b)]
            for s in INIT:
                r = ours[(path, s, b)]
                gross = ours[(path, s, 0)][-1]["V_end"]
                end = r[-1]["V_end"]
                summ.append(dict(
                    path_id=path, strategy=s, fee_bps_oneway=b,
                    legs=sum(x["legs"] for x in r),
                    rebalances=sum(1 for x in r if x["legs"]),
                    sell_total=round(sum(x["sell"] for x in r), 2),
                    buy_total=round(sum(x["buy"] for x in r), 2),
                    turnover_one_way_pct=round(100 * sum((x["sell"] + x["buy"]) / 2 / x["V_pre"] for x in r), 4),
                    fee_paid=round(sum(x["fee"] for x in r), 2),
                    fee_bps_of_start=round(sum(x["fee"] for x in r) / CAP * 1e4, 2),
                    end_value=round(end, 2),
                    end_return_pct=round(100 * (end / CAP - 1), 4),
                    fee_drag_on_end=round(gross - end, 2),
                    vs_bm_end=round(end - bm[-1]["V_end"], 2),
                    vs_bm_fee_diff=round(sum(x["fee"] for x in r) - sum(x["fee"] for x in bm), 2),
                    vs_full_immediate_end=round(end - fi[-1]["V_end"], 2),
                    vs_full_immediate_gross=round(gross - ours[(path, "Full_Immediate", 0)][-1]["V_end"], 2),
                ))
    with open(out_dir / "gemini_ledger_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0]))
        w.writeheader()
        w.writerows(summ)

    # 4. Gemini's break-even whipsaw probability p* = G1/(G1+L1+4c) uses the first month only.
    #    The same question on the full 4-month ledger: mix P1 (whipsaw) with prob p and P2 (trend)
    #    with 1-p; at which p do "switch now" and "wait for the 2% band" have equal expected end value?
    for b in (5, 20):
        c = b / 1e4
        lose = ours[("P1_whipsaw", "Full_Hysteresis_2pct", b)][-1]["V_end"] - ours[("P1_whipsaw", "Full_Immediate", b)][-1]["V_end"]
        gain = ours[("P2_trend", "Full_Immediate", b)][-1]["V_end"] - ours[("P2_trend", "Full_Hysteresis_2pct", b)][-1]["V_end"]
        print(f"break-even whipsaw prob at {b} bps: first-month formula {0.03 / (0.05 + 4 * c):.4f}, "
              f"full ledger {gain / (gain + lose):.4f}")

    n_match = sum(r["status"] == "match" for r in out)
    print(f"ledger rows: {len(gem)} (expected {len(PATHS) * len(INIT) * len(FEES) * 4}); "
          f"match {n_match}, mismatch {len(gem) - n_match}; largest money gap {worst:.2e}")
    print(f"rows at 5/20 bps: {sum(int(r['fee_bps_oneway']) in (5, 20) for r in gem)}")
    for p in problems[:40]:
        print("  ", p)
    print("ledger recheck finished")


if __name__ == "__main__":
    main(*sys.argv[1:4])
