import csv, io, zipfile, math, statistics, sqlite3, runpy
from collections import Counter, defaultdict
from fractions import Fraction as F

print("=== PART 1: INDEPENDENT PURE-PYTHON AUDIT OF ROUND 4 EXTERNAL ===")
def load_ff(zip_path, cols, stop_ym=200512):
    with zipfile.ZipFile(zip_path) as z:
        with z.open(z.namelist()[0]) as raw:
            rdr = csv.reader(io.TextIOWrapper(raw, encoding='latin1'))
            for r in rdr:
                if [x.strip() for x in r] == [''] + cols:
                    break
            months, data = [], []
            for r in rdr:
                ym = int(r[0].strip())
                months.append(ym)
                data.append([float(x.strip()) / 100.0 for x in r[1:]])
                if ym == stop_ym:
                    break
    return months, data

names12 = 'NoDur Durbl Manuf Enrgy Chems BusEq Telcm Utils Shops Hlth Money Other'.split()
m12, r12 = load_ff('/tmp/r45_audit/12_Industry_Portfolios_CSV.zip', names12)
mf, rf_tab = load_ff('/tmp/r45_audit/F-F_Research_Data_Factors_CSV.zip', ['Mkt-RF','SMB','HML','RF'])
assert m12 == mf and len(m12) == 954 and m12[18] == 192801 and m12[-1] == 200512

def mom11(tab, t):
    out = []
    for c in range(len(tab[0])):
        p = 1.0
        for k in range(t - 12, t - 1):
            p *= (1.0 + tab[k][c])
        out.append(p - 1.0)
    return out

def top_order(scores):
    return sorted(range(len(scores)), key=lambda i: -scores[i])

ev_all = {0: [], 5: [], 20: []}
ev_ex = {0: [], 5: [], 20: []}
ev_h1, ev_h2 = [], []
w_seq, u_seq, v_seq = [], [], []
b_switches = 0
prev_w = None

for idx, t in enumerate(range(18, len(m12))):
    ord_prev = top_order(mom11(r12, t - 1))
    ord_curr = top_order(mom11(r12, t))
    old1 = ord_prev[0]
    new1, sec = ord_curr[0], ord_curr[1]
    if old1 == sec:
        for bp in (0, 5, 20):
            c = bp / 10000.0
            val_sw = ((1 - c)**2 / (1 + c)) * (1 + r12[t][new1])
            val_st = (1 - c) * (1 + r12[t][old1])
            diff_bp = (val_sw - val_st) * 10000.0
            ev_all[bp].append(diff_bp)
            if 5 not in (old1, new1):
                ev_ex[bp].append(diff_bp)
            if bp == 20:
                (ev_h1 if idx < 468 else ev_h2).append(diff_bp)

    mkt_hist = [[rf_tab[k][0] + rf_tab[k][3], r12[k][5]] for k in range(len(m12))]
    s_mkt = 1.0; s_bus = 1.0
    for k in range(t - 12, t - 1):
        s_mkt *= (1.0 + rf_tab[k][0] + rf_tab[k][3])
        s_bus *= (1.0 + r12[k][5])
    w = 1.0 if (s_bus - 1) > (s_mkt - 1) else (0.0 if (s_bus - 1) < (s_mkt - 1) else 0.5)
    if prev_w is not None and w != prev_w:
        b_switches += abs(w - prev_w)
    prev_w = w
    rf = rf_tab[t][3]
    u = rf_tab[t][0] # Mkt - RF
    v = r12[t][5] - rf # BusEq - RF
    w_seq.append(w); u_seq.append(u); v_seq.append(v)

print(f"Test A events: N={len(ev_all[0])} (H1={len(ev_h1)}, H2={len(ev_h2)}), exBusEq={len(ev_ex[0])}")
for bp in (0, 5, 20):
    print(f"  bp={bp}: mean={statistics.mean(ev_all[bp]):.3f}, med={statistics.median(ev_all[bp]):.3f}, exBusEq={statistics.mean(ev_ex[bp]):.3f}")
print(f"Test B: mean(w)={statistics.mean(w_seq)*100:.3f}%, full switches={b_switches} over 936m ({b_switches/78:.2f}/yr)")
d_seq = [v - u for u, v in zip(u_seq, v_seq)]
mw = statistics.mean(w_seq); md = statistics.mean(d_seq)
fixed = (mw - 0.5) * md * 1e4
timing = (statistics.mean(w*d for w, d in zip(w_seq, d_seq)) - mw * md) * 1e4
print(f"  vs 50/50={ (fixed+timing):.3f} bp/m (fixed={fixed:.3f}, timing={timing:.3f}), vs 75/25={statistics.mean((w-0.75)*d for w,d in zip(w_seq,d_seq))*1e4:.3f} bp/m")
for bp in (5, 20):
    # Monthly fee drag of dynamic switching in Test B: each switch trades 100% sell + 100% buy = 2*bp bps!
    drag_bpm = (b_switches * 2 * bp) / 936.0
    print(f"  Test B fee drag at {bp}bp one-way: -{drag_bpm:.3f} bp/m -> net vs 50/50 = {fixed+timing-drag_bpm:.3f} bp/m, net vs 75/25 = {statistics.mean((w-0.75)*d for w,d in zip(w_seq,d_seq))*1e4 - drag_bpm:.3f} bp/m")

