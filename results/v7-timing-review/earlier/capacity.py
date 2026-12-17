from trial import *
from math import floor
# Raw shares, CNY. End mark is full closing market value, not liquidation.
vf={t:{d:(v,a) for d,v,a in db.execute("select date,volume,amount from bars where code=? and adj='raw' and date<=? order by 1",(t,cap))} for t in basket}
for t in basket:
 print('capacity input',t,len(vf[t]),sum(bool(v and a and p[t][d][2]-.001<=a/(v*100)<=p[t][d][1]+.001) for d,(v,a) in vf[t].items()))
orders=[];rows=[];batches=[];issues=[]
def sim(s,source,rule,start,sw,limit,fee):
 sig=signal(s,rule,source);c=fee/10000
 cash=1000000.;shares=0;inv=None;prev=0
 lasttarget=None
 info=[s,source,rule,start,sw,limit,fee]
 points=[];partial=0;cost=0;firstbuy=[]
 risk=sig[max(k for k in sig if k<start)]
 active=False
 for d in CN[left(CN,start):]:
  if d=='2022-01-14' and inv==N:shares*=5
  if d in sig:risk=sig[d]
  want=(N if sw and d<sw else s) if risk else None
  if want!=lasttarget:active=True;lasttarget=want;key=d
  if active and not inv and not want:active=False
  if active:
   sell=inv and inv!=want
   t=inv if sell else want
   if d in vf[t]:
    vol,amount=vf[t][d]
    if not (vol and amount and p[t][d][2]-.001<=amount/(vol*100)<=p[t][d][1]+.001):
     issues.append(info+[d,t])
    else:
     avg=amount/(vol*100)
     need=shares if sell else math.floor(cash/(1+c)/avg/100)*100
     done=min(need,math.floor(vol*limit/100)*100)
     if done:
      if sell:
       shares-=done;cash+=done*avg*(1-c)
       if not shares:inv=None
      else:
       shares+=done;cash-=done*avg*(1+c);inv=t
       if not sw or t==s:firstbuy.append(d)
      cost+=done*avg*c
      orders.append(info+[key,d,t,'卖' if sell else '买',done,avg,amount,100*done/(100*vol),shares,cash])
     active=(need>done or (sell and bool(want)))
     if need>done:partial+=1
  if inv and d in p[inv]:prev=p[inv][d][3]
  assert shares>=0 and shares%100==0 and cash>=-1e-6
  points.append((d,(cash+shares*prev)/1e4))
 rows.append(info+summarize(points)+[partial,firstbuy[0] if firstbuy else '-',cost/10000,cash/10000,shares])
for s in basket:
 for x in ['X','own']:
  for rule in 'ABCD':
   for start,sw in [(joint,''),(ipos[N],ipos[s] if s!=N else '')]:
    for limit in [1,5,10]:
     for fee in [5,20]:sim(s,x,rule,start,sw,limit,fee)
cols='产品 信号源 规则 起日 换标的日 参与率百分比 单边bp'
export('capacity',cols+' 终值万 累计涨幅 年化 最大回撤 峰 谷 未够量天数 首笔买入该产品 交易费万 尾款万 份额',rows)
export('fills',cols+' 目标首次生效日 日期 证券 动作 成交份额 分日均价参考 日成交额 实际参与率百分比 成交后份额 现金',orders)
export('badvol',cols+' 日期 证券',issues)
print('bad active rows',len(issues),len(set(tuple(v[-2:]) for v in issues)))
# Size rejection record for idealised executions, using the same-day whole-market turnover as an optimistic screen.
check=[]
for r in csv.DictReader((OUT/'orders.csv').open(encoding='utf-8-sig')):
 if r['窗口'] not in ['Joint','JointMix','Old','Change'] or r['产品'] not in basket:continue
 size=float(r['当次费用万'])*1e4/0.0005
 vol,amount=vf[r['产品']][r['日期']]
 check.append([r[k] for k in '窗口 资产 信号源 切换日 规则 日期 操作 产品'.split()]+[size/1e4,amount/1e4 if amount else None,100*size/amount if amount else None])
export('size','窗口 资产 信号源 切换日 规则 日期 操作 产品 拟成交万 实际全天万 占全天百分比',check)

