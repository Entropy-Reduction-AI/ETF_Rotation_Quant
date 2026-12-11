"""信息住在名次表的哪一段：按名次分组看未来超额（对候选池等权平均，年化 %）。"""
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb'))
def buckets(L, k, skip, h, start, end, min_n=15):
    L = L.loc[:end]; lg = np.log(L); fwd = lg.shift(-h) - lg; sig = lg.shift(skip) - lg.shift(k)
    pos = [i for i in np.arange(260, len(L) - h, h) if start <= str(L.index[i].date()) <= end]
    out = {g: [] for g in ('前3', '第4–8', '前三分之一', '中间三分之一', '后三分之一', '后3')}
    for i in pos:
        s, f = sig.iloc[i], fwd.iloc[i]; ok = s.notna() & f.notna()
        if ok.sum() < min_n: continue
        s, f = s[ok].sort_values(ascending=False), f[ok]; f = np.expm1(f) - np.expm1(f).mean(); n = len(s); t = n // 3
        idx = s.index
        out['前3'].append(f[idx[:3]].mean()); out['第4–8'].append(f[idx[3:8]].mean()); out['前三分之一'].append(f[idx[:t]].mean())
        out['中间三分之一'].append(f[idx[t:n - t]].mean()); out['后三分之一'].append(f[idx[n - t:]].mean()); out['后3'].append(f[idx[-3:]].mean())
    return {g: (np.mean(v) * 243 / h * 100, np.mean(v) / np.std(v, ddof=1) * len(v) ** .5) for g, v in out.items()}, len(out['前3'])
for title, L in (('A 股候选池', P['A']), ('美股候选池', P['US'])):
    print('\n=====', title, '：各名次段未来超额（年化 %，括号里是 t）')
    for nm, k, skip, h in (('12−1 → 下个月', 250, 20, 20), ('12 月 → 下个月', 250, 0, 20), ('6 月 → 下个月', 120, 0, 20), ('3 月 → 下个月', 60, 0, 20), ('1 月 → 下一周', 20, 0, 5), ('2 周 → 下一周', 10, 0, 5), ('1 月 → 下个月', 20, 0, 20)):
        for a, b in (('2006-01-01', '2015-12-31'), ('2016-01-01', '2026-09-30'), ('2006-01-01', '2026-09-30')):
            r, n = buckets(L, k, skip, h, a, b, 15 if title.startswith('A') else 10)
            print(f'{nm:14s} {a[:4]}–{b[:4]} n={n:4d}  ' + '  '.join(f'{g} {v[0]:+5.1f}({v[1]:+.1f})' for g, v in r.items()))
