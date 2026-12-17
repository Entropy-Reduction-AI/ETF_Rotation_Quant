import csv, io, zipfile, math, statistics, hashlib
from collections import Counter, defaultdict

PR406 = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/38fd438d-31e7-43f9-83e5-43b405f8afc3/scratch/pr406_data"

def load_etf(path, max_date="2022-08-26"):
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    close_adj, open_adj = {}, {}
    with open(path) as f:
        for r in csv.DictReader(f):
            d = r['date']
            if d > max_date: continue
            c = float(r['close']); ac = float(r['adjclose']); op = float(r['open'])
            if c > 0 and ac > 0 and op > 0:
                close_adj[d] = ac
                open_adj[d] = op * (ac / c)
    return close_adj, open_adj, h

spy_c, spy_o, spy_sha = load_etf(f"{PR406}/country-etf/SPY.csv")
qqq_c, qqq_o, qqq_sha = load_etf(f"{PR406}/country-etf/QQQ.csv")
print("SPY sha:", spy_sha)
print("QQQ sha:", qqq_sha)

twins = {}
for tk in ['DIA','IBB','XBI','XOP','XLY','XLG','XLK','QTEC']:
    c, o, h = load_etf(f"/tmp/r45_audit/us_twins/{tk}.csv")
    twins[tk] = (c, o, h)
    print(f"{tk:4s} sha: {h} ({min(c)}..{max(c)}, {len(c)} days)")

# Load French monthly RF (for exact monthly excess return & equal-vol scaling)
rf_m = {}
with zipfile.ZipFile(f"{PR406}/french-industry/F-F_Research_Data_Factors_CSV.zip") as z:
    with z.open(z.namelist()[0]) as raw:
        rdr = csv.reader(io.TextIOWrapper(raw, encoding='latin1'))
        for r in rdr:
            if [x.strip() for x in r] == ['', 'Mkt-RF', 'SMB', 'HML', 'RF']: break
        for r in rdr:
            if not r or not r[0].strip().isdigit() or len(r[0].strip()) != 6: break
            ym = r[0].strip()[:4] + '-' + r[0].strip()[4:]
            rf_m[ym] = float(r[4].strip()) / 100.0

cal = sorted(set(spy_c) & set(qqq_c))
assert all(d in twins['DIA'][0] and d in twins['XLK'][0] and d in twins['XLY'][0] for d in cal)
print(f"Common SPY/QQQ US calendar up to 2022-08-26: {len(cal)} days ({cal[0]}..{cal[-1]})")

# Build 4-sleeve signal calendar exactly as domestic.py: (第5日, 第10日, 第15日, 月末)
def build_sig_cal(cal, sig_start):
    i0 = next(i for i, d in enumerate(cal) if d >= sig_start)
    sig_cal = defaultdict(list)
    for i in range(len(cal) - 1):
        d = cal[i]
        if d >= sig_start and (i == 0 or cal[i-1][:7] != d[:7]):
            for n in (5, 10, 15):
                if i + n - 1 < len(cal) - 1:
                    sig_cal[cal[i + n - 1]].append(f"第{n}日")
        if i >= i0 and cal[i+1][:7] != d[:7]:
            sig_cal[d].append("月末")
    return sig_cal, i0

