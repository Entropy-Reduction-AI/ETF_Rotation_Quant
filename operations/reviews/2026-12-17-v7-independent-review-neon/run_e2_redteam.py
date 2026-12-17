import csv, io, zipfile, math, statistics, hashlib, random
from collections import Counter, defaultdict
from datetime import date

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

ALL_TKS = ['DIA','IBB','XBI','XOP','XLY','XLG','XLK','QTEC','XLE','XLF','XLI','XLB','XLP','XLU','XLV']
twins = {}
for tk in ALL_TKS:
    c, o, h = load_etf(f"/tmp/r45_audit/us_twins/{tk}.csv")
    twins[tk] = (c, o, h)
    print(f"{tk:4s} sha={h[:16]}.. span={min(c)}..{max(c)} N={len(c)}")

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
all_c = {'SPY': spy_c, 'QQQ': qqq_c, **{k: twins[k][0] for k in twins}}
all_o = {'SPY': spy_o, 'QQQ': qqq_o, **{k: twins[k][1] for k in twins}}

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

def sim_static(cal, i0, w_qqq, cost_bp=0.0):
    c = cost_bp / 10000.0
    sh_s = (1.0 - w_qqq) / spy_c[cal[i0]]
    sh_q = w_qqq / qqq_c[cal[i0]]
    eq = [1.0]
    for i in range(i0 + 1, len(cal)):
        d = cal[i]
        if cal[i-1][:7] != d[:7] and 0.0 < w_qqq < 1.0:
            ps, pq = spy_o[d], qqq_o[d]
            v_now = sh_s * ps + sh_q * pq
            traded = abs((1.0 - w_qqq) * v_now - sh_s * ps) + abs(w_qqq * v_now - sh_q * pq)
            v_after = v_now - c * traded
            sh_s = (1.0 - w_qqq) * v_after / ps
            sh_q = w_qqq * v_after / pq
        eq.append(sh_s * spy_c[d] + sh_q * qqq_c[d])
    return eq

def sim_four_sleeves(cal, sig_start, pool_specs, cost_bp=0.0, lag=0):
    c = cost_bp / 10000.0
    sig_cal, i0 = build_sig_cal(cal, sig_start)
    daily_choice = {}
    for i in range(i0, len(cal) - 1):
        d = cal[i]
        if d not in sig_cal: continue
        d_a = cal[i - 250 - lag]; d_b = cal[i - 20 - lag]
        scores = {}
        for tk, tag in pool_specs:
            if d in all_c[tk] and d_a in all_c[tk] and d_b in all_c[tk]:
                scores[tk] = math.log(all_c[tk][d_b] / all_c[tk][d_a])
        cut = 0.5 * (scores['SPY'] + scores['QQQ'])
        ranked = [tk for tk in sorted(scores, key=lambda x: -scores[x]) if scores[tk] > cut]
        tag_map = dict(pool_specs)
        deduped, seen = [], set()
        for tk in ranked:
            key = tag_map[tk] if tag_map[tk] else tk
            if key not in seen:
                deduped.append(tk); seen.add(key)
        daily_choice[d] = deduped[0] if deduped else 'P'

    phases = ['月末', '第5日', '第10日', '第15日']
    sleeves = [{'SPY': 0.5 / spy_c[cal[i0]], 'QQQ': 0.5 / qqq_c[cal[i0]]} for _ in phases]
    prev_tgt = {ph: 'P' for ph in phases}
    pending = defaultdict(list)
    eq = [1.0]
    full_switches = 0.0
    tgts = []
    for i in range(i0, len(cal)):
        d = cal[i]
        if i > i0 and i in pending:
            for s_idx, ph, old_t, new_t in pending[i]:
                held = sleeves[s_idx]
                v_open = sum(sh * all_o[tk][d] for tk, sh in held.items())
                tw = {'SPY': 0.5, 'QQQ': 0.5} if new_t == 'P' else {new_t: 1.0}
                traded = sum(abs(tw.get(tk, 0.0) * v_open - held.get(tk, 0.0) * all_o[tk][d]) for tk in set(held) | set(tw))
                v_after = v_open - c * traded
                sleeves[s_idx] = {tk: w * v_after / all_o[tk][d] for tk, w in tw.items() if w > 0}
                full_switches += (0.5 if ('P' in (old_t, new_t)) else 1.0)
        if i > i0:
            eq.append(sum(sum(sh * all_c[tk][d] for tk, sh in sl.items()) for sl in sleeves) / 4.0)
        tgts.append(tuple(prev_tgt[ph] for ph in phases))
        if d in sig_cal and i + 1 < len(cal):
            ch = daily_choice[d]
            for ph in sorted(sig_cal[d]):
                s_idx = phases.index(ph)
                if ch != prev_tgt[ph]:
                    pending[i + 1].append((s_idx, ph, prev_tgt[ph], ch))
                prev_tgt[ph] = ch
    return cal[i0:], eq, full_switches, tgts

