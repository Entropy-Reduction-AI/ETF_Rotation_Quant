"""把“短记忆”换算成钱：每 s 个交易日按过去 k 天涨幅重排，持有最强的一段，等权。
信号用到 d−lag 日收盘，d 日收盘成交。成本按换手 × 单边费率 × 2。对照：候选池等权、沪深300 全收益。"""
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb')); A = P['A']; E = pickle.load(open('outputs/v7-preflight/etf-close.pkl', 'rb'))
def run(L, k=20, skip=0, step=5, lag=0, frac=1 / 3, topn=None, cost=0.0005, start='2006-01-01', end='2026-09-30', min_n=15, offset=0):
    L = L.loc[:end]; r = L.pct_change(); lg = np.log(L); sig = (lg.shift(skip) - lg.shift(k)).shift(lag)
    days = L.index[(L.index >= start)]; i0 = L.index.get_loc(days[0])
    held = pd.Index([]); port, bench, tovr = [], [], []
    for i in range(i0, len(L)):
        d = L.index[i]
        valid = r.iloc[i].notna()
        # 当日收益：昨天收盘确定的持仓
        port_r = r.iloc[i][held].mean() if len(held) else np.nan
        bench_r = r.iloc[i][valid & sig.iloc[i - 1].notna()].mean() if i > 0 else np.nan
        c = 0.0
        if (i - i0 - offset) % step == 0:
            s = sig.iloc[i].dropna(); s = s[L.iloc[i][s.index].notna()]
            if len(s) >= min_n:
                n = topn if topn else max(1, int(len(s) * frac)); new = s.nlargest(n).index
                turn = 1.0 if len(held) == 0 else len(new.difference(held)) / len(new)
                c = turn * 2 * cost; tovr.append((d, turn)); held = new
        port.append((d, port_r, c)); bench.append((d, bench_r))
    p = pd.DataFrame(port, columns=['d', 'r', 'c']).set_index('d'); b = pd.Series(dict(bench))
    ok = p.r.notna() & b.notna(); p, b = p[ok], b[ok]
    return p.r - p.c.shift(1).fillna(0) * 0 - p.c, b, pd.Series(dict(tovr))
def stats(net, b, tv, label):
    yrs = len(net) / 243; ex = net - b
    ann = lambda x: (np.prod(1 + x) ** (1 / yrs) - 1) * 100
    nav = (1 + net).cumprod(); mdd = (nav / nav.cummax() - 1).min() * 100
    return dict(方案=label, 年化=ann(net), 池等权年化=ann(b), 超额=ann(net) - ann(b), 超额t=ex.mean() / ex.std(ddof=1) * len(ex) ** .5, 跟踪误差=ex.std(ddof=1) * 243 ** .5 * 100,
                信息比率=ex.mean() / ex.std(ddof=1) * 243 ** .5, 年换手倍=tv.sum() / yrs, 最深回撤=mdd)
def avg_offsets(L, label, **kw):
    step = kw.get('step', 5); res = [run(L, offset=o, **kw) for o in range(step if step <= 5 else 4)]
    net = pd.concat([x[0] for x in res], axis=1).mean(axis=1); b = res[0][1].reindex(net.index); tv = pd.concat([x[2] for x in res]) / len(res)
    return net, b, tv, label
pd.set_option('display.width', 250)
SPECS = [('过去20天，每周换，前三分之一，当日收盘成交', dict(k=20, step=5, lag=0)),
         ('过去20天，每周换，前三分之一，晚一天成交', dict(k=20, step=5, lag=1)),
         ('过去20天，每天换，前三分之一，当日收盘成交', dict(k=20, step=1, lag=0)),
         ('过去20天，每天换，前三分之一，晚一天成交', dict(k=20, step=1, lag=1)),
         ('过去20天，每周换，前3，晚一天成交', dict(k=20, step=5, lag=1, topn=3)),
         ('12−1，每月换，前3（v6 的选法）', dict(k=250, skip=20, step=20, lag=0, topn=3)),
         ('12−1，每月换，前三分之一', dict(k=250, skip=20, step=20, lag=0))]
OUT = {}
for title, L, periods in (('指数口径（A 股候选池）', A, [('2006-01-01', '2015-12-31'), ('2016-01-01', '2026-09-30')]), ('ETF 后复权价（29 只可交易）', E, [('2019-06-12', '2026-09-30')])):
    for a, b_ in periods:
        rows = []
        for label, kw in SPECS:
            net, b, tv, lab = avg_offsets(L, label, start=a, end=b_, **kw); rows.append(stats(net, b, tv, lab)); OUT[(title, a, label)] = (net, b)
        print(f'\n=== {title} {a[:7]} → {b_[:7]}，单边成本 0.05%'); print(pd.DataFrame(rows).round(2).to_string(index=False))
pickle.dump(OUT, open('outputs/v7-preflight/jit-port.pkl', 'wb'))
key = '过去20天，每周换，前三分之一，晚一天成交'
ex = pd.concat([OUT[('指数口径（A 股候选池）', a, key)][0] - OUT[('指数口径（A 股候选池）', a, key)][1] for a in ('2006-01-01', '2016-01-01')])
print('\n逐年超额（指数口径，每周换、前三分之一、晚一天成交，扣 0.05%）：'); print((ex.groupby(ex.index.year).sum() * 100).round(1).to_string())
print('正的年份 %d / %d' % ((ex.groupby(ex.index.year).sum() > 0).sum(), ex.index.year.nunique()))
