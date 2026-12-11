"""2006–2021 每个起点持有到 2026-09 的年化：全拿美股、K2A、v6、沪深300。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import pandas as pd, numpy as np
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
m = (1+df).groupby([df.index.year, df.index.month]).prod()-1
m.index = pd.PeriodIndex([f'{y}-{mo:02d}' for y,mo in m.index], freq='M')
c, s = m['沪深300全收益'], m['标普500全收益']
n = (m['BM-同仓位'] - 0.4*c - 0.3*s)/0.3
X={'沪深300':c,'标普500':s,'纳指100':n,'全美股(标普纳指各半)':0.5*s+0.5*n,'对半分不防(50/25/25)':m['BM-主']/3+2*m['BM-同仓位']/3,'K2A':m['K2A'],'v6':m['v6'],'现行配置':m['现行配置']}
ann=lambda r:(np.prod(1+r)**(12/len(r))-1)*100
def mdd(r):
    nav=pd.concat([pd.Series([1.0]),(1+r).cumprod().reset_index(drop=True)]); return (nav/nav.cummax()-1).min()*100
for start in ['2006-01','2008-01','2009-01','2011-01','2016-01']:
    print('起点',start, ' | '.join(f"{k} {ann(r[start:]):.1f}%/{mdd(r[start:]):.0f}%" for k,r in X.items()))
# 逐年起点：每年年初买入持有到2026-09，谁赢
rows=[]
for y in range(2006,2022):
    st=f'{y}-01'; rows.append({'起点':y, **{k:round(ann(r[st:]),1) for k,r in X.items()}})
print(pd.DataFrame(rows).set_index('起点').to_string())
