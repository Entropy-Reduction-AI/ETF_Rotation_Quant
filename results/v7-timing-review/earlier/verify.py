"""Independent checks. No import of simulation. Python standard library."""
import csv,sqlite3,hashlib,math,itertools,bisect,os
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
from datetime import date
os.chdir(Path(__file__).resolve().parent)
def readrows(f):
 with open('out/'+f+'.csv',encoding='utf-8-sig') as fh:return list(csv.DictReader(fh))
def check(a,b,eps=1e-6):assert abs(float(a)-float(b))<eps,(a,b)
def key(r):return tuple(r[k] for k in ['产品','信号源','规则','起日','换标的日','参与率百分比','单边bp'])
dct={key(r):r for r in readrows('capacity')};states={}
allfills=readrows('fills')
for r in allfills:
 k=key(r);money,hold,code,prev=states.get(k,(1000000,0,'',''))
 assert r['日期']>prev and r['日期']>=r['目标首次生效日']
 if code=='513100' and prev<'2022-01-14'<=r['日期']:hold*=5
 n=int(r['成交份额']);v=float(r['分日均价参考'])
 assert n>0 and n%100==0 and n*v<=float(r['日成交额'])*float(r['参与率百分比'])/100+.0001
 assert code==r['证券'] or not hold
 f=n*v*int(r['单边bp'])/1e4
 if r['动作']=='买':
  assert r['证券']==('513100' if r['日期']<k[4] else k[0])
  balance=n*v;money-=balance+f;hold+=n
 else:
  money+=n*v-f;hold-=n
 assert money>=-1e-6 and hold>=0
 check(money,r['现金'],.0001);check(hold,r['成交后份额'])
 states[k]=(money,hold,r['证券'],r['日期'])
assert len(dct)==len(states)
for k,(money,n,code,prev) in states.items():
 if code=='513100' and prev<'2022-01-14':n*=5
 check(n,dct[k]['份额']);check(money/1e4,dct[k]['尾款万'])
print('All capacity ledger balances and per-day turnover ceilings checked:',len(dct),len(allfills))
# Pure report tests, including turnover-infeasible rows, macro-independent on/off upper bounds.
assert len(readrows('upper'))==312
for r in readrows('upper'):
 if r['价格信号']=='X' and int(r['空仓掩码'])>0:assert float(r['比单持多百分比'])<0
print('XNDX 7 active choices x 3 assets x 6 price conventions all below staying invested.')
dbpath=next((p for p in [Path('market.sqlite'),Path('../revised/market.sqlite')] if p.exists()),None)
if not dbpath:print('Source-level rebuild skipped because market.sqlite not provided.');raise SystemExit()
db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro&immutable=1',uri=True)
maxday='2026-09-30';CN=[v[0] for v in db.execute("select date from calendar where date between '2012-01-01' and ? order by date",(maxday,))]
def prices(t,adj='raw'):
 return {d:(o,c,v,a) for d,o,c,v,a in db.execute("select date,open,close,volume,amount from bars where code=? and adj=? and date<=? order by date",(t,adj,maxday))}
N,T,F='513100','159509','501225'
raw={s:prices(s) for s in (N,T,F)}
for k,(money,n,code,prev) in states.items():
 if code==N and prev<'2022-01-14':n*=5
 check((money+n*raw[code][maxday][1])/1e4,dct[k]['终值万'])
for r in allfills:
 o,c,v,a=raw[r['证券']][r['日期']]
 check(a,r['日成交额']);check(a/(100*v),r['分日均价参考'])
assert all(int(x[0])==0 for x in db.execute("select count(1) from cash_dividends where code in ('513100','159509','501225') and ex_date<=?",(maxday,)))
M={}
if Path('macro.csv').exists():
 for r in csv.DictReader(open('macro.csv')):M[r['month']]=[int(100*(D(r['BAA'])-D(r['AAA']))),None if not r['UNRATE'] else int(D(r['UNRATE'])*10)]
else:
 flags={}
 for r in csv.DictReader(open('macro_flags.csv')):
  if r['lag']=='1':flags[r['month']]=[r['unemployment'],r['credit']]
 print('Using supplied binary macro states only, no macro vintage revalidation.')
obs=sorted(M)
def mvals(rows):return {d[:7]:(d,D(str(v[1]))) for d,v in rows.items()}
def weak(z):
 items=list(z.items())
 return {m:v[1]*10<sum(a[1][1] for a in items[i-9:i+1]) for i,(m,v) in enumerate(items) if i>=9}
