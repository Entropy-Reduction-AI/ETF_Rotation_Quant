"""Single pre-specified diagnostic. Python 3.11+, standard library. Unit of wealth CNY 10,000 or USD 10,000."""
import csv,sqlite3,statistics,hashlib,os,json,itertools,math
from datetime import date
from pathlib import Path
from decimal import Decimal as D
from bisect import bisect_left as left,bisect_right as right
from functools import lru_cache
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
OUT=ROOT/'out';OUT.mkdir(exist_ok=True)
def export(fn,fields,rows):
 with (OUT/(fn+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp);w.writerow(fields.split());w.writerows(rows)
def getfile(s,alt):
 return Path(s) if Path(s).is_file() else Path(alt)
dbp=getfile('market.sqlite','../revised/market.sqlite')
qp=getfile('QQQ.csv','../tworeviews/QQQ.csv')
mac=getfile('macro.csv','macro.csv')
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(dbp)=='0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8'
assert sha(qp)=='45511ad7edd0c6a7a4b81dab2865d738757f47cb7db1dbed060afc1c12bd1096'
if mac.exists():assert sha(mac)=='831fa30de2ac198dcb155c3f74cd90ca6d35ff915e353344619290c29e95b0f7'
db=sqlite3.connect('file:'+str(dbp)+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=on')
cap='2026-09-30'
CN=[r[0] for r in db.execute("select date from calendar where date<=? order by 1",(cap,))]
def mt(d,n=0):
 a=int(d[:4])*12+int(d[5:7])-1+n
 return f'{a//12:04}-{a%12+1:02}'
def delta(d0,d1):return (date.fromisoformat(d1)-date.fromisoformat(d0)).days
def raw(s,adj='raw'):
 rows=db.execute('select date,open,high,low,close from bars where code=? and adj=? and date<=? order by 1',(s,adj,cap))
 return {d:(o,h,l,c) for d,o,h,l,c in rows}
def closing(s):return {d:v[-1] for d,v in s.items()}
def monthends(p):return {d[:7]:(d,D(str(x))) for d,x in sorted(p.items())}
N,S,T,F='513100','513500','159509','501225'
local=[N,S,T,F];basket=[N,T,F]
q={}
with open(qp) as fp:
 for row in csv.DictReader(fp):
  d=row['date']
  if d>cap:continue
  c=float(row['close']);ac=float(row['adjclose'])
  assert c>0 and ac>0 and d not in q
  q[d]=tuple(float(row[k])*(ac/c) for k in ('open','high','low'))+(ac,)
US=sorted(q)
p={s:raw(s) for s in local}
p['Q']=q
hf={s:raw(s,'hfq') for s in local}
def mult(s,d):return (5 if s==N and d>='2022-01-14' else 2 if s==S and d>='2022-03-30' else 1)
def adjusted(s):return {d:tuple(v*mult(s,d) for v in row) for d,row in p[s].items()}
tr={s:adjusted(s) for s in p}
nav={s:{d:x*mult(s,d) for d,x in db.execute("select date,unit_nav from fund_nav where code=? and date<=? and unit_nav>0 order by 1",(s,cap))} for s in local}
ipos={s:min(p[s]) for s in p}
for s in local:
 assert set(p[s])==set(hf[s])
 assert all(min(row)>0 for row in p[s].values())
 assert max(abs(tr[s][d][-1]-hf[s][d][-1]) for d in tr[s])<.0011
 if s in (T,F):assert all(tr[s][d][-1]==hf[s][d][-1] for d in tr[s])
assert [ipos[i] for i in [N,S,T,F]]==['2013-05-15','2014-01-15','2023-08-08','2023-04-14']
mx={s:monthends(closing(hf[s])) for s in local}
mx['X']=monthends(closing(raw('XNDX')));mx['Q']=monthends(closing(q))
assert all(v[0]==mx['Q'][m][0] for m,v in mx['X'].items() if m>='2012-01')
macro={}
if mac.exists():
 with open(mac) as f:
  for r in csv.DictReader(f):
   macro[r['month']]=(D(r['BAA'])-D(r['AAA']),D(r['UNRATE']) if r['UNRATE'] else None)
else:
 cache={}
 assert sha(Path('macro_flags.csv'))=='80250326d546f92ab5d5848c2f125e30cff3afbfd2e6a2d4e83c8e226ae2ab85'
 with open('macro_flags.csv') as f:
  for row in csv.DictReader(f):
   uq,cq=({'False':False,'True':True,'':None}[row[k]] for k in ('unemployment','credit'))
   cache[row['month'],int(row['lag'])]=uq,cq,D(row['spread_change_bp'])/100,row['observed'],None
def flags(m,lag):
 # Reference BLS September 2025 unemployment was published in November.
 if not macro:return cache[m,lag]
 obs=mt(m,-lag)
 vals=[macro[mt(obs,-k)][1] for k in range(12)]
 badu=(None in vals or (m=='2025-10' and obs=='2025-09'))
 u=None if badu else vals[0]*12>sum(vals)
 ds=macro[obs][0]-macro[mt(obs,-1)][0]
 c=ds>0
 if lag==3: # separate stress, same 1M macro lag with historically uncertain credit availability
  u,c,ds,obs,vals=flags(m,1)
  if '2016-10'<=m<='2017-04':c=None
 return u,c,ds,obs,vals
@lru_cache(None)
def clock(source='X',lag=1,delay=0):
 us=source=='Q'
 dates=US if us else CN
 out={}
 for m,(e,x) in mx[source].items():
  if m<('1999-12' if us else '2012-01'):continue
  if source in local and m<mt(ipos[source],10):continue # 10 full months after IPO month
  months=[mt(m,-k) for k in range(10)]
  if not all(k in mx[source] for k in months):continue
  usend=mx['Q' if us else 'X'][m][0]
  k=right(dates,usend)+(0 if us else 1)+delay
  if k>=len(dates):continue
  exe=dates[k]
  assert e<exe
  total=sum(mx[source][i][1] for i in months)
  broken=x*10<total
  u,c,ds,obs,vals=flags(m,lag)
  v={'A':True,'B':not broken,'C':True if not broken else (None if u is None else not u),'D':True if not broken else (None if c is None else not c)}
  out[exe]=(v,m,usend,e,x,total/10,broken,u,c,ds,obs)
 return out
@lru_cache(None)
def signal(s,rule,source='X',lag=1,delay=0):
 base=clock('Q' if s=='Q' else 'X',lag,delay)
 targets={}
 w=True
 own=clock(s,lag,delay) if source=='own' else {}
 for d,row in base.items():
  if d in own:row=own[d]
  v=row[0][rule]
  if v is not None:w=v
  targets[d]=w
 return targets
def clock_export():
 out=[]
 for source in ['Q','X',N,T,F]:
  for d,(v,m,usend,e,x,z,b,u,c,ds,obs) in clock(source).items():
   if source=='Q' or m>='2013-04':
    out.append([source,m,usend,e,d,float(x),float(z),int(b),obs,u,c,format(ds*100,'.2f'),*[('沿用' if v[k]==None else ('持有' if v[k] else '空仓')) for k in 'BCD']])
 export('signals','信号源 月份 美国月末日 价格日 估值执行日 月末值 十月线 破线 宏观观察月 就业示警 信用示警 利差环比bp B C D',out)
if __name__=='__main__':
 clock_export()
 print('IPO',ipos,'earliest own',[(s,min(clock(s))) for s in basket])
 for s in ('X',N,T,F):
  print('broken',s,[(d,r[1],r[7],r[8],r[9]) for d,r in clock(s).items() if r[6] and d>='2023-04-14'])
 print('X older',[(r[1],r[7],r[8]) for d,r in clock().items() if r[6] and '2013-05-15'<=d<'2023-04-14'])


# Fees charged on notional. No uninvested balance when trading by continuous fractions.
def summarize(points,unit=100):
 start,end=points[0][0],points[-1][0]
 wealth=points[-1][-1]
 top=unit;dd=0;peak=start;dddates=(start,start)
 for d,v in points:
  if v>top:top=v;peak=d
  if v/top-1<dd:dd=v/top-1;dddates=(peak,d)
 return [wealth,100*(wealth/unit-1),100*((wealth/unit)**(365.2425/delta(start,end))-1),100*dd,*dddates]
# 'own' inherits X until first date after 10 full listed months, then follows domestic.
def account(s,rule,a,b=cap,source='X',fee=5,shift='',delay=0,lag=1,mode='open',full=False):
 cal=US if s=='Q' else CN
 assert a in cal and b in cal and a<=b
 days=cal[left(cal,a):right(cal,b)]
 sig=signal(s,rule,source,lag,delay)
 prior=[t for t in sig if t<a]
 desired=sig[prior[-1]] if prior else True
 c=fee/10000
 cash=100.;inv='';qty=0.;last=100.
 orders=[];points=[];marks=[];pending=False;wait=0
 # start from cash; an investor who has no inventory can buy first day on projection
 if shift:assert a<=shift and shift>=ipos[s]
 for day in days:
  if day in sig:desired=sig[day]
  sym=N if shift and day<shift else s
  want=sym if desired else ''
  if inv and inv!=want and day in tr[inv]:
   o,h,l,k=tr[inv][day]
   px={'open':o,'worst':l,'close':k,'hfq':hf[inv][day][0] if inv in hf else o}[mode]
   value=qty*px
   cash+=value*(1-c)
   orders.append([day,'卖',inv,px/mult(inv,day),value*c,cash])
   inv='';qty=0;wait=1
  if not inv and want and not wait and day in tr[want]:
   o,h,l,k=tr[want][day]
   px={'open':o,'worst':h,'close':k,'hfq':hf[want][day][0] if want in hf else o}[mode]
   value=cash/(1+c);qty=value/px;cash=0;inv=want
   orders.append([day,'买',inv,px/mult(inv,day),value*c,value])
  if inv and day in tr[inv]:
   last=(hf[inv][day][3] if mode=='hfq' and inv in hf else tr[inv][day][3])
  wealth=cash+qty*last
  assert wealth>0 and ((qty>0 and not cash) if inv else (cash>0 and not qty))
  points.append((day,wealth));marks.append(inv)
  if wait:wait-=1
 out=summarize(points)+[sum(row[1]=='卖' for row in orders),marks.count(''),sum(row[4] for row in orders)]
 return (out,orders,points,marks) if full else out
def half(a,b=cap,fee=5,full=False):
 c=fee/10000;X,Y=N,S;qty=[0.,0.];funds=100.;month='';turn=0;cost=0
 points=[];cp=[0.,0.]
 for day in CN[left(CN,a):right(CN,b)]:
  if day[:7]!=month and day in tr[X] and day in tr[Y]:
   op=[tr[t][day][0] for t in [X,Y]]
   old=[p*q for p,q in zip(op,qty)]
   if month:
    # move half the imbalance on sell and residual (net of 2-sided costs) on buy
    transfer=abs(old[0]-old[1])
    net=sum(old)-c*transfer
    cost+=transfer*c;turn+=int(transfer>1e-10)
   else:net=funds/(1+c);cost+=net*c
   qty=[net/2/p for p in op];month=day[:7]
  for i,t in enumerate([X,Y]):
   if day in tr[t]:cp[i]=tr[t][day][3]
  points.append((day,sum(x*y for x,y in zip(qty,cp))))
 r=summarize(points)+[turn,0,cost]
 return (r,[],points,[]) if full else r
joint=ipos[T];selfdate='2024-07-02'
assert min(clock(T))==selfdate
if __name__=='__main__':
 inputs=[]
 for code in ('Q',):
  for a in ('2000-01-03','2007-01-03'):
   for stop in ('2015-12-31','2023-04-13',cap):
    inputs.append(('US',code,a,stop,'own',''))
 for stop in ('2023-04-13',cap):
  inputs.append(('Old',N,ipos[N],stop,'X',''))
 for s in [T,F]:
  for code in [s,N,S,'P']:
   inputs.append(('From'+s,code,ipos[s],cap,'X',''))
 for code in [*basket,S,'P']:
  inputs.append(('Joint',code,joint,cap,'X',''))
  if code in basket:
   for source in ['X','own']:inputs.append(('Self',code,selfdate,cap,source,''))
   inputs.append(('JointMix',code,joint,cap,'own',''))
  if code in [N,S,'P']:inputs.append(('Full',code,'2014-02-07',cap,'X',''))
  if code in (T,F):
   for tm in (ipos[code],next(d for d in CN if d[:7]==mt(ipos[code],2))):
    for source in ['X','own']:
     inputs.append(('Change',code,ipos[N],cap,source,tm))
     inputs.append(('ChangeCommon',code,'2014-02-07',cap,source,tm))
 results=[];trades=[];series=defaultdict(dict);episodes=[]
 for tag,code,a,stop,src,sw in inputs:
  for tag2,fee,lag,mode,delay in [('base',5,1,'open',0),('fee20',20,1,'open',0),('lag2',5,2,'open',0),('delay1',5,1,'open',1),('close',5,1,'close',0),('badfill',5,1,'worst',0),('hfq',5,1,'hfq',0),('gap',5,3,'open',0)]:
   for rule in ('A' if code in (S,'P') else 'ABCD'):
    info=[tag,code,a,stop,src,sw,tag2,rule]
    if code=='P':
     if tag2 not in ['base','fee20']:continue
     out,o,points,marks=half(a,stop,fee,True)
    else:out,o,points,marks=account(code,rule,a,stop,src,fee,sw,delay,lag,mode,True)
    results.append(info+out)
    if tag2=='base':
     trades.extend([info+v for v in o])
     if tag in ['Joint','Self','Old','Change','Full','JointMix','US'] and not (tag=='Change' and sw!=ipos[code]):
      k='|'.join(info)
      series[k]=points
     if code!='P' and not sw:
      check=1.
      for i,(d,action,t,px,feeAmt,w) in enumerate(o):
       if action!='卖':continue
       opened=i+1<len(o)
       if opened:
        day,act,t2,px2,_,_=o[i+1];assert act=='买' and t==t2
       else:day=stop;px2=tr[t][day][-1]/mult(t,day)
       hg=(px2*mult(t,day))/(px*mult(t,d))
       rel=(1-fee/1e4)/(1+fee/1e4 if opened else 1)/hg
       check*=rel
       episodes.append(info+[d,day,opened,px,px2,100*(hg-1),100*(rel-1)])
      if o and o[0][0]==a and o[-1][1]=='买':
       assert abs(out[0]/account(code,'A',a,stop)[0]-check)<1e-8,(info,check,out)
 hdr='窗口 资产 起日 止日 信号源 切换日 试算 规则'
 export('results',hdr+' 终值万 累计百分比 年化百分比 最大回撤百分比 峰日 谷日 卖出次数 空仓交易日 成本万',results)
 export('orders',hdr+' 日期 操作 产品 成交估价 当次费用万 交易后金额万',trades)
 export('episodes',hdr+' 卖出日 买回或截止日 已买回 卖出价 买回价 空仓期标的涨跌百分比 相对份额增减百分比',episodes)
 (OUT/'path.json').write_text(json.dumps(series))
 print('results',len(results),'trades',len(trades))

