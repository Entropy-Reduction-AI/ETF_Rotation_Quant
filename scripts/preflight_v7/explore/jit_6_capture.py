"""“刚刚好”量出来是什么样：每个候选的每一段大涨、大跌（反向 30% 算转折），看各规则
进场时离底多远、已经涨掉多少，上涨段拿到几成、下跌段挨了几成。2016-01 → 2026-09，指数口径。"""
import pickle, csv, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb')); A = P['A'].loc[:'2026-09-30']
THR = np.log(1 / 0.7)
def zigzag(s):
    l = np.log(s.values); piv = []; hi = lo = 0; d = 0
    for i in range(1, len(l)):
        if d >= 0 and l[i] > l[hi]: hi = i
        if d <= 0 and l[i] < l[lo]: lo = i
        if d == 0:
            if l[i] - l[lo] >= THR: piv.append((lo, '底')); d = 1; hi = i
            elif l[hi] - l[i] >= THR: piv.append((hi, '顶')); d = -1; lo = i
        elif d == 1 and l[hi] - l[i] >= THR: piv.append((hi, '顶')); d = -1; lo = i
        elif d == -1 and l[i] - l[lo] >= THR: piv.append((lo, '底')); d = 1; hi = i
    piv.append((hi if d == 1 else lo, '顶' if d == 1 else '底'))
    return [(s.index[i], k) for i, k in piv]
def holdings(kind, step=5, lag=1, frac=1 / 3, topn=None, min_n=15):
    lg = np.log(A); slow = (lg - lg.shift(250)).shift(lag); fast = (lg - lg.shift(20)).shift(lag); s121 = (lg.shift(20) - lg.shift(250))
    Hn = np.zeros(A.shape, bool); held = []; col = {c: j for j, c in enumerate(A.columns)}
    i0 = A.index.get_loc(A.index[A.index >= '2007-06-01'][0])
    for i in range(i0, len(A)):
        if (i - i0) % step == 0:
            if kind == 'fast': sc = fast.iloc[i].dropna()
            elif kind == 'slow': sc = s121.iloc[i].dropna()
            else:
                a, b = slow.iloc[i].dropna(), fast.iloc[i].dropna(); idx = a.index.intersection(b.index); sc = a[idx].rank() + b[idx].rank()
            sc = sc[A.iloc[i][sc.index].notna()]
            if len(sc) >= min_n: held = list(sc.nlargest(topn if topn else int(len(sc) * frac)).index)
        if i + 1 < len(A) and held: Hn[i + 1, [col[c] for c in held]] = True          # 当日收盘定，次日起持有
    return pd.DataFrame(Hn, index=A.index, columns=A.columns)
def v6_holdings():
    pos = [r for r in csv.DictReader(open('results/v6/oneshot/supplement/positions-monthly.csv')) if r['名额'] == 'A股']
    H = pd.DataFrame(False, index=A.index, columns=A.columns)
    for r, nxt in zip(pos, pos[1:] + [None]):
        d0 = A.index.searchsorted(pd.Timestamp(r['月份']), 'right'); d1 = A.index.searchsorted(pd.Timestamp(nxt['月份']), 'right') if nxt else len(A) - 1
        names = [r[f'持有{i}'] for i in range(1, 7) if r[f'持有{i}'] in A.columns]
        H.iloc[d0:d1, [A.columns.get_loc(n) for n in names]] = True   # 信号日的下一个交易日起持有，和其余规则同一口径
    return H
RULES = {'v6 实际持仓（12−1，前 3，每月）': v6_holdings(), '慢尺子 12−1，前三分之一，每月': holdings('slow', step=20, lag=0),
         '快尺子 20 天，前三分之一，每周': holdings('fast'), '两把尺子名次相加，前三分之一，每周': holdings('blend'), '两把尺子名次相加，前 3，每周': holdings('blend', topn=3)}
