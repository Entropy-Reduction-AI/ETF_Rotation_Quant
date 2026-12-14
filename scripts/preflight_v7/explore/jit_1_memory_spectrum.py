"""Owner 2026-12-07：先从机制出发，数据只用来呈现。量 A 股候选池的“记忆谱”：
过去 k 天的涨幅，对未来 h 天涨幅的名次相关（rank IC），k 从 1 周到 12 个月。
哪一档 IC 最高，信息就住在哪一档；尺子应该配这一档。美股候选池作对照。
不挑规则：k、h 的网格事先写死，全部列出。
"""
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb'))
KS = [('1周', 5, 0), ('2周', 10, 0), ('1月', 20, 0), ('2月', 40, 0), ('3月', 60, 0), ('6月', 120, 0), ('12月', 250, 0), ('6−1', 120, 20), ('12−1', 250, 20)]
HS = [5, 20, 60]
def spectrum(L, start, end, hs=HS, min_n=8):
    L = L.loc[:end]; lg = np.log(L); rows = []
    for h in hs:
        fwd = lg.shift(-h) - lg
        pos = np.arange(260, len(L) - h, h)
        pos = [i for i in pos if start <= str(L.index[i].date()) <= end]
        for name, k, skip in KS:
            sig = lg.shift(skip) - lg.shift(k)
            ics, spreads = [], []
            for i in pos:
                s, f = sig.iloc[i], fwd.iloc[i]; ok = s.notna() & f.notna()
                if ok.sum() < min_n: continue
                s, f = s[ok], f[ok]
                ics.append(np.corrcoef(s.rank(), f.rank())[0, 1])
                top = s.nlargest(3).index
                spreads.append(f[top].mean() - f.mean())
            ics, spreads = np.array(ics), np.array(spreads); n = len(ics)
            rows.append(dict(未来=h, 尺子=name, 期数=n, IC=ics.mean(), IC_t=ics.mean() / ics.std(ddof=1) * n ** .5, 胜率=(ics > 0).mean(),
                             前3年化超额=spreads.mean() * 243 / h * 100, 前3_t=spreads.mean() / spreads.std(ddof=1) * n ** .5))
    return pd.DataFrame(rows)
def show(title, L, periods):
    print('\n=====', title)
    for a, b in periods:
        S = spectrum(L, a, b)
        for col, fmt in (('IC', '{:+.3f}'), ('IC_t', '{:+.1f}'), ('前3年化超额', '{:+.1f}'), ('前3_t', '{:+.1f}')):
            piv = S.pivot(index='尺子', columns='未来', values=col).loc[[k[0] for k in KS]]
            print(f'--- {a[:4]}–{b[:4]}  {col}（列 = 未来持有几天；期数 {dict(S.groupby("未来").期数.first())}）')
            print(piv.to_string(float_format=lambda x: fmt.format(x)))
PER = [('2006-01-01', '2015-12-31'), ('2016-01-01', '2026-09-30'), ('2006-01-01', '2026-09-30')]
show('A 股候选池（39 个：宽基、一级行业、主题；主题按发布日截断）', P['A'], PER)
show('美股候选池（15 个，人民币）', P['US'], PER)
