"""沪深300、标普、纳指的相关和波动；风险均衡权重；沪深300 对标普的 5 年滚动胜率。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import pandas as pd, numpy as np
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
m = (1+df).groupby([df.index.year, df.index.month]).prod()-1
m.index = pd.PeriodIndex([f'{y}-{mo:02d}' for y,mo in m.index], freq='M')
c, s = m['沪深300全收益'], m['标普500全收益']
n = (m['BM-同仓位'] - 0.4*c - 0.3*s)/0.3
ann=lambda r:(np.prod(1+r)**(12/len(r))-1)*100
def mdd(r):
    nav=pd.concat([pd.Series([1.0]),(1+r).cumprod().reset_index(drop=True)]); return (nav/nav.cummax()-1).min()*100
mixes={'沪深300':c,'标普500':s,'纳指100':n,'50沪深300+50标普':0.5*c+0.5*s,'50沪深300+50纳指':0.5*c+0.5*n,'30沪深300+70标普':0.3*c+0.7*s,'100美(标普纳指各半)':0.5*s+0.5*n}
for k,r in mixes.items():
    print(f"{k}: 2006-15 {ann(r['2006-01':'2015-12']):.1f} | 2016-26.9 {ann(r['2016-01':'2026-09']):.1f} | 全段 {ann(r):.1f} | 100万→{np.prod(1+r)*100:.0f}万 | 月度回撤 {mdd(r):.0f}% | 年波动 {r.std()*np.sqrt(12)*100:.0f}%")
print('月度相关 沪深300-标普 %.2f, 沪深300-纳指 %.2f, 标普-纳指 %.2f'%(c.corr(s),c.corr(n),s.corr(n)))
for a,b in [('2006-01','2015-12'),('2016-01','2026-09')]:
    print(a,b,'corr c-s %.2f'%c[a:b].corr(s[a:b]), 'vol c %.0f s %.0f n %.0f'%(c[a:b].std()*12**.5*100,s[a:b].std()*12**.5*100,n[a:b].std()*12**.5*100))
vc,vs=c.std(),(0.5*s+0.5*n).std()
print('等风险权重 A股 %.0f%% / 美股 %.0f%%'%(100*(1/vc)/(1/vc+1/vs),100*(1/vs)/(1/vc+1/vs)))
y=(1+pd.DataFrame({'c':c,'s':s,'n':n})).groupby(c.index.year).prod()-1
print('沪深300 赢标普的年数', (y.c>y.s).sum(), '/', len(y), ' 赢纳指', (y.c>y.n).sum())
# 5年滚动：沪深300 赢标普的窗口占比
nav=(1+pd.DataFrame({'c':c,'s':s,'n':n})).cumprod(); r5=nav/nav.shift(60)
print('任意5年窗口 沪深300>标普 占比 %.0f%%, >纳指 %.0f%%'%(100*(r5.c>r5.s)[60:].mean(),100*(r5.c>r5.n)[60:].mean()))
