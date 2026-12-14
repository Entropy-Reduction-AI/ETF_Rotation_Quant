"""慢尺子定方向、快尺子定还在不在：两把尺子的名次等权相加（不拟合权重），每周换，前三分之一，晚一天成交。"""
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb')); A = P['A']; E = pickle.load(open('outputs/v7-preflight/etf-close.pkl', 'rb'))
OUT = pickle.load(open('outputs/v7-preflight/jit-port.pkl', 'rb'))
def run_blend(L, step=5, lag=1, frac=1 / 3, topn=None, cost=0.0005, start='2006-01-01', end='2026-09-30', min_n=15, offset=0, slow=250, fast=20):
    L = L.loc[:end]; r = L.pct_change(); lg = np.log(L)
    s_slow = (lg - lg.shift(slow)).shift(lag); s_fast = (lg - lg.shift(fast)).shift(lag)
    i0 = L.index.get_loc(L.index[L.index >= start][0]); held = pd.Index([]); rows = []; tv = []
    for i in range(i0, len(L)):
        port_r = r.iloc[i][held].mean() if len(held) else np.nan
        both = s_slow.iloc[i - 1].notna() & s_fast.iloc[i - 1].notna() & r.iloc[i].notna()
        bench_r = r.iloc[i][both].mean(); c = 0.0
        if (i - i0 - offset) % step == 0:
            a, b = s_slow.iloc[i].dropna(), s_fast.iloc[i].dropna(); idx = a.index.intersection(b.index); idx = idx[L.iloc[i][idx].notna()]
            if len(idx) >= min_n:
                score = a[idx].rank() + b[idx].rank(); n = topn if topn else max(1, int(len(idx) * frac)); new = score.nlargest(n).index
                turn = 1.0 if len(held) == 0 else len(new.difference(held)) / len(new); c = turn * 2 * cost; tv.append(turn); held = new
        rows.append((L.index[i], port_r, c, bench_r))
    d = pd.DataFrame(rows, columns=['d', 'r', 'c', 'b']).set_index('d').dropna(subset=['r', 'b'])
    return d.r - d.c, d.b, np.sum(tv)
def stats(net, b, tvsum, label):
    yrs = len(net) / 243; ex = net - b; ann = lambda x: (np.prod(1 + x) ** (1 / yrs) - 1) * 100
    nav = (1 + net).cumprod()
    return dict(方案=label, 年化=ann(net), 池等权年化=ann(b), 超额=ann(net) - ann(b), 超额t=ex.mean() / ex.std(ddof=1) * len(ex) ** .5, 跟踪误差=ex.std(ddof=1) * 243 ** .5 * 100,
                信息比率=ex.mean() / ex.std(ddof=1) * 243 ** .5, 年换手倍=tvsum / yrs, 最深回撤=(nav / nav.cummax() - 1).min() * 100)
def avg(L, **kw):
    res = [run_blend(L, offset=o, **kw) for o in range(5)]
    net = pd.concat([x[0] for x in res], axis=1).mean(axis=1); return net, res[0][1].reindex(net.index), np.mean([x[2] for x in res])
pd.set_option('display.width', 250); keep = {}
for title, L, periods in (('指数口径', A, [('2006-01-01', '2015-12-31'), ('2016-01-01', '2026-09-30')]), ('ETF 后复权价', E, [('2019-06-12', '2026-09-30')])):
    for a, b_ in periods:
        rows = []
        for label, kw in (('两把尺子名次相加，每周换，前三分之一，晚一天', {}), ('同上，前 3', dict(topn=3)), ('同上，单边成本 0.2%', dict(cost=0.002))):
            net, b, tv = avg(L, start=a, end=b_, **kw); rows.append(stats(net, b, tv, label)); keep[(title, a, label)] = (net, b)
        print(f'\n=== {title} {a[:7]} → {b_[:7]}'); print(pd.DataFrame(rows).round(2).to_string(index=False))
pickle.dump(keep, open('outputs/v7-preflight/jit-port2.pkl', 'wb'))
# 两把尺子各自的超额相关
for a in ('2006-01-01', '2016-01-01'):
    f = OUT[('指数口径（A 股候选池）', a, '过去20天，每周换，前三分之一，晚一天成交')]; s = OUT[('指数口径（A 股候选池）', a, '12−1，每月换，前三分之一')]
    ef, es = (f[0] - f[1]), (s[0] - s[1]); j = pd.concat([ef, es], axis=1).dropna()
    m = (1 + j).groupby([j.index.year, j.index.month]).prod() - 1
    print(f'{a[:4]} 起：快尺子和慢尺子的月度超额相关 {m.corr().iloc[0, 1]:.2f}')
k = '两把尺子名次相加，每周换，前三分之一，晚一天'
ex = pd.concat([keep[('指数口径', a, k)][0] - keep[('指数口径', a, k)][1] for a in ('2006-01-01', '2016-01-01')])
yy = ex.groupby(ex.index.year).sum() * 100; print('逐年超额：', yy.round(1).to_dict()); print('正的年份 %d / %d；全段 t = %.2f' % ((yy > 0).sum(), len(yy), ex.mean() / ex.std(ddof=1) * len(ex) ** .5))
net = pd.concat([keep[('指数口径', a, k)][0] for a in ('2006-01-01', '2016-01-01')]); b = pd.concat([keep[('指数口径', a, k)][1] for a in ('2006-01-01', '2016-01-01')])
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date'); c300 = df['沪深300全收益'].reindex(net.index)
for a_, b_ in (('2008', '2015'), ('2016', '2026')):
    n_, p_, c_ = net[a_:b_], b[a_:b_], c300[a_:b_]; y = len(n_) / 243; g = lambda x: (np.prod(1 + x) ** (1 / y) - 1) * 100
    print(f'{a_}–{b_}：这套 {g(n_):.1f}%，池等权 {g(p_):.1f}%，沪深300 全收益 {g(c_):.1f}%')