# Simulate monthly-rebalanced static w_qqq portfolio (rebalanced on 1st trading day of each month at open or close)
def sim_static(cal, i0, w_qqq, cost_bp=0.0, exec_at="open"):
    c = cost_bp / 10000.0
    px_s = spy_o if exec_at == "open" else spy_c
    px_q = qqq_o if exec_at == "open" else qqq_c
    # Start on cal[i0] close with exact target weights
    val = 1.0
    sh_s = (1.0 - w_qqq) * val / spy_c[cal[i0]]
    sh_q = w_qqq * val / qqq_c[cal[i0]]
    eq = [1.0]
    trades = 0
    for i in range(i0 + 1, len(cal)):
        d = cal[i]
        if cal[i-1][:7] != d[:7] and 0.0 < w_qqq < 1.0:
            # 1st trading day of month rebalance
            ps, pq = px_s[d], px_q[d]
            v_now = sh_s * ps + sh_q * pq
            tgt_s = (1.0 - w_qqq) * v_now
            tgt_q = w_qqq * v_now
            traded = abs(tgt_s - sh_s * ps) + abs(tgt_q - sh_q * pq)
            v_after = v_now - c * traded
            sh_s = (1.0 - w_qqq) * v_after / ps
            sh_q = w_qqq * v_after / pq
            trades += traded / v_now
        eq.append(sh_s * spy_c[d] + sh_q * qqq_c[d])
    return eq, trades

