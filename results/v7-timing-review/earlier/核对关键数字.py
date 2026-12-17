"""Use only the small output ledgers in the ZIP. No dependencies, network or market DB required."""
import csv,itertools,math
from datetime import date
from pathlib import Path
root=Path(__file__).resolve().parent/'out'
def rows(f):
 with (root/(f+'.csv')).open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def check(v,y):assert abs(float(y)-v)<1e-7,(v,y)
c=rows('capacity')
for a in ['2013-05-15','2023-08-08']:
 print('Start',a)
 for fund in ['513100','159509','501225']:
  src='X' if fund=='513100' else 'own'
  metrics={}
  for r in c:
   if r['产品']==fund and r['起日']==a and r['信号源']==src:
    days=(date(2026,9,30)-date.fromisoformat(a)).days
    val=((float(r['终值万'])/100)**(365.2425/days)-1)*100
    check(val,r['年化'])
    metrics[int(r['参与率百分比']),int(r['单边bp']),r['规则']]=val
  dif=[metrics[p,f,'D']-metrics[p,f,'A'] for p in [1,5,10] for f in [5,20]]
  if a=='2023-08-08':assert max(dif)<0
  print(fund,'A B C D',*(round(metrics[5,5,i],3) for i in 'ABCD'),'D-A range (pp)',round(min(dif),3),round(max(dif),3))
for r in rows('prem'):
 check((1+float(r['净值累计涨幅'])/100)*(1+float(r['终点表观溢价'])/100)/(1+float(r['起点表观溢价'])/100),1+float(r['场价收盘累计涨幅'])/100)
for s in ['513100','159509','501225']:
 weak=[r for r in rows('weak') if r['价格信号']=='X' and r['资产']==s]
 upper={r['空仓掩码']:float(r['比单持多百分比']) for r in rows('upper') if r['资产']==s and r['价格信号']=='X' and r['口径']=='open'}
 assert len(weak)==3 and len(upper)==8
 for mask in upper:
  # Independent monthly chain. Only one purchase and one sale for adjacent cash months.
  n=int(mask[0]=='1')+int(mask[0:2]=='01')+int(mask[2]=='1')
  gain=math.prod(1+float(r['开盘涨幅'])/100 for r,bit in zip(weak,mask) if bit=='1')
  check(((.9995/1.0005)**n/gain-1)*100,upper[mask])
 assert max(upper,key=upper.get)=='000' and all(v<0 for k,v in upper.items() if k!='000')
print('Checks passed. The scope is arithmetic consistency, not point-in-time or fill validation.')
