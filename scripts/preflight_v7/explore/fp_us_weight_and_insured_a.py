"""从 K2A 月度结果反推“上保险的沪深300”这一腿；美股比例 × 上不上保险；再平衡收益。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import pandas as pd, numpy as np
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
m = (1+df).groupby([df.index.year, df.index.month]).prod()-1
m.index = pd.PeriodIndex([f'{y}-{mo:02d}' for y,mo in m.index], freq='M')
c, s = m['沪深300全收益'], m['标普500全收益']
n = (m['BM-同仓位'] - 0.4*c - 0.3*s)/0.3
us = 0.5*s+0.5*n
a_ins = 2*m['K2A'] - us          # 上保险的沪深300（按 K2A 月度结果反推）
d = a_ins - c
on = d.abs() < 0.004
print('在场月份占比 %.0f%%, 这些月份里 反推A股腿-沪深300全收益 的中位数 %.4f 均值 %.4f'%(100*on.mean(), d[on].median(), d[on].mean()))
ann=lambda r:(np.prod(1+r)**(12/len(r))-1)*100
def mdd(r):
    nav=pd.concat([pd.Series([1.0]),(1+r).cumprod().reset_index(drop=True)]); return (nav/nav.cummax()-1).min()*100
print('--- A股这一腿单看')
for nm,r in {'沪深300':c,'上保险的沪深300':a_ins}.items():
    print(nm, ' | '.join(f"{st}起 {ann(r[st:]):.1f}%" for st in ['2006-01','2008-01','2009-01','2016-01']), f"| 最深回撤 {mdd(r):.0f}% | 年波动 {r.std()*12**.5*100:.0f}% | 100万→{np.prod(1+r)*100:.0f}万")
y=(1+pd.DataFrame({'沪深300':c,'上保险':a_ins,'美股各半':us})).groupby(c.index.year).prod()-1
print((y*100).round(0).T.to_string())
print('--- 美股比例 × A股上不上保险')
rows=[]
for x in [0.3,0.5,0.6,0.7,0.85,1.0]:
    for nm,a in [('上保险',a_ins),('不防',c)]:
        r = x*us+(1-x)*a
        rows.append({'美股':f'{int(x*100)}%','A股':nm,'2006起':ann(r),'2008起':ann(r['2008-01':]),'2009起':ann(r['2009-01':]),'2016起':ann(r['2016-01':]),'最深回撤':mdd(r),'100万最低剩':100*(1+mdd(r)/100),'20年100万→':np.prod(1+r)*100})
print(pd.DataFrame(rows).round(1).to_string(index=False))
# 再平衡收益：70/30 上保险 vs 买入不动
x=0.7
navu=(1+us).cumprod(); nava=(1+a_ins).cumprod(); bh=x*navu+(1-x)*nava
print('70/30 每月再平衡 100万→%.0f万; 买入后不动 →%.0f万'%(np.prod(1+x*us+(1-x)*a_ins)*100, bh.iloc[-1]*100))
navc=(1+c).cumprod(); bh2=x*navu+(1-x)*navc
print('70/30 不防 每月再平衡 →%.0f万; 买入后不动 →%.0f万'%(np.prod(1+x*us+(1-x)*c)*100, bh2.iloc[-1]*100))
# 假如A股三成做到比沪深300每年多k点（不防）对组合的影响
for k in (0.5,2,5,10):
    r = 0.7*us+0.3*(c+k/1200)
    print(f'A股三成每年比沪深300多{k}点: 2016起 {ann(r["2016-01":]):.1f}% (全美股 {ann(us["2016-01":]):.1f}%)')