# Simulate 4-sleeve dynamic engine (W or R) with exact domestic.py ranking & dedup
# exec_mode: "open_both" (sell T+1 open, buy T+1 open) or "open_sell_close_buy" (Round 5: sell T+1 open, cash intraday, buy T+1 close!)
def sim_four_sleeves(cal, sig_start, pool_specs, cost_bp=0.0, lag=0, exec_mode="open_both"):
    c = cost_bp / 10000.0
    sig_cal, i0 = build_sig_cal(cal, sig_start)
    # Precompute daily scores & top choice
    all_c = {'SPY': spy_c, 'QQQ': qqq_c, **{k: twins[k][0] for k in twins}}
    all_o = {'SPY': spy_o, 'QQQ': qqq_o, **{k: twins[k][1] for k in twins}}

    daily_choice = {}
    for i in range(i0, len(cal) - 1):
        d = cal[i]
        if d not in sig_cal: continue
        if i - 250 - lag < 0: continue
        d_a = cal[i - 250 - lag]
        d_b = cal[i - 20 - lag]
        scores = {}
        for tk, tag in pool_specs:
            # Must be listed on d, and have d_a and d_b prices
            if d in all_c[tk] and d_a in all_c[tk] and d_b in all_c[tk]:
                scores[tk] = math.log(all_c[tk][d_b] / all_c[tk][d_a])
        cut = 0.5 * (scores['SPY'] + scores['QQQ'])
        ranked = [tk for tk in sorted(scores, key=lambda x: -scores[x]) if scores[tk] > cut]
        # Dedup non-empty sector tags (exactly as domestic.py chosen: biotech IBB & XBI share 'health')
        tag_map = dict(pool_specs)
        deduped = []; seen = set()
        for tk in ranked:
            tg = tag_map[tk]
            key = tg if tg else tk
            if key not in seen:
                deduped.append(tk); seen.add(key)
        daily_choice[d] = deduped[0] if deduped else 'P'

    phases = ['月末', '第5日', '第10日', '第15日']
    # Each sleeve starts with 0.5 SPY + 0.5 QQQ at cal[i0] close
    sleeves = []
    for _ in phases:
        sleeves.append({'SPY': 0.5 / spy_c[cal[i0]], 'QQQ': 0.5 / qqq_c[cal[i0]]})
    prev_tgt = {ph: 'P' for ph in phases}
    pending = defaultdict(list) # exec_index -> list of (sleeve_idx, ph, old_tgt, new_tgt)

    eq = [1.0]
    full_switches = 0
    tgt_hist = [] # daily list of 4 targets
    # Episode / first-period vs continuation tracking (on pre-fee sleeve returns vs W)
    period_records = [] # (ph, sig_d, exec_d, next_exec_d, is_first_period, old_tgt, new_tgt)
    last_exec_for_ph = {}

    for i in range(i0, len(cal)):
        d = cal[i]
        if i > i0 and i in pending:
            # Execute pending orders on day d (T+1)
            for s_idx, ph, old_t, new_t in pending[i]:
                held = sleeves[s_idx]
                # Sell / value at T+1 OPEN
                v_open = sum(sh * all_o[tk][d] for tk, sh in held.items())
                tgt_weights = {'SPY': 0.5, 'QQQ': 0.5} if new_t == 'P' else {new_t: 1.0}
                if exec_mode == "open_both":
                    traded = sum(abs(tgt_weights.get(tk, 0.0) * v_open - held.get(tk, 0.0) * all_o[tk][d]) for tk in set(held) | set(tgt_weights))
                    v_after = v_open - c * traded
                    sleeves[s_idx] = {tk: w * v_after / all_o[tk][d] for tk, w in tgt_weights.items() if w > 0}
                elif exec_mode == "open_sell_close_buy":
                    # Keep overlapping shares untouched; sell reduced shares at OPEN, hold cash intraday, buy increased shares at CLOSE!
                    cash = 0.0
                    new_held = {}
                    for tk in set(held) | set(tgt_weights):
                        cur_w_open = (held.get(tk, 0.0) * all_o[tk][d]) / v_open
                        tw = tgt_weights.get(tk, 0.0)
                        if cur_w_open > tw + 1e-12:
                            sell_frac = cur_w_open - tw
                            sell_amt = sell_frac * v_open
                            cash += sell_amt * (1.0 - c)
                            rem_sh = held[tk] * (tw / cur_w_open)
                            if rem_sh > 0: new_held[tk] = rem_sh
                        elif cur_w_open > 0:
                            new_held[tk] = held[tk]
                    # At CLOSE of day d, use available cash to buy target additions!
                    inc_tks = [tk for tk, tw in tgt_weights.items() if tw > (held.get(tk, 0.0) * all_o[tk][d]) / v_open + 1e-12]
                    if cash > 0 and inc_tks:
                        tot_inc = sum(tgt_weights[tk] - (held.get(tk, 0.0) * all_o[tk][d]) / v_open for tk in inc_tks)
                        buy_budget = cash / (1.0 + c)
                        for tk in inc_tks:
                            w_inc = (tgt_weights[tk] - (held.get(tk, 0.0) * all_o[tk][d]) / v_open) / tot_inc
                            new_held[tk] = new_held.get(tk, 0.0) + (buy_budget * w_inc) / all_c[tk][d]
                    sleeves[s_idx] = new_held
                full_switches += (0.5 if ('P' in (old_t, new_t)) else 1.0)

        if i > i0:
            v_tot = sum(sum(sh * all_c[tk][d] for tk, sh in sl.items()) for sl in sleeves) / 4.0
            eq.append(v_tot)

        tgt_hist.append(tuple(prev_tgt[ph] for ph in phases))

        if d in sig_cal and i + 1 < len(cal):
            choice = daily_choice[d]
            for ph in sorted(sig_cal[d]):
                s_idx = phases.index(ph)
                old_t = prev_tgt[ph]
                is_first = (choice != old_t)
                if ph in last_exec_for_ph:
                    prev_rec = last_exec_for_ph[ph]
                    period_records.append((*prev_rec, i + 1))
                last_exec_for_ph[ph] = (ph, d, i + 1, is_first, old_t, choice)
                if choice != old_t:
                    pending[i + 1].append((s_idx, ph, old_t, choice))
                prev_tgt[ph] = choice

    return cal[i0:], eq, full_switches, tgt_hist, period_records

