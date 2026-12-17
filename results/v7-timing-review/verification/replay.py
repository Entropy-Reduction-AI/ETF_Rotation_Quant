"""Read-only exploratory verification, Python >=3.11, no network. See README.md."""
import csv, json, math, hashlib, sqlite3, sys
from pathlib import Path
from datetime import date
from decimal import Decimal
from collections import defaultdict
from bisect import bisect_left,bisect_right
ROOT=Path(__file__).resolve().parent
RAW=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'raw'
OUT=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT/'rerun'
OUT.mkdir(exist_ok=True,parents=True)
CAP='2026-09-30'
def dump(name,rows):
    assert rows
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def shift(d,n):
    a=int(d[:4])*12+int(d[5:7])-1+n
    return f'{a//12:04}-{a%12+1:02}'
def months(first,last):
    m=first
    while m<=last:
        yield m
        m=shift(m,1)
def mdd(series):
    peak=1.;worst=0.
    for x in series:
        peak=max(peak,x);worst=min(worst,x/peak-1)
    return worst
def years(a,b):return (date.fromisoformat(b)-date.fromisoformat(a)).days/365.2425
def read(n):
    p=RAW/(n+'.csv')
    with p.open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f)
        next(rows)
        out={}
        for row in rows:
            if not row or row[0]>CAP or row[1] in ('','.', 'NA'):continue
            d=row[0];date.fromisoformat(d)
            assert d not in out
            out[d]=row[1:]
    assert sorted(out)==list(out)
    return out
def deci(s):
    v=Decimal(s)*100
    assert v==int(v)
    return int(v)
def fingerprint(raw):
    # Cross-platform normalization uses the unpacked effective data, through CAP only.
    return hashlib.sha256(json.dumps(raw,separators=(',',':'),sort_keys=True).encode()).hexdigest()
def risk_off(six):
    return len(six)==6 and six[-1]>=650 and max(six)-six[-1]<200
assert risk_off([849]*5+[650]) and not risk_off([850]*5+[650]) and not risk_off([649]*6)
def monthends(series):
    return {d[:7]:(d,v) for d,v in sorted(series.items())}
def mkstates(data):
    last=monthends(data)
    ms=list(months('1996-12','2026-09'))
    assert list(last)==ms and all(int(x[0][-2:])>=25 for x in last.values())
    return {m:risk_off([last[u][1] for u in ms[max(i-5,0):i+1]]) for i,m in enumerate(ms)}
raw={k:read(k) for k in json.loads((ROOT/'feeds.json').read_text())}
h={k:fingerprint(v) for k,v in raw.items()}
if (ROOT/'inputs.sha.json').exists():assert json.loads((ROOT/'inputs.sha.json').read_text())==h
(OUT/'inputs.sha.json').write_text(json.dumps(h,indent=2))
sources={k:{d:deci(v[0]) for d,v in raw[k].items()} for k in ('h0','h8','h3','ht','ht2','hg')}
oa=[]
for a,b in [('h3','hg'),('h3','h0'),('h3','h8'),('h3','ht'),('ht','ht2')]:
    x,y=sources[a],sources[b];lo=max(min(x),min(y));hi=min(max(x),max(y))
    overlap={d for d in x if lo<=d<=hi}
    absent=len(overlap^{d for d in y if lo<=d<=hi})
    diff=sum(x[d]!=y[d] for d in x.keys()&y.keys())
    oa.append(dict(a=a,b=b,start=lo,end=hi,common=len(x.keys()&y.keys()),missing=absent,diff=diff))
    assert diff==0 and absent==0
dump('archive_checks',oa)
credit=dict(sorted((sources['h3']|sources['ht']).items()))
state=mkstates(credit)
refdate={m:x[0] for m,x in monthends(credit).items()}
def stock(n):
    ret={}
    for d,row in raw[n].items():
        o,hi,lo,c,ac=map(float,row[:5]);assert min(o,c,ac)>0
        ret[d]=(o*ac/c,ac,o,c)
    return ret
