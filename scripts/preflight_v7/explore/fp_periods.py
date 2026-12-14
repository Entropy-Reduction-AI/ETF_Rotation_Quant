"""各条线分段年化和最大回撤，和正式报告的口径核对。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import pandas as pd, numpy as np
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
cols = ['v6','K2A','A1','A2','现行配置','BM-主','BM-同仓位','不设防守','沪深300全收益','标普500全收益']
def ann(r):
    n = (r.index[-1]-r.index[0]).days/365.25
    return (np.prod(1+r)**(1/n)-1)*100
def mdd(r):
    nav=(1+r).cumprod(); return ((nav/nav.cummax())-1).min()*100
wins = {'2006-10':('2006-01-01','2010-12-31'),'2011-15':('2011-01-01','2015-12-31'),'2006-15':('2006-01-01','2015-12-31'),'2016-2026.9':('2016-01-01','2026-09-30'),'全段':('2006-01-01','2026-09-30')}
out = pd.DataFrame({k:{c:ann(df.loc[a:b,c]) for c in cols} for k,(a,b) in wins.items()})
print(out.round(1).to_string())
print('MDD full'); print({c:round(mdd(df[c]),1) for c in cols})
print('MDD exam'); print({c:round(mdd(df.loc['2016':,c]),1) for c in cols})
# tracking error, monthly
m = (1+df).resample('ME').prod()-1
for a,b in [('v6','BM-同仓位'),('v6','BM-主'),('不设防守','BM-同仓位'),('v6','标普500全收益'),('BM-同仓位','标普500全收益'),('BM-主','标普500全收益'),('K2A','BM-同仓位')]:
    for nm,(s,e) in {'exam':('2016-01-01','2026-09-30'),'full':('2006-01-01','2026-09-30')}.items():
        d = (m.loc[s:e,a]-m.loc[s:e,b])
        te = d.std()*np.sqrt(12)*100; mu=d.mean()*12*100
        t = d.mean()/d.std()*np.sqrt(len(d))
        print(f'{a} - {b} [{nm}]: mean {mu:+.2f}/yr TE {te:.1f} t {t:+.2f} n={len(d)}; years for t=2 at alpha 1.2: {(2*te/1.2)**2:.0f}, at 2.5: {(2*te/2.5)**2:.0f}, at 3.6: {(2*te/3.6)**2:.0f}')
# rolling 10y: SPX vs CSI300 vs BM同仓位
nav = (1+df[cols]).cumprod()
import itertools
r10 = (nav.shift(-2430)/nav)**(1/10)-1  # approx 10y trading days
r10 = r10.dropna()
print('rolling 10y starts', r10.index[0], r10.index[-1], len(r10))
print((r10*100).describe().loc[['min','50%','max']].round(1).to_string())
print('share of 10y windows SPX > BM-同仓位:', (r10['标普500全收益']>r10['BM-同仓位']).mean().round(2), ' SPX > 现行配置:', (r10['标普500全收益']>r10['现行配置']).mean().round(2), ' SPX>K2A', (r10['标普500全收益']>r10['K2A']).mean().round(2))
# yearly
y = (1+df[cols]).resample('YE').prod()-1
print((y*100).round(1).to_string())