def summarize(dates, eq):
    yrs = (len(dates) - 1) / 252.0
    # Also exact calendar years
    from datetime import date
    d0 = date.fromisoformat(dates[0]); d1 = date.fromisoformat(dates[-1])
    cal_yrs = (d1 - d0).days / 365.25
    cagr = (eq[-1] / eq[0]) ** (1.0 / cal_yrs) - 1.0
    rets = [eq[i] / eq[i-1] - 1.0 for i in range(1, len(eq))]
    vol = statistics.stdev(rets) * math.sqrt(252.0)
    peak = eq[0]; mdd = 0.0
    for v in eq:
        if v > peak: peak = v
        dd = v / peak - 1.0
        if dd < mdd: mdd = dd
    # Monthly returns for excess-vol scaling using French RF
    m_close = {}
    for d, v in zip(dates, eq):
        m_close[d[:7]] = v
    yms = sorted(m_close)
    m_ex = []
    for k in range(1, len(yms)):
        r_m = m_close[yms[k]] / m_close[yms[k-1]] - 1.0
        m_ex.append(r_m - rf_m.get(yms[k], 0.0))
    return {
        'cal_yrs': cal_yrs, 'cagr': cagr * 100, 'vol': vol * 100, 'mdd': mdd * 100,
        'end_mult': eq[-1] / eq[0], 'm_ex': m_ex, 'yms': yms[1:]
    }

print("\n================ EXPERIMENT E1: QQQ vs SPY (2000-04-03 to 2022-08-26) ================")
sig_start_e1 = "2000-03-31"
_, i0_e1 = build_sig_cal(cal, sig_start_e1)
dates_e1 = cal[i0_e1:]

for bp in (0, 5, 20):
    eq_p, to_p = sim_static(cal, i0_e1, 0.50, bp)
    eq_75, to_75 = sim_static(cal, i0_e1, 0.75, bp)
    eq_spy, _ = sim_static(cal, i0_e1, 0.0, bp)
    eq_qqq, _ = sim_static(cal, i0_e1, 1.0, bp)
    _, eq_w_op, sw_w, tgts_w, _ = sim_four_sleeves(cal, sig_start_e1, [('SPY',''), ('QQQ','')], bp, lag=0, exec_mode="open_both")
    _, eq_w_cl, _, _, _ = sim_four_sleeves(cal, sig_start_e1, [('SPY',''), ('QQQ','')], bp, lag=0, exec_mode="open_sell_close_buy")

    sp, s75, sspy, sqqq, sw, swc = map(lambda e: summarize(dates_e1, e), [eq_p, eq_75, eq_spy, eq_qqq, eq_w_op, eq_w_cl])
    # Equal-vol monthly excess return matched to min monthly excess vol among (P, 75/25, QQQ, W)
    vols_m = [statistics.stdev(s['m_ex']) for s in (sp, s75, sqqq, sw)]
    vmin = min(vols_m)
    eqv_ex = [statistics.mean(s['m_ex']) * (vmin / statistics.stdev(s['m_ex'])) * 1200 for s in (sp, s75, sqqq, sw)]
    if bp == 0:
        qqq_wt = statistics.mean(sum(1.0 if x=='QQQ' else (0.5 if x=='P' else 0.0) for x in row)/4.0 for row in tgts_w)
        print(f"E1 span: {dates_e1[0]}..{dates_e1[-1]} ({sp['cal_yrs']:.2f} cal yrs), W avg QQQ target={qqq_wt*100:.2f}%, W full_switches={sw_w} ({sw_w/4/sp['cal_yrs']:.2f} full-core/yr)")
    print(f"--- E1 @ {bp} bps one-way ---")
    print(f"  P (50/50)    : CAGR={sp['cagr']:6.2f}% | Vol={sp['vol']:5.2f}% | MDD={sp['mdd']:6.2f}% | EqVolAnnEx={eqv_ex[0]:5.2f}%")
    print(f"  Static 75/25 : CAGR={s75['cagr']:6.2f}% | Vol={s75['vol']:5.2f}% | MDD={s75['mdd']:6.2f}% | EqVolAnnEx={eqv_ex[1]:5.2f}%")
    print(f"  Solo SPY     : CAGR={sspy['cagr']:6.2f}% | Vol={sspy['vol']:5.2f}% | MDD={sspy['mdd']:6.2f}%")
    print(f"  Solo QQQ     : CAGR={sqqq['cagr']:6.2f}% | Vol={sqqq['vol']:5.2f}% | MDD={sqqq['mdd']:6.2f}% | EqVolAnnEx={eqv_ex[2]:5.2f}%")
    print(f"  W (open/open): CAGR={sw['cagr']:6.2f}% | Vol={sw['vol']:5.2f}% | MDD={sw['mdd']:6.2f}% | EqVolAnnEx={eqv_ex[3]:5.2f}% | W-P={sw['cagr']-sp['cagr']:+5.2f}% | W-75/25={sw['cagr']-s75['cagr']:+5.2f}%")
    print(f"  W (open/clos): CAGR={swc['cagr']:6.2f}% | Vol={swc['vol']:5.2f}% | MDD={swc['mdd']:6.2f}% | W_cl-P={swc['cagr']-sp['cagr']:+5.2f}% | W_cl-W_op={swc['cagr']-sw['cagr']:+5.2f}%")