Q,S=stock('QQQ'),stock('SPY')
assert [d for d in S if d>='2000-01-01']==[d for d in Q if d>='2000-01-01']
def refpaper():
    large=monthends({d:r[1] for d,r in S.items()})
    bonds={n:monthends({d:float(v[0]) for d,v in raw[n].items()}) for n in ('vfitx','ief2')}
    ledger=[];prev=False
    for m in months('1997-01','2026-09'):
        p=shift(m,-1)
        off=state[p];b='vfitx' if m<='2002-07' else 'ief2';B=bonds[b]
        assert all(abs((date.fromisoformat(large[u][0])-date.fromisoformat(B[u][0])).days)<=4 for u in (p,m))
        eq=large[m][1]/large[p][1];bd=B[m][1]/B[p][1]
        ledger.append(dict(month=m,read_date=refdate[p],off=int(off),switch=int(prev!=off),defense=b,
                          spy=eq-1,defensive_contrib=(bd-1 if off else 0),cash_path=(0 if off else eq-1),
                          bond_path=(bd-1 if off else eq-1),eq_date=large[m][0],bond_date=B[m][0]))
        prev=off
    dump('paper_months',ledger)
    summary=[]
    for floor in ['1997-01','2000-01','2016-01']:
        subset=[x for x in ledger if x['month']>=floor]
        for k in ['spy','cash_path','bond_path']:
            v=1;path=[]
            for x in subset:
                v*=1+x[k];path.append(v)
            n=len(path)
            summary.append(dict(first=floor,asset=k,n=n,end=v,cagr=v**(12/n)-1,monthly_mdd=mdd(path),
                 on_count=n-sum(x['off'] for x in subset) if k!='spy' else n,
                 switches=sum(x['switch'] for x in subset) if k!='spy' else 0))
    dump('paper_summary',summary)
    print('PAPER',summary[:3]);print('switch',[(x['month'],x['off']) for x in ledger if x['switch']])
def control():
    # Article says price only. Both close and open entry reported to expose initial quote ambiguity.
    days=list(Q); rawcl=[Q[d][3] for d in days]
    start='2022-01-03';end='2026-09-25'
    rows=[];switch=[]
    for i,d in enumerate(days):
        if not start<=d<=end:continue
        q=Q[d]
        if d==start:hold=True
        elif d[:7]!=days[i-1][:7]:
            flag=rawcl[i-1]*200>=sum(rawcl[i-200:i])
            if hold!=flag:
                switch.append(dict(signal=days[i-1],day=d,side='in' if flag else 'out',open=q[2]))
                hold=flag
        rows.append((d,hold))
    for initial in [3,2]:
        capital=1/Q[start][initial];on=True;path=[];base=[]
        for d,hold in rows:
            if hold!=on:capital=capital/Q[d][2] if hold else capital*Q[d][2]
            on=hold;path.append(capital*Q[d][3] if hold else capital)
            base.append(Q[d][3]/Q[start][initial])
        result=dict(entry='close' if initial==3 else 'open',hold=10000*base[-1],active=10000*path[-1],mdd_hold=mdd(base),mdd_active=mdd(path))
        if initial==3:results=[result]
        else:results.append(result)
    dump('control_summary',results);dump('control_switch',switch);print('CONTROL',results,switch)