def stats(dates, eq, ref_m_vol=None):
    cal_yrs = (date.fromisoformat(dates[-1]) - date.fromisoformat(dates[0])).days / 365.25
    cagr = ((eq[-1] / eq[0]) ** (1.0 / cal_yrs) - 1.0) * 100.0
    rets = [eq[i] / eq[i-1] - 1.0 for i in range(1, len(eq))]
    vol = statistics.stdev(rets) * math.sqrt(252.0) * 100.0
    pk = eq[0]; mdd = 0.0
    for v in eq:
        if v > pk: pk = v
        dd = v / pk - 1.0
        if dd < mdd: mdd = dd
    m_cl = {}
    for d, v in zip(dates, eq): m_cl[d[:7]] = v
    yms = sorted(m_cl)
    m_ex = [(m_cl[yms[k]] / m_cl[yms[k-1]] - 1.0) - rf_m.get(yms[k], 0.0) for k in range(1, len(yms))]
    m_vol = statistics.stdev(m_ex)
    eqv = (statistics.mean(m_ex) * ((ref_m_vol or m_vol) / m_vol) * 1200.0)
    # Yearly returns
    y_cl = {}
    for d, v in zip(dates, eq): y_cl[d[:4]] = v
    yrs = sorted(y_cl)
    y_rets = {yrs[0]: (y_cl[yrs[0]] / eq[0] - 1.0) * 100.0}
    for k in range(1, len(yrs)):
        y_rets[yrs[k]] = (y_cl[yrs[k]] / y_cl[yrs[k-1]] - 1.0) * 100.0
    return {'yrs': cal_yrs, 'cagr': cagr, 'vol': vol, 'mdd': mdd*100, 'm_ex': m_ex, 'm_vol': m_vol, 'eqv': eqv, 'y_rets': y_rets}

pool_w = [('SPY',''), ('QQQ','')]
# Unbiased complete 9 GICS Sector SPDRs launched Dec 1998 (zero hindsight selection!)
pool_gics9 = [('SPY',''), ('QQQ',''), ('XLB','mat'), ('XLE','ene'), ('XLF','fin'), ('XLI','ind'), ('XLK','tec'), ('XLP','stp'), ('XLU','uti'), ('XLV','hea'), ('XLY','con')]
# Direct Tech-only expansion (SPY, QQQ + XLK or QTEC) - tests whether leaving QQQ for Tech sub-ETF works!
pool_tech_xlk = [('SPY',''), ('QQQ',''), ('XLK','tech')]
pool_tech_qtec = [('SPY',''), ('QQQ',''), ('QTEC','tech')]
# Hindsight QDII-mapped 7 extras
pool_qdii_xlk = [('SPY',''), ('QQQ',''), ('DIA',''), ('IBB','health'), ('XBI','health'), ('XOP','energy'), ('XLY','cons'), ('XLG',''), ('XLK','tech')]
pool_qdii_qtec = [('SPY',''), ('QQQ',''), ('DIA',''), ('IBB','health'), ('XBI','health'), ('XOP','energy'), ('XLY','cons'), ('XLG',''), ('QTEC','tech')]