# Subperiod check for E1 @ 20 bps: 2000-03-31..2011-06-30 vs 2011-06-30..2022-08-26
mid_idx = next(i for i, d in enumerate(dates_e1) if d >= "2011-06-30")
eq_p20, _ = sim_static(cal, i0_e1, 0.50, 20)
eq_75_20, _ = sim_static(cal, i0_e1, 0.75, 20)
_, eq_w20, _, _, _ = sim_four_sleeves(cal, sig_start_e1, [('SPY',''), ('QQQ','')], 20, lag=0, exec_mode="open_both")
for lab, sl in [("H1 2000-03..2011-06", slice(0, mid_idx+1)), ("H2 2011-06..2022-08", slice(mid_idx, len(dates_e1)))]:
    sp_h = summarize(dates_e1[sl], eq_p20[sl])
    s75_h = summarize(dates_e1[sl], eq_75_20[sl])
    sw_h = summarize(dates_e1[sl], eq_w20[sl])
    print(f"  E1 @20bp {lab}: P={sp_h['cagr']:6.2f}%, 75/25={s75_h['cagr']:6.2f}%, W={sw_h['cagr']:6.2f}% (W-P={sw_h['cagr']-sp_h['cagr']:+5.2f}%, W-75/25={sw_h['cagr']-s75_h['cagr']:+5.2f}%)")

print("\n================ EXPERIMENT E2: US TWIN POOL R vs W vs P (2007-06-29 to 2022-08-26) ================")
# All 9 ETFs (SPY, QQQ, DIA, IBB, XBI, XOP, XLY, XLG, and XLK or QTEC) have >=250 trading days by 2007-06-29!
sig_start_e2 = "2007-06-29"
_, i0_e2 = build_sig_cal(cal, sig_start_e2)
dates_e2 = cal[i0_e2:]

pool_w = [('SPY',''), ('QQQ','')]
pool_r_xlk = [('SPY',''), ('QQQ',''), ('DIA',''), ('IBB','health'), ('XBI','health'), ('XOP','energy'), ('XLY','cons'), ('XLG',''), ('XLK','tech')]
pool_r_qtec = [('SPY',''), ('QQQ',''), ('DIA',''), ('IBB','health'), ('XBI','health'), ('XOP','energy'), ('XLY','cons'), ('XLG',''), ('QTEC','tech')]
pool_r_nosectech = [('SPY',''), ('QQQ',''), ('IBB','health'), ('XBI','health'), ('XOP','energy'), ('XLY','cons')]