def localcount():
    # No price, no local portfolio returns. Two additional mainland sessions AFTER second US session close.
    dbpath=RAW/'market.sqlite'
    if not dbpath.is_file():
        print('No market.sqlite, skipping only China calendar coverage.');return
    with dbpath.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8'
    db=sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True)
    db.execute('pragma query_only=on')
    cn=[r[0] for r in db.execute("select date from calendar where date<=? order by date",(CAP,))]
    us=list(S);dates=defaultdict(list)
    for d in us:dates[d[:7]].append(d)
    event=[];prev=False
    for m in months('1997-01','2026-09'):
        p=shift(m,-1);off=state[p]
        if prev!=off:
            u=dates[m][1];j=bisect_right(cn,u)+1
            if j<len(cn) and cn[j]>u and cn[j]>='2013-05-15':
                event.append((p,u,cn[j-1],cn[j],off))
        prev=off
    rows=[]
    for s in ('513100','513500','159509','501225'):
        D=[r[0] for r in db.execute("select date from bars where adj='raw' and code=? and date<=? order by date",(s,CAP))]
        prior=[v for v in event if v[3]<D[0]]
        init=prior[-1][-1] if prior else state[shift(D[0],-2)]
        usable=[v for v in event if D[0]<=v[3]<=D[-1]]
        rows.append(dict(code=s,ipo=D[0],end=D[-1],initial_off=int(init),exit_count=sum(int(v[-1]) for v in usable),entries=sum(int(not v[-1]) for v in usable),
                 no_bar=sum(v[3] not in D for v in usable),exit_days='|'.join(v[3] for v in usable if v[-1]),entry_days='|'.join(v[3] for v in usable if not v[-1])))
    db.close()
    dump('cn_calendar',rows)
    dump('cn_clock',[dict(month=m,us_close=usday,cn_decide=d,cn_open=x,off=int(y)) for m,usday,d,x,y in event])
    print('CN',rows)
if __name__=='__main__':
    refpaper();control();localcount()
def cohort(day):
    y=int(day[:4])
    return next(str(a)+'-'+str(b) for a,b in [(2000,2003),(2004,2007),(2008,2009),(2010,2012),(2013,2016),(2017,2019),(2020,2021),(2022,2026)] if a<=y<=b)
sessions=defaultdict(list)
for d in Q:sessions[d[:7]].append(d)
def sch(n,lag):
    return {v[n-1]:shift(m,-1-lag) for m,v in sessions.items() if m>='1999-04' and len(v)>=n}
def asof(start,n,lag):
    a=sch(n,lag)
    return state[a[max(d for d in a if d<start)]]
def daily(label,start,end,bp=5,n=2,lag=0):
    dates=[d for d in Q if start<=d<=end]
    a,b=dates[0],dates[-1];f=bp/10000
    window=years(a,b)
    lookup=sch(n,lag);off=asof(a,n,lag)
    assert not off # none of the fixed start dates is already in a cash regime
    q0=1/(Q[a][0]*(1+f));s0=1/(S[a][0]*(1+f))
    qh=q0;cash=0.;mq=q0/2;ms=s0/2;cost=q0*Q[a][0]*f
    path=[];trips=[];outday=None;record=[];exposure=0
    for d in dates:
        qo,qc=Q[d][:2];so,sc=S[d][:2]
        if d!=a and sessions[d[:7]][0]==d:
            # Equal dollars after fee, both legs charged, no external cash.
            x=mq*qo;y=ms*so
            half=(x+y-abs(x-y)*f)/2
            assert math.isclose(abs(x-half)+abs(y-half),abs(x-y),abs_tol=1e-12)
            mq=half/qo;ms=half/so
        if d in lookup and state[lookup[d]]!=off:
            off=state[lookup[d]]
            assert refdate[lookup[d]]<d and d>a
            if off:
                assert cash==0 and qh>0
                outday=d;pre=qh;cash=qh*qo*(1-f);cost+=qh*qo*f;qh=0
                outsignal=refdate[lookup[d]]
            else:
                assert qh==0 and cash>0
                qh=cash/(qo*(1+f));cost+=qh*qo*f;cash=0
                trips.append(dict(run=label,cohort=cohort(outday),exit_obs=outsignal,exit=outday,in_obs=refdate[lookup[d]],back=d,held_return=qo/Q[outday][0]-1,units_delta=qh/pre-1,bp=bp))
                outday=None
        assert qh>=0 and cash>=0 and ((not off)==(qh>0))
        exposure+=int(not off)
        values=[cash+qh*qc,q0*qc,s0*sc,mq*qc+ms*sc]
        path.append(values)
        if d==sessions[d[:7]][-1] or d==b:
            record.append(dict(run=label,date=d,invested=int(not off),active=values[0],qqq=values[1],spy=values[2],mix=values[3]))
    assert not off and outday is None
    c=[x**(1/window)-1 for x in path[-1]]
    draw=[mdd(t) for t in zip(*path)]
    assert math.isclose(math.prod(1+x['units_delta'] for x in trips),path[-1][0]/path[-1][1],abs_tol=1e-11)
    ans=dict(run=label,start=a,end=b,bp=bp,n=n,lag=lag,years=window,cycles=len(trips),won=sum(x['units_delta']>0 for x in trips),
             time_in=exposure/len(dates),paid_per_initial=cost,active=c[0],qqq=c[1],spy=c[2],mix=c[3],edge=c[0]-c[1],mix_edge=c[0]-c[3],
             dd=draw[0],dd_q=draw[1],dd_s=draw[2],dd_mix=draw[3],end_active=path[-1][0],end_q=path[-1][1])
    return ans,trips,record