print("\n=== PART 2: CHECK FRENCH 10-INDUSTRY ACTUAL HiTec (THE ORIGINAL PROTOCOL SPECIFICATION!) ===")
names10 = 'NoDur Durbl Manuf Enrgy HiTec Telcm Shops Hlth Utils Other'.split()
m10, r10 = load_ff('/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/38fd438d-31e7-43f9-83e5-43b405f8afc3/scratch/pr406_data/french-industry/10_Industry_Portfolios_CSV.zip', names10)
w10, u10, v10 = [], [], []
sw10 = 0; pw10 = None
for idx, t in enumerate(range(18, len(m10))):
    s_mkt = 1.0; s_hi = 1.0
    for k in range(t - 12, t - 1):
        s_mkt *= (1.0 + rf_tab[k][0] + rf_tab[k][3])
        s_hi *= (1.0 + r10[k][4])
    w = 1.0 if s_hi > s_mkt else (0.0 if s_hi < s_mkt else 0.5)
    if pw10 is not None and w != pw10: sw10 += abs(w - pw10)
    pw10 = w
    w10.append(w); u10.append(rf_tab[t][0]); v10.append(r10[t][4] - rf_tab[t][3])
d10 = [v - u for u, v in zip(u10, v10)]
print(f"10-Ind HiTec Test B: mean(w)={statistics.mean(w10)*100:.3f}%, vs 50/50={statistics.mean((w-0.5)*d for w,d in zip(w10,d10))*1e4:.3f} bp/m, vs 75/25={statistics.mean((w-0.75)*d for w,d in zip(w10,d10))*1e4:.3f} bp/m, switches={sw10}")

print("\n=== PART 3: CHECK ROUND 2/3/5 CASCADE WHEN LIVE 2022 NDXTMC IS RESTORED & CHECK BOUNDARIES ===")
db = sqlite3.connect('file:/tmp/r45_audit/market.sqlite?mode=ro&immutable=1', uri=True)
raw = runpy.run_path('/tmp/r45_audit/domestic.py')
# Check if any '半份' orders exist in [2022-08-29, 2026-09-30]
half_in_win = [x for x in raw['clocks'] if '2022-08-29' <= x[2] <= '2026-09-30' and x[4] == '半份']
print("Half-lot legs in 2022-08-29..2026-09-30:", half_in_win)
# Check boundary orders near 2022-08-29 and 2026-09-30
bound_orders = [x for x in raw['clocks'] if x[0] in ('W','R','C') and (x[2] <= '2022-09-05' and x[2] >= '2022-08-20' or x[2] >= '2026-09-15')]
print("Boundary orders near start/stop:", bound_orders)

# Check full cascade of restoring live 2022 NDXTMC on Round 3 & Round 5 numbers!
fred = {}
with open('/tmp/r45_audit/NASDAQNDXTMC.csv') as f:
    for r in csv.DictReader(f):
        if r['NASDAQNDXTMC'] not in ('', '.'):
            fred[r['observation_date']] = float(r['NASDAQNDXTMC'])
bars_ndx = dict(db.execute("select date, close from bars where code='NDXTMC' and adj='raw' and date<='2026-09-30'"))
idx_full = dict(bars_ndx)
for d, val in fred.items():
    if d < '2023-01-03':
        idx_full[d] = val
fx = dict(db.execute("select date, close from bars where adj='raw' and code='USDCNY' and close>0 and date<='2026-09-30'"))
fx_ff = raw['ffill'](fx, idx_full)
z_full = {t: p * fx_ff[t] for t, p in idx_full.items() if t in fx_ff}
levels_fix = dict(raw['levels'])
levels_fix['NDXTMC'] = raw['ffill'](z_full, raw['cal'], 10)

