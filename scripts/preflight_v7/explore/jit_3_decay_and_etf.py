"""A 股“短记忆”这一条站不站得住：衰减曲线、晚一天成交、换成 ETF 价格、去掉大盘成分、逐年。"""
import pickle, sqlite3, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P = pickle.load(open('outputs/v7-preflight/panels.pkl', 'rb')); A = P['A']
con = sqlite3.connect('data/market.sqlite')
u = pd.read_csv('data/universe.csv', dtype=str).fillna('')
etf_codes = [c for c, l, q, t in zip(u.execution_fund_code, u.line, u.qdii_or_lof, u.theme) if c and not q and t not in ('黄金', '国债', '现金', '原油')]
f = pd.read_sql_query("select code, date, close from v4_series where kind='backward' and date<='2026-09-30' and code in (%s)" % ','.join("'%s'" % c for c in etf_codes), con)
E = f.pivot(index='date', columns='code', values='close'); E.index = pd.to_datetime(E.index); E = E.reindex(A.index).ffill(limit=3)
print('ETF 池：%d 只；满 15 只的第一天 %s' % (E.shape[1], E.index[(E.notna().sum(axis=1) >= 15).values][0].date()))
pickle.dump(E, open('outputs/v7-preflight/etf-close.pkl', 'wb'))

def seg_stats(L, k, segs, start, end, min_n=15, resid=False, step=5):
    """信号：过去 k 天涨幅。未来分段 (a,b]：第 a+1 到第 b 天。返回每段前三分之一的超额（折成年化 %）、t、IC。"""
    L = L.loc[:end]; lg = np.log(L); r = lg.diff()
    if resid:   # 去掉大盘成分：每个候选对池等权日收益的滚动 250 天贝塔
        mkt = r.mean(axis=1); var = mkt.rolling(250).var()
        beta = r.apply(lambda s: s.rolling(250).cov(mkt)) .div(var, axis=0).shift(1)
        r = r - beta.mul(mkt, axis=0)
    cum = r.cumsum(); sig = cum - cum.shift(k); out = []
    for a, b in segs:
        fwd = cum.shift(-b) - cum.shift(-a)
        pos = [i for i in np.arange(260, len(L) - b, step) if start <= str(L.index[i].date()) <= end]
        top, ic = [], []
        for i in pos:
            s, y = sig.iloc[i], fwd.iloc[i]; ok = s.notna() & y.notna()
            if ok.sum() < min_n: continue
            s, y = s[ok], y[ok]; n = len(s); t = n // 3; order = s.sort_values(ascending=False).index
            top.append(y[order[:t]].mean() - y.mean()); ic.append(np.corrcoef(s.rank(), y.rank())[0, 1])
        top, ic = np.array(top), np.array(ic); m = max(1, int(np.ceil((b - a) / step)))   # 重叠时按不重叠的期数算 t
        neff = len(top) / m
        out.append(dict(段=f'第{a + 1}–{b}天', 期数=len(top), 前三分之一年化超额=top.mean() / (b - a) * 243 * 100, t=top.mean() / top.std(ddof=1) * neff ** .5, IC=ic.mean(), IC_t=ic.mean() / ic.std(ddof=1) * neff ** .5))
    return pd.DataFrame(out)
SEGS = [(0, 1), (1, 5), (5, 10), (10, 20), (20, 40), (40, 60)]
fmt = lambda d: d.to_string(index=False, float_format=lambda x: f'{x:+.2f}' if abs(x) < 1 else f'{x:+.1f}')
print('\n=== 1. 衰减曲线：过去 20 天最强的三分之一，之后各段每天的超额（折成年化）。指数口径')
for a, b in (('2006-01-01', '2015-12-31'), ('2016-01-01', '2026-09-30'), ('2006-01-01', '2026-09-30')):
    print(f'--- A 股池 {a[:4]}–{b[:4]}'); print(fmt(seg_stats(A, 20, SEGS, a, b)))
print('--- 美股池 2006–2026'); print(fmt(seg_stats(P['US'], 20, SEGS, '2006-01-01', '2026-09-30', min_n=10)))
print('\n=== 2. 去掉大盘成分后（每个候选减去自己的贝塔 × 池等权）'); print(fmt(seg_stats(A, 20, SEGS, '2006-01-01', '2026-09-30', resid=True)))
print('\n=== 3. 换成 ETF 后复权收盘价（可以成交的价格），满 15 只起')
print(fmt(seg_stats(E, 20, SEGS, '2016-01-01', '2026-09-30')))
print('--- 同一段时间、指数口径（对照）'); print(fmt(seg_stats(A, 20, SEGS, str(E.index[(E.notna().sum(axis=1) >= 15).values][0].date()), '2026-09-30')))
print('\n=== 4. 尺子换成 10 天、40 天、60 天（A 股池 2006–2026，指数口径）')
for k in (10, 40, 60): print(f'--- 过去 {k} 天'); print(fmt(seg_stats(A, k, SEGS[:4], '2006-01-01', '2026-09-30')))