lr = np.log(A).diff()
def table(START, END, rules):
    legs = []
    for c in A.columns:
        s = A[c].dropna().loc[START:END]
        if len(s) < 300: continue
        p = zigzag(s)
        for (d0, k0), (d1, k1) in zip(p[:-1], p[1:]):
            legs.append((c, d0, d1, '涨' if k0 == '底' else '跌', np.log(s[d1] / s[d0])))
    L = pd.DataFrame(legs, columns=['c', 'd0', 'd1', 'dir', 'M'])
    print('\n=== %s → %s：候选 %d 个，上涨段 %d 段（中位 %+.0f%%），下跌段 %d 段（中位 %+.0f%%）' % (START[:7], END[:7], L.c.nunique(), (L.dir == '涨').sum(), 100 * np.expm1(L[L.dir == '涨'].M.median()), (L.dir == '跌').sum(), 100 * np.expm1(L[L.dir == '跌'].M.median())))
    rows = []
    for name in rules:
        H = RULES[name]; h = H.loc[START:END]; frac = h.values.sum() / A.loc[START:END].notna().values.sum()
        up_cap = dn_cap = 0.0; delay, gone, never = [], [], 0
        for c, d0, d1, dr, M in legs:
            seg = lr[c].loc[d0:d1].iloc[1:]; hh = H[c].loc[seg.index]; got = (seg * hh).sum()
            if dr == '涨':
                up_cap += got
                if hh.any():
                    first = hh.idxmax(); delay.append(len(seg.loc[:first])); gone.append(seg.loc[:first].iloc[:-1].sum() / M)
                else: never += 1
            else: dn_cap += got
        up_tot = L[L.dir == '涨'].M.sum(); dn_tot = L[L.dir == '跌'].M.sum(); nu = (L.dir == '涨').sum()
        rows.append({'规则': name, '平均持有比例%': round(frac * 100), '上涨段拿到%': round(100 * up_cap / up_tot), '下跌段挨了%': round(100 * dn_cap / dn_tot),
                     '上涨/下跌 比': round((up_cap / up_tot) / (dn_cap / dn_tot), 2), '进场距底（交易日中位）': int(np.median(delay)), '进场时这段已涨掉%（中位）': round(100 * np.median(gone)),
                     '整段没碰过的上涨段%': round(100 * never / nu)})
    pd.set_option('display.width', 250); print(pd.DataFrame(rows).to_string(index=False))
table('2016-01-01', '2026-09-30', list(RULES))
table('2008-06-01', '2015-12-31', [r for r in RULES if not r.startswith('v6')])
# 点名的几段
names = {'theme-中证酒': ('2018-10-30', '2021-02-10'), 'theme-中证半导体材料设备主题': ('2019-01-03', '2020-07-13'), 'theme-中证新能源汽车': ('2020-03-23', '2021-11-29'),
         'theme-中证光伏产业': ('2019-04-22', '2021-08-30'), 'theme-中证创新药产业': ('2019-04-22', '2020-08-05'), 'theme-中证全指半导体产品与设备': ('2024-02-05', '2026-06-30')}
print('\n点名的几段上涨，各规则持有期间拿到的涨幅（这一段指数涨幅 → 各规则持有日的累计涨幅）')
for c, (a, b) in names.items():
    seg = lr[c].loc[a:b].iloc[1:]
    print(c.replace('theme-', ''), f'{a} → {b} 指数 {100 * np.expm1(seg.sum()):+.0f}%：' + '；'.join(f"{n.split('，')[0][:8]} {100 * np.expm1((seg * H[c].loc[seg.index]).sum()):+.0f}%（持有 {100 * H[c].loc[seg.index].mean():.0f}% 的日子）" for n, H in RULES.items()))

print('\n点名的几段：换 5 个起始日（周一到周五换仓），“两把尺子、前三分之一、每周”持有期间拿到的涨幅范围')
def holdings_off(kind, off, step=5, lag=1, frac=1 / 3, min_n=15):
    lg = np.log(A); slow = (lg - lg.shift(250)).shift(lag); fast = (lg - lg.shift(20)).shift(lag)
    Hn = np.zeros(A.shape, bool); held = []; col = {c: j for j, c in enumerate(A.columns)}; i0 = A.index.get_loc(A.index[A.index >= '2007-06-01'][0]) + off
    for i in range(i0, len(A)):
        if (i - i0) % step == 0:
            a, b = slow.iloc[i].dropna(), fast.iloc[i].dropna(); idx = a.index.intersection(b.index); sc = (a[idx].rank() + b[idx].rank()) if kind == 'blend' else b
            sc = sc[A.iloc[i][sc.index].notna()]
            if len(sc) >= min_n: held = list(sc.nlargest(int(len(sc) * frac)).index)
        if i + 1 < len(A) and held: Hn[i + 1, [col[c] for c in held]] = True
    return pd.DataFrame(Hn, index=A.index, columns=A.columns)
HB = [holdings_off('blend', o) for o in range(5)]; HF = [holdings_off('fast', o) for o in range(5)]; V6 = RULES['v6 实际持仓（12−1，前 3，每月）']
for c, (a, b) in names.items():
    seg = lr[c].loc[a:b].iloc[1:]; g = lambda H: 100 * np.expm1((seg * H[c].loc[seg.index]).sum())
    gb = [g(H) for H in HB]; gf = [g(H) for H in HF]
    print(f"{c.replace('theme-', '')} {a} → {b}：指数 {100 * np.expm1(seg.sum()):+.0f}%；v6 {g(V6):+.0f}%；两把尺子 {min(gb):+.0f}% 到 {max(gb):+.0f}%（均 {np.mean(gb):+.0f}%）；快尺子 {min(gf):+.0f}% 到 {max(gf):+.0f}%（均 {np.mean(gf):+.0f}%）")
