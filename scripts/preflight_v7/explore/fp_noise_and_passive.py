"""从同仓位基准反解纳指100；几种不动的组合；任意连续 10 年；一次十年检验能分辨多大的超额。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import pandas as pd, numpy as np
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
# convention check
ex = df.loc['2016-01-01':'2026-09-30']
for c in ['v6','BM-同仓位','标普500全收益','沪深300全收益','K2A']:
    g = np.prod(1+ex[c]); n=len(ex)
    cal = (ex.index[-1]-pd.Timestamp('2015-12-31')).days/365.25
    print(c, 'x%.3f'%g, 'ann252 %.2f'%((g**(252/n)-1)*100), 'calendar %.2f'%((g**(1/cal)-1)*100), 'days',n, 'days/yr %.1f'%(n/cal))
m = (1+df).groupby([df.index.year, df.index.month]).prod()-1
m.index = pd.PeriodIndex([f'{y}-{mo:02d}' for y,mo in m.index], freq='M')
c, s = m['沪深300全收益'], m['标普500全收益']
n1 = (m['BM-同仓位'] - 0.4*c - 0.3*s)/0.3
n2 = (m['BM-主'] - 0.7*c - 0.15*s)/0.15
print('NDX derived two ways: max abs diff', (n1-n2).abs().max(), 'corr', n1.corr(n2))
m['纳指100(推)'] = n1
m['被动50/25/25'] = m['BM-主']/3 + 2*m['BM-同仓位']/3
m['被动100美(各半)'] = 0.5*n1+0.5*s
def ann(r): return (np.prod(1+r)**(12/len(r))-1)*100
def mdd(r):
    nav=(1+r).cumprod(); nav=pd.concat([pd.Series([1.0]),nav.reset_index(drop=True)]); return (nav/nav.cummax()-1).min()*100
wins = {'2006-10':('2006-01','2010-12'),'2011-15':('2011-01','2015-12'),'2006-15':('2006-01','2015-12'),'2016-26.9':('2016-01','2026-09'),'全段':('2006-01','2026-09')}
cols = ['沪深300全收益','标普500全收益','纳指100(推)','被动100美(各半)','BM-主','被动50/25/25','BM-同仓位','K2A','v6','现行配置','A2']
print(pd.DataFrame({k:{x:ann(m.loc[a:b,x]) for x in cols} for k,(a,b) in wins.items()}).round(1).to_string())
print('月度口径最大回撤')
print(pd.DataFrame({k:{x:mdd(m.loc[a:b,x]) for x in cols} for k,(a,b) in wins.items()}).round(1).to_string())
# K2A vs passive 50/50
for k,(a,b) in wins.items():
    d = m.loc[a:b,'K2A']-m.loc[a:b,'被动50/25/25']
    print(k, 'K2A-被动50/50: %.2f/yr'%(ann(m.loc[a:b,'K2A'])-ann(m.loc[a:b,'被动50/25/25'])), 'TE %.1f'%(d.std()*np.sqrt(12)*100))
# noise of a decade
d = (m.loc['2016-01':'2026-09','v6']-m.loc['2016-01':'2026-09','BM-同仓位'])
te = d.std()*np.sqrt(12)*100; yrs=len(d)/12
print('TE',te,'SE of annual excess over exam', te/np.sqrt(yrs))
from math import erf, sqrt
Phi=lambda x:0.5*(1+erf(x/sqrt(2)))
se=te/np.sqrt(yrs)
print('P(excess>=0 | true 1.2)=',Phi(1.2/se),' P(<=-2.5|true 1.2)=',Phi((-2.5-1.2)/se), 'P(>=0|true 0)=0.5')
# expected max of N trials luck
import numpy as np
rng=np.random.default_rng(0)
for N in (10,100,115):
    print(N, 'expected best-by-luck excess/yr over 10.75y:', (rng.standard_normal((20000,N)).max(axis=1).mean()*se).round(1))
# worst 5y and 10y for SPX and NDX CNY (monthly)
for x in ['标普500全收益','纳指100(推)','沪深300全收益','被动50/25/25','K2A']:
    nav=(1+m[x]).cumprod()
    r5=(nav/nav.shift(60))**(1/5)-1; r10=(nav/nav.shift(120))**(1/10)-1
    print(x,'worst5y %.1f best5y %.1f | worst10y %.1f best10y %.1f'%(r5.min()*100,r5.max()*100,r10.min()*100,r10.max()*100))
print('--- 100万变成(万), 全段 / 2006-15 / 检验段')
for x in cols:
    f=lambda a,b: np.prod(1+m.loc[a:b,x])*100
    print(x, round(f('2006-01','2026-09')), round(f('2006-01','2015-12')), round(f('2016-01','2026-09')))
# years where K2A differs most from passive
y = (1+m[['K2A','被动50/25/25','标普500全收益','纳指100(推)','沪深300全收益']]).groupby(m.index.year).prod()-1
print((y*100).round(1).to_string())
# sub-period of SPX CNY 2000s not available; fx