for span_name, sig_start in [("FULL 22.4Y (2000-03-31..2022-08-26)", "2000-03-31"), ("COMMON 15.2Y (2007-06-29..2022-08-26)", "2007-06-29")]:
    print(f"\n==================== {span_name} @ 20 bps one-way ====================")
    _, i0 = build_sig_cal(cal, sig_start)
    dts = cal[i0:]
    eq_p = sim_static(cal, i0, 0.50, 20)
    eq_75 = sim_static(cal, i0, 0.75, 20)
    eq_spy = sim_static(cal, i0, 0.0, 20)
    eq_qqq = sim_static(cal, i0, 1.0, 20)
    sp_ref = stats(dts, eq_p)
    ref_mv = sp_ref['m_vol']

    rows = [
        ("P (50/50 SPY+QQQ)", eq_p, 0, None),
        ("Static 75% QQQ / 25% SPY", eq_75, 0, None),
        ("Solo SPY (100%)", eq_spy, 0, None),
        ("Solo QQQ (100%)", eq_qqq, 0, None),
    ]
    _, eq_w, sw_w, tg_w = sim_four_sleeves(cal, sig_start, pool_w, 20)
    rows.append(("W (SPY/QQQ dynamic)", eq_w, sw_w, tg_w))
    _, eq_g9, sw_g9, tg_g9 = sim_four_sleeves(cal, sig_start, pool_gics9, 20)
    rows.append(("R_GICS9 (All 9 1998 SPDRs)", eq_g9, sw_g9, tg_g9))
    _, eq_tx, sw_tx, tg_tx = sim_four_sleeves(cal, sig_start, pool_tech_xlk, 20)
    rows.append(("R_TechOnly (SPY/QQQ+XLK)", eq_tx, sw_tx, tg_tx))
    if sig_start >= "2007-06-29":
        _, eq_tq, sw_tq, tg_tq = sim_four_sleeves(cal, sig_start, pool_tech_qtec, 20)
        rows.append(("R_TechOnly (SPY/QQQ+QTEC)", eq_tq, sw_tq, tg_tq))
        _, eq_qx, sw_qx, tg_qx = sim_four_sleeves(cal, sig_start, pool_qdii_xlk, 20)
        rows.append(("R_QDII7 (w/ XLK)", eq_qx, sw_qx, tg_qx))
        _, eq_qq, sw_qq, tg_qq = sim_four_sleeves(cal, sig_start, pool_qdii_qtec, 20)
        rows.append(("R_QDII7 (w/ QTEC)", eq_qq, sw_qq, tg_qq))

    sw_stat = stats(dts, eq_w, ref_mv)
    for name, eq, sw, tg in rows:
        st = stats(dts, eq, ref_mv)
        q_diff = ""
        if tg is not None and name != "W (SPY/QQQ dynamic)":
            tot = len(tg_w)*4
            df = sum(1 for a, b in zip(tg_w, tg) for x, y in zip(a, b) if x != y)
            q_diff = f"q={df/tot*100:4.1f}% sw={sw/4:.1f}"
        elif name == "W (SPY/QQQ dynamic)":
            q_diff = f"sw={sw/4:.1f}"
        print(f"  {name:27s} | CAGR={st['cagr']:6.2f}% | Vol={st['vol']:5.2f}% | MDD={st['mdd']:6.2f}% | EqVolEx(vs P-vol)={st['eqv']:5.2f}% | vsP={st['cagr']-sp_ref['cagr']:+5.2f}% | vsW={st['cagr']-sw_stat['cagr']:+5.2f}% | {q_diff}")

    # Subperiods for R_GICS9 vs W vs P @ 20 bps
    if sig_start == "2000-03-31":
        cuts = [("2000-04..2007-06", "2000-04-03", "2007-06-29"),
                ("2007-06..2014-12", "2007-06-29", "2014-12-31"),
                ("2014-12..2022-08", "2014-12-31", "2022-08-26")]
    else:
        cuts = [("H1 2007-06..2014-12", "2007-06-29", "2014-12-31"),
                ("H2 2014-12..2022-08", "2014-12-31", "2022-08-26")]
    print("  -- Subperiods (@20bp CAGR) --")
    for clab, d_s, d_e in cuts:
        ia = next(i for i, d in enumerate(dts) if d >= d_s)
        ib = max(i for i, d in enumerate(dts) if d <= d_e)
        sub_d = dts[ia:ib+1]
        cp = stats(sub_d, eq_p[ia:ib+1])['cagr']
        c75 = stats(sub_d, eq_75[ia:ib+1])['cagr']
        cqqq = stats(sub_d, eq_qqq[ia:ib+1])['cagr']
        cw = stats(sub_d, eq_w[ia:ib+1])['cagr']
        cg9 = stats(sub_d, eq_g9[ia:ib+1])['cagr']
        extra = ""
        if sig_start >= "2007-06-29":
            cqx = stats(sub_d, eq_qx[ia:ib+1])['cagr']
            cqq = stats(sub_d, eq_qq[ia:ib+1])['cagr']
            extra = f" | QDII(XLK)={cqx:6.2f}% (vsW {cqx-cw:+5.2f}%) | QDII(QTEC)={cqq:6.2f}% (vsW {cqq-cw:+5.2f}%)"
        print(f"    {clab:20s}: P={cp:6.2f}% | 75/25={c75:6.2f}% | QQQ={cqqq:6.2f}% | W={cw:6.2f}% | GICS9={cg9:6.2f}% (vsW {cg9-cw:+5.2f}%){extra}")

    # Remove top 1 / 2 / 3 excess-over-W calendar years check
    if sig_start >= "2007-06-29":
        yw = stats(dts, eq_w)['y_rets']
        for nm, eq_r in [("R_GICS9", eq_g9), ("R_QDII7(XLK)", eq_qx), ("R_QDII7(QTEC)", eq_qq)]:
            yr = stats(dts, eq_r)['y_rets']
            diffs = sorted([(yr[y] - yw[y], y, yr[y], yw[y]) for y in sorted(yr)], reverse=True)
            top3 = ", ".join(f"{y}:{d:+.2f}%" for d, y, _, _ in diffs[:3])
            rem1 = statistics.mean(d for d, _, _, _ in diffs[1:])
            rem2 = statistics.mean(d for d, _, _, _ in diffs[2:])
            rem3 = statistics.mean(d for d, _, _, _ in diffs[3:])
            all_m = statistics.mean(d for d, _, _, _ in diffs)
            print(f"  -- Annual R-W outliers [{nm}]: mean={all_m:+.2f}%/yr | Top3=({top3}) | ex-Top1={rem1:+.2f}%, ex-Top2={rem2:+.2f}%, ex-Top3={rem3:+.2f}%")
