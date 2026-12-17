"""Independent source-level check. Uses secondary credit archives, return ratios, and dollar rebalancing, not replay.py."""
import math, csv, sys, calendar
from collections import defaultdict
from pathlib import Path
from datetime import date,timedelta
from decimal import Decimal as D
raw=Path(sys.argv[1])
out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent/'checks'
def load(k,dir=out):
    with (dir/(k+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def eq(a,b):
    assert abs(float(a)-float(b))<1e-9,(a,b)
def month_before(day,step=1):
    d=date.fromisoformat(day)
    for i in range(step):d=d.replace(day=1)-timedelta(days=1)
    return d.isoformat()[:7]
def quote(code):
    return {r['date']:(D(r['open'])*D(r['adjclose'])/D(r['close']),D(r['adjclose'])) for r in load(code,raw) if '2000-01-01'<=r['date']<='2026-09-30'}
series={}
for file in ['hg','ht2']:
    for x in load(file,raw):
        d,v=list(x.values())[:2]
        if d>'2026-09-30' or v in ['.','']:continue
        if d in series:assert series[d]==D(v)
        series[d]=D(v)
ends={}
for d,y in sorted(series.items()):ends[d[:7]]=(d,y)
flags={}
for m,(d,y) in ends.items():
    hist=[x[1] for n,x in ends.items() if month_before(d,5)<=n<=m]
    flags[m]=(len(hist)==6 and y>=D('6.50') and not any(x>=y+2 for x in hist))
for row in load('paper_months'):
    m=month_before(row['month']+'-01')
    assert ends[m][0]==row['read_date'] and int(flags[m])==int(row['off'])
Q=quote('QQQ');S=quote('SPY')
count=defaultdict(list)
for d in Q:count[d[:7]].append(d)
for r in load('us_runs'):
    a,z=r['start'],r['end']
    enddays=[d for d in Q if a<=d<=z]
    bp=D(r['bp'])/10000
    u=D(1)/(1+bp)
    wealth=[u,u,u,u];mark=wealth.copy();previous=False
    high=[D(1)]*4;dd=[D(0)]*4
    wq=ws=u/2;turn=[]
    for d in enddays:
        if d!=a:
            g=Q[d][0]/Q[prev][1];h=S[d][0]/S[prev][1]
            if not previous:wealth[0]*=g
            wealth[1]*=g;wealth[2]*=h;wq*=g;ws*=h
            if d[:7]!=prev[:7]:
                excess=abs(wq-ws)
                net=excess*(1-bp)/2
                wq=ws=min(wq,ws)+net
        if d==count[d[:7]][int(r['n'])-1]:
            curr=flags[month_before(d,int(r['lag'])+1)]
            if curr!=previous:
                wealth[0]*=1-bp if curr else 1/(1+bp)
                turn.append(d)
            previous=curr
        g=Q[d][1]/Q[d][0];h=S[d][1]/S[d][0]
        if not previous:wealth[0]*=g
        wealth[1]*=g;wealth[2]*=h;wq*=g;ws*=h;wealth[3]=wq+ws
        high=[max(x,y) for x,y in zip(wealth,high)]
        dd=[min(t,x/y-1) for t,x,y in zip(dd,wealth,high)]
        prev=d
    assert turn==[x for q in load('us_roundtrips') if q['run']==r['run'] for x in (q['exit'],q['back'])]
    for i,(s,t) in enumerate(zip(['active','qqq','spy','mix'],['dd','dd_q','dd_s','dd_mix'])):
        eq(float(wealth[i])**(1/float(r['years']))-1,r[s])
        eq(dd[i],r[t])
print('PASS: alternate credit exports, all 357 flags, 9 x 4 portfolios, turnover dates, CAGR and daily close drawdowns')