for bp in (0, 5, 20):
    eq_p, _ = sim_static(cal, i0_e2, 0.50, bp)
    eq_75, _ = sim_static(cal, i0_e2, 0.75, bp)
    _, eq_w, sw_w, tgts_w, _ = sim_four_sleeves(cal, sig_start_e2, pool_w, bp, lag=0, exec_mode="open_both")
    _, eq_r1, sw_r1, tgts_r1, recs_r1 = sim_four_sleeves(cal, sig_start_e2, pool_r_xlk, bp, lag=0, exec_mode="open_both")
    _, eq_r2, sw_r2, tgts_r2, recs_r2 = sim_four_sleeves(cal, sig_start_e2, pool_r_qtec, bp, lag=0, exec_mode="open_both")
    _, eq_rn, sw_rn, tgts_rn, _ = sim_four_sleeves(cal, sig_start_e2, pool_r_nosectech, bp, lag=0, exec_mode="open_both")
    _, eq_r1_cl, _, _, _ = sim_four_sleeves(cal, sig_start_e2, pool_r_xlk, bp, lag=0, exec_mode="open_sell_close_buy")

    sp, s75, sw, sr1, sr2, srn, sr1c = map(lambda e: summarize(dates_e2, e), [eq_p, eq_75, eq_w, eq_r1, eq_r2, eq_rn, eq_r1_cl])
    if bp == 0:
        tot_sd = len(tgts_w) * 4
        diff_xlk = sum(1 for rw, rr in zip(tgts_w, tgts_r1) for a, b in zip(rw, rr) if a != b)
        tech_xlk = sum(1 for rw, rr in zip(tgts_w, tgts_r1) for a, b in zip(rw, rr) if a == 'QQQ' and b == 'XLK')
        diff_qtec = sum(1 for rw, rr in zip(tgts_w, tgts_r2) for a, b in zip(rw, rr) if a != b)
        tech_qtec = sum(1 for rw, rr in zip(tgts_w, tgts_r2) for a, b in zip(rw, rr) if a == 'QQQ' and b == 'QTEC')
        c1 = Counter(b for rr in tgts_r1 for b in rr)
        c2 = Counter(b for rr in tgts_r2 for b in rr)
        print(f"E2 span: {dates_e2[0]}..{dates_e2[-1]} ({sp['cal_yrs']:.2f} cal yrs, {tot_sd} sleeve-days)")
        print(f"  R(XLK)  diff vs W: {diff_xlk}/{tot_sd} ({diff_xlk/tot_sd*100:.1f}%), (QQQ->XLK)={tech_xlk}, switches: W={sw_w}, R={sw_r1}, targets={dict(c1.most_common())}")
        print(f"  R(QTEC) diff vs W: {diff_qtec}/{tot_sd} ({diff_qtec/tot_sd*100:.1f}%), (QQQ->QTEC)={tech_qtec}, switches: W={sw_w}, R={sw_r2}, targets={dict(c2.most_common())}")
    print(f"--- E2 @ {bp} bps one-way ---")
    print(f"  P (50/50)       : CAGR={sp['cagr']:6.2f}% | Vol={sp['vol']:5.2f}% | MDD={sp['mdd']:6.2f}%")
    print(f"  Static 75/25    : CAGR={s75['cagr']:6.2f}% | Vol={s75['vol']:5.2f}% | MDD={s75['mdd']:6.2f}%")
    print(f"  W (SPY/QQQ)     : CAGR={sw['cagr']:6.2f}% | Vol={sw['vol']:5.2f}% | MDD={sw['mdd']:6.2f}% | W-P={sw['cagr']-sp['cagr']:+5.2f}% | W-75/25={sw['cagr']-s75['cagr']:+5.2f}%")
    print(f"  R_full (w/ XLK) : CAGR={sr1['cagr']:6.2f}% | Vol={sr1['vol']:5.2f}% | MDD={sr1['mdd']:6.2f}% | R-W={sr1['cagr']-sw['cagr']:+5.2f}% | R-P={sr1['cagr']-sp['cagr']:+5.2f}% (close_buy R-W={sr1c['cagr']-sw['cagr']:+5.2f}%)")
    print(f"  R_full (w/ QTEC): CAGR={sr2['cagr']:6.2f}% | Vol={sr2['vol']:5.2f}% | MDD={sr2['mdd']:6.2f}% | R-W={sr2['cagr']-sw['cagr']:+5.2f}% | R-P={sr2['cagr']-sp['cagr']:+5.2f}%")
    print(f"  R_no_tech_mega  : CAGR={srn['cagr']:6.2f}% | Vol={srn['vol']:5.2f}% | MDD={srn['mdd']:6.2f}% | R-W={srn['cagr']-sw['cagr']:+5.2f}% | R-P={srn['cagr']-sp['cagr']:+5.2f}%")

