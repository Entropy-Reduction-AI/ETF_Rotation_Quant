"""Run after replay.py with the same parameters. Source and date boundaries in 01."""
from replay import *
from statistics import mean,quantiles
from math import log,log1p,expm1
def apply(data):
    flag={};history=[]
    for m,r in sorted(data.items()):
        history.append(r)
        cutoff=quantiles(history,n=10,method='inclusive')[8] if len(history)>1 else r
        flag[m]=r< -cutoff
    return flag
gw={}
with (RAW/'gw.csv').open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        m=r['yyyymm'][:4]+'-'+r['yyyymm'][4:]
        if '1928-02'<=m<='2020-03':gw[m]=log1p(float(r['CRSP_SPvw']))
assert list(gw)==list(months('1928-02','2020-03'))
cash={d[:7]:float(v[0])/1200 for d,v in read('tb').items() if d[:7]<='2020-03'}
assert list(cash)==list(months('1934-01','2020-03'))
ave=mean(v for m,v in cash.items() if m[:4]=='1934')
ap=apply(gw);off=False;paper=[]
for m,ret in gw.items():
    new=ap.get(shift(m,-1),False)
    tc=max(.001,.0075-.0065*max(0,(int(m[:4])-1975)*12+int(m[-2:]))/543)
    gross=cash.get(m,ave) if new else ret
    ch=int(off!=new)
    paper.append(dict(m=m,off=int(new),switch=ch,hold_log=ret,gross_log=gross,fixed_log=gross+ch*log1p(-.005),net_log=gross+ch*log1p(-tc)))
    off=new
summary=[]
for name in ('hold_log','gross_log','fixed_log','net_log'):
    ann=mean(r[name] for r in paper)*12
    summary.append(dict(name=name,ann_log=ann,cagr=expm1(ann),off=0 if name=='hold_log' else sum(x['off'] for x in paper)))
print('original proxy',summary)
dump('secondary_paper',summary)
dump('secondary_annual',[dict(year=y,months=len(rows),off=sum(t['off'] for t in rows),**{k:sum(t[k] for t in rows) for k in ['hold_log','gross_log','fixed_log','net_log']}) for y in range(1928,2021) if (rows:=[x for x in paper if int(x['m'][:4])==y])])
dbpath=RAW/'market.sqlite'
with dbpath.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8'
db=sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=on')
idx=monthends(dict(db.execute("select date,close from bars where code='^SP500TR' and adj='raw' and date between '2000-01-01' and ? order by date",(CAP,))))
db.close()
assert all(idx[m][0]==monthends({d:v[1] for d,v in S.items()})[m][0] for m in months('2020-03','2026-09'))
actual={m:log(x[1]/idx[shift(m,-1)][1]) for m,x in idx.items() if m>'2000-01'}
overlap=[abs(expm1(gw[m])-expm1(actual[m])) for m in gw if m in actual]
print('overlap',len(overlap),'MAE, max bp',mean(overlap)*10000,max(overlap)*10000)
data=gw|{m:r for m,r in actual.items() if m>='2020-04'}
flag=apply(data)
assert all(flag[m]==ap[m] for m in gw)
rows=[];exits=[];f=.0005
for floor in ('2020-04','2021-10'):
    dates=[d for d in S if d[:7]>=floor];a=dates[0];z=dates[-1]
    base=1/S[a][0]/(1+f)
    prev=None;v=1.;qty=0;trajectory=[];start=None
    marks=[]
    for d in dates:
        op,cl=S[d][:2]
        off=flag[shift(d,-1)]
        if d==a or off!=prev:
            assert idx[shift(d,-1)][0]<d
            if off:
                if prev is not None:v=qty*op*(1-f)
                qty=0;start=d
            else:
                qty=v/(op*(1+f));v=0.
                if prev is not None:
                    g=op/S[start][0]
                    ratio=(1 if start==a else (1-f)/(1+f))/g
                    exits.append(dict(start=floor,out=start,back=d,stock=g-1,initial=int(start==a),units_delta=ratio-1))
                    start=None
            prev=off
        trajectory.append(v+qty*cl)
        if d==idx[d[:7]][0]:
            marks.append(dict(month=d[:7],off=int(off),active=trajectory[-1],hold=base*cl))
    assert not off
    if floor=='2021-10':dump('secondary_5y',marks)
    trips=[x for x in exits if x['start']==floor]
    baseline=base*S[z][1];t=years(a,z);end=trajectory[-1]
    assert math.isclose(end/baseline,math.prod(1+x['units_delta'] for x in trips),abs_tol=1e-12)
    rows.append(dict(start=a,end=z,t=t,trips=len(trips),wins=sum(r['units_delta']>0 for r in trips),active=end**(1/t)-1,spy=baseline**(1/t)-1,
                     without_best=(end/max([1]+[1+r['units_delta'] for r in trips]))**(1/t)-1,
                     dd=mdd(trajectory),baseline_dd=mdd([base*S[d][1] for d in dates]),baseline_final=baseline,active_final=end))
dump('secondary_spy',rows)
dump('secondary_events',exits)
print('after',rows)