cal = raw['cal']; start = raw['start']; codes = raw['codes']; liq = raw['liq']; nav = raw['nav']
held = {k: None for k in codes}; picks_fix = {}
for i, d in enumerate(cal):
    scores = {}; universe = {}
    for k, fs in codes.items():
        ok = [u for u in fs if liq[u].get(d, 0) >= 2e6]
        if held[k] not in ok: held[k] = max(ok, key=lambda f: liq[f][d]) if ok else None
        if i < start: continue
        lag = 2 if k in nav else 1
        a = levels_fix[k].get(cal[i-250-lag]); b = levels_fix[k].get(cal[i-20-lag])
        if a and b:
            scores[k] = math.log(b / a)
            if held[k]: universe[k] = held[k]
    if i < start or d == '2026-09-30': continue
    cut = (scores['SPX'] + scores['NDX']) / 2
    q = [universe[k] for k in sorted(universe, key=lambda k: -scores[k]) if scores[k] > cut]
    picks_fix[d] = (q, scores, universe)

S, N = '513500', '513100'
extra = raw['extra']; chosen = raw['chosen']; calendar = raw['calendar']
paths_fix = {}; prev = {}; clocks_fix = []; switch_fix = Counter(); div_fix = []
for d in sorted(calendar):
    i = cal.index(d); q_raw, _, _ = picks_fix[d]; q = chosen(q_raw)
    w = next((f for f in q if f in (N, S)), 'P'); r = q[0] if q else 'P'
    for ph in sorted(calendar[d]):
        pw, pr, phold, pc = prev.get(ph, ('P',)*4)
        hold = phold if phold in q[:2] else r
        control = pc if extra(pc) and pc in q[:2] else r
        paths_fix[d, ph] = (w, pr, r, hold, control, '|'.join(q), '|'.join(q_raw))
        for k, old, new in zip('WRHC', (pw, pr, phold, pc), (w, r, hold, control)):
            if old == new: continue
            what = '半份' if 'P' in (old, new) else '池内' if extra(old) and extra(new) else '转出宽基' if extra(new) else '退回宽基' if extra(old) else '宽基互换'
            switch_fix[k, what] += 1
            for side, code in [('卖', old), ('买', new)]:
                if code == 'P': code = N if S in (old, new) else S
                clocks_fix.append([k, d, cal[i+1], ph, what, side, code])
        if r != control:
            div_fix.append((d, ph, pr, pc, r, control))
        prev[ph] = (w, r, hold, control)

print("Fixed switch counts:", switch_fix)
print("Fixed R!=C div count:", len(div_fix))

# Recompute Round 5 metrics with fixed NDXTMC
legs_fix = defaultdict(list)
for x, y in zip(clocks_fix[::2], clocks_fix[1::2]):
    k, d, t, ph, cat = x[:5]
    if k in ('W','R','C') and '2022-08-29' <= t <= '2026-09-30':
        legs_fix[k].append((t, ph, x[6], y[6], cat))
print("Fixed R5 window order counts (W, R, C):", [len(legs_fix[k]) for k in ('W','R','C')])
print("Fixed R5 R order breakdown:", Counter(x[4] for x in legs_fix['R']))

inv = defaultdict(lambda: ('P','P')); pairs_fix = Counter(); fund_fix = Counter()
grid = {(d, p): (v[0], v[2]) for (d, p), v in paths_fix.items()}
for d in cal[:-1]:
    for ph in prev:
        if (d, ph) in grid: inv[ph] = grid[d, ph]
        if '2022-08-29' <= d < '2026-09-30':
            w, r = inv[ph]
            fund_fix[w] += 1
            if w != r: pairs_fix[w, r] += 1
off_days_fix = sum(pairs_fix.values())
ndx_tech_days_fix = pairs_fix['513100', '159509']
print(f"Fixed R!=W sleeve-days: {off_days_fix}/3964 (was 3129), (513100,159509)={ndx_tech_days_fix} (was 1544, {ndx_tech_days_fix/off_days_fix*100:.2f}%)")
Y = F(409, 100); unit = F(9, 40) / Y / 100
q_fix = F(9, 10) * F(off_days_fix, 3964)
cost_w = 2 * 20 * unit * len(legs_fix['W'])
cost_r = 2 * 20 * unit * len(legs_fix['R'])
min_g_fix = float((cost_r - cost_w) * 2 / q_fix)
req_g_fix = float((1 + cost_r) * 2 / q_fix)
req_pair_fix = float(2 * (1 + cost_r) / (F(9, 10) * F(ndx_tech_days_fix, 3964)))
print(f"Fixed R5 @20bp: cost_R={float(cost_r):.4f} (was 0.9022), extra_cost={float(cost_r-cost_w):.4f} (was 0.4181), q={float(q_fix):.4f} (was 0.7104)")
print(f"Fixed R5 hurdles @20bp: R-W break-even g={min_g_fix:.3f} (was 1.177), Account +1pt g={req_g_fix:.3f} (was 5.355), 159509-only g={req_pair_fix:.3f} (was 10.853)")