# Decompose first holding period vs continuation periods on R != W (pre-fee) for both R(XLK) and R(QTEC)!
all_c = {'SPY': spy_c, 'QQQ': qqq_c, **{k: twins[k][0] for k in twins}}
all_o = {'SPY': spy_o, 'QQQ': qqq_o, **{k: twins[k][1] for k in twins}}
# Get W's decision choice on each signal day in E2
_, _, _, _, recs_w = sim_four_sleeves(cal, sig_start_e2, pool_w, 0, lag=0)
w_map = {(ph, sig_d): new_t for ph, sig_d, ex_i, is_f, old_t, new_t, nx_i in recs_w}

for label, recs in [("R(XLK)", recs_r1), ("R(QTEC)", recs_r2)]:
    first_diffs, cont_diffs, tech_diffs, nontech_diffs = [], [], [], []
    first_days, cont_days = 0, 0
    for ph, sig_d, ex_i, is_f, old_t, new_t, nx_i in recs:
        w_t = w_map[(ph, sig_d)]
        if new_t == w_t: continue
        d_in, d_out = cal[ex_i], cal[nx_i]
        r_ret = all_o[new_t][d_out] / all_o[new_t][d_in] - 1.0
        w_ret = (0.5*(all_o['SPY'][d_out]/all_o['SPY'][d_in]) + 0.5*(all_o['QQQ'][d_out]/all_o['QQQ'][d_in]) - 1.0) if w_t=='P' else (all_o[w_t][d_out]/all_o[w_t][d_in] - 1.0)
        diff = (r_ret - w_ret) * 100.0
        nd = nx_i - ex_i
        if is_f:
            first_diffs.append(diff); first_days += nd
        else:
            cont_diffs.append(diff); cont_days += nd
        if new_t in ('XLK', 'QTEC'):
            tech_diffs.append((diff, nd))
        else:
            nontech_diffs.append((diff, nd))
    ann_first = (sum(first_diffs) / first_days * 252.0) if first_days else 0.0
    ann_cont = (sum(cont_diffs) / cont_days * 252.0) if cont_days else 0.0
    t_days = sum(nd for _, nd in tech_diffs); nt_days = sum(nd for _, nd in nontech_diffs)
    ann_tech = (sum(x for x, _ in tech_diffs) / t_days * 252.0) if t_days else 0.0
    ann_nontech = (sum(x for x, _ in nontech_diffs) / nt_days * 252.0) if nt_days else 0.0
    tot_days = first_days + cont_days
    ann_all_g = (sum(first_diffs) + sum(cont_diffs)) / tot_days * 252.0
    print(f"\n[{label} Pre-Fee Local Gross Advantage g Decomposition (2007-07..2022-08)]")
    print(f"  All R!=W periods: N={len(first_diffs)+len(cont_diffs)} ({tot_days} sleeve-days), local gross g = {ann_all_g:+.2f}%/yr")
    print(f"  First-period after switch-in: N={len(first_diffs)} ({first_days}d), mean/period={statistics.mean(first_diffs):+.3f}%, ann local g = {ann_first:+.2f}%/yr")
    print(f"  Continuation periods        : N={len(cont_diffs)} ({cont_days}d), mean/period={statistics.mean(cont_diffs):+.3f}%, ann local g = {ann_cont:+.2f}%/yr")
    print(f"  Tech sub-ETF (XLK/QTEC)     : N={len(tech_diffs)} ({t_days}d), ann local g = {ann_tech:+.2f}%/yr")
    print(f"  Non-tech sectors (IBB/XBI/XOP/XLY/DIA/XLG): N={len(nontech_diffs)} ({nt_days}d), ann local g = {ann_nontech:+.2f}%/yr")