x=mvals(prices('XNDX'));w={'X':weak(x)}
for code in [N,T,F]:w[code]=weak(mvals(prices(code,'hfq')))
cut={N:'2014-03',T:'2024-06',F:'2024-02'}
def macroCond(m,rule):
 if not M:
  if rule in 'AB':return rule=='B'
  return {'True':True,'False':False,'':None}[flags[m]['CD'.index(rule)]]
 i=obs.index(m)-1
 if rule=='D':return M[obs[i]][0]>M[obs[i-1]][0]
 if rule=='B':return True
 if rule=='A':return False
 v=[M[dt][1] for dt in obs[i-11:i+1]]
 if None in v or m=='2025-10':return None
 return 12*v[-1]>sum(v)
def dates(source,code,rule):
 use=True;mask={}
 for m,(day,price) in x.items():
  if not '2012-01'<=m<'2026-09':continue
  idx=bisect.bisect(CN,day)+1
  if idx>=len(CN):continue
  sub='X' if source=='X' or m<cut[code] else code
  if not w[sub][m]:use=True
  elif macroCond(m,rule)!=None:use=not macroCond(m,rule)
  mask[CN[idx]]=use
 return mask
# Rebuild unconstrained prices by segments instead of daily positions.
ct=0
for r in readrows('results'):
 if r['窗口'] not in ['Change','Joint','JointMix','From501225','From159509','Old','Self'] or r['试算'] not in ['base','fee20'] or r['资产'] not in raw:continue
 code,rule,a,b,sw=[r[k] for k in ['资产','规则','起日','止日','切换日']]
 flag=dates(r['信号源'],code,rule);trade=sorted(flag)
 def sym(d):
  return (N if sw and d<sw else code) if flag[trade[bisect.bisect(trade,d)-1]] else ''
 v=100;fee=.0005 if r['试算']=='base' else .002
 intervals=[d for d in CN if a<=d<=b]
 for ticker,days in itertools.groupby(intervals,key=sym):
  days=list(days)
  if not ticker:continue
  beg=days[0]
  if sw and beg==sw and sym(CN[CN.index(sw)-1])==N:beg=days[1]
  end=days[-1];exitday=CN[CN.index(end)+1] if end!=b else end
  sell=raw[ticker][exitday][0 if end!=b else 1]
  split=5 if ticker==N and beg<'2022-01-14'<=exitday else 1
  v*=sell*split/raw[ticker][beg][0]/(1+fee)
  if end!=b:v*=1-fee
 check(v,r['终值万']);ct+=1
print('Rebuilt China terminal values from calendar, independent signal arithmetic and grouped periods:',ct)
# Direct check of capacity core cases by day. Holdings and money rebuilt using turnover budget in CNY.
count=0;maxerr=0
vu={(ticker,d) for ticker,d in db.execute("select code,date from bars where date<='2026-09-30' and adj='raw' and code in ('513100','159509','501225') and amount between (low-0.001)*volume*100 and (high+0.001)*volume*100 and volume>0")}
for k,r in dct.items():
 code,source,rule,a,sw,participation,fee=k
 if source!=('X' if code==N else 'own'):continue
 limit=float(participation)/100;f=int(fee)/10000
 flag=dates(source,code,rule);trade=sorted(flag);h={s:0 for s in raw}
 cash=1000000.;quote={s:0. for s in raw};peak=cash;draw=0.
 order=None;last=None;working=False
 for d in CN[bisect.bisect_left(CN,a):]:
  if d=='2022-01-14':h[N]*=5
  for t in h:
   if d in raw[t]:quote[t]=raw[t][d][1]
  want=(N if d<sw else code) if flag[trade[bisect.bisect(trade,d)-1]] else ''
  if want!=last:working=True;last=want
  if working:
   dump=next((t for t in h if t!=want and h[t]),'')
   t=dump or want
   if t and d in raw[t]:
    o,c,vol,amount=raw[t][d]
    if amount and vol and (t,d) in vu:
     vwap=amount/(vol*100);lots=math.floor(vol*int(participation)/100)
     if dump:
      todo=h[t]//100
      booked=min(lots,todo)*100
      h[t]-=booked;cash+=booked*vwap*(1-f)
      working=bool(h[t] or want)
     else:
      todo=int(cash/(vwap*100*(1+f)))
      booked=min(lots,todo)*100
      h[t]+=booked;cash-=booked*vwap*(1+f)
      working=lots<todo
   elif not t:working=False
  wealth=cash+sum(quote[t]*h[t] for t in h)
  peak=max(peak,wealth);draw=min(draw,wealth/peak-1)
 e=abs(wealth/1e4-float(r['终值万']));maxerr=max(e,maxerr)
 if e>1e-6:print(k,e)
 check(wealth/1e4,r['终值万']);check(draw*100,r['最大回撤'])
 check(100*((wealth/1e6)**(365.2425/(date.fromisoformat(maxday)-date.fromisoformat(a)).days)-1),r['年化'])
 count+=1
print('Independent simulation for',count,'capacity runs (value/CAGR/drawdown). Max terminal error in 10k CNY =',maxerr)