def leaveout(run,trips):
    grouped=defaultdict(lambda:1.)
    for t in trips:grouped[t['cohort']]*=1+t['units_delta']
    best=max(trips,key=lambda x:x['units_delta'])
    rows=[]
    def add(k,factor):
        after=(run['end_active']/factor)**(1/run['years'])-1
        rows.append(dict(remove=k,factor=factor,cagr=after,edge=after-run['qqq']))
    add('best_single_'+best['exit'],1+best['units_delta'])
    for name,factor in sorted(grouped.items()):add(name,factor)
    add('2000-2009',math.prod(1+t['units_delta'] for t in trips if t['exit']<'2010'))
    return rows
def perm(run):
    a,b=run['start'],run['end'];f=run['bp']/1e4
    lookup=sch(2,0)
    days=[d for d in lookup if a<d<=b]
    flags=[state[lookup[d]] for d in days]
    # All rotations share the first day; no liquidation on last close.
    period=[Q[d][0] for d in days]+[Q[b][1]];rat=[y/x for x,y in zip(period,period[1:])]
    res=[]
    for j in range(len(flags)):
        states=flags[j:]+flags[:j];prev=False;v=Q[days[0]][0]/(Q[a][0]*(1+f));switches=0
        for flag,r in zip(states,rat):
            if flag!=prev:
                v*=1-f if flag else 1/(1+f)
                switches+=1
            if not flag:v*=r
            prev=flag
        res.append(dict(rotate_by=j,off_intervals=sum(states),switches=switches,final_off=int(prev),cagr=v**(1/run['years'])-1))
    assert abs(res[0]['cagr']-run['active'])<1e-12
    return res
def diagnostics():
    res=[];trips=[];track=[]
    for key,a,b,n,l,f in [('base','2000-01-01',CAP,2,0,5),('old','2000-01-01','2015-12-31',2,0,5),
                          ('recent','2016-01-01',CAP,2,0,5),('from07','2007-01-01',CAP,2,0,5),
                          ('from13','2013-05-15',CAP,2,0,5),('d3','2000-01-01',CAP,3,0,5),
                          ('fee20','2000-01-01',CAP,2,0,20),('lag','2000-01-01',CAP,2,1,5),
                          ('stress','2000-01-01',CAP,3,1,20)]:
        u,v,w=daily(key,a,b,f,n,l)
        res.append(u);trips.extend(v);track.extend(w)
        if key=='base':
            cut=leaveout(u,v);dump('leaveout',cut)
            rot=perm(u);dump('rotation',rot)
            print('main',u,'\nexclusion',cut)
            print('rank including tie',sum(x['cagr']>=rot[0]['cagr']-1e-10 for x in rot),len(rot))
    dump('us_runs',res);dump('us_roundtrips',trips);dump('us_month_end',track)
    print('US',[(x['run'],x['cycles'],x['won'],*[round(x[k]*100,2) for k in ['active','qqq','spy','mix','edge','dd','dd_q']]) for x in res])
if __name__=='__main__':diagnostics()
