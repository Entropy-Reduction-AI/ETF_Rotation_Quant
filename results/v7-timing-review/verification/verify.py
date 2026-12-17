"""Self-contained second calculation without source feeds, standard library only."""
from pathlib import Path
import csv,hashlib,itertools,math,sys,json
if not __debug__: raise ValueError("Please run without -O")
from datetime import date
D=Path(__file__).resolve().parent
C=Path(sys.argv[1]) if len(sys.argv)>1 else D/'checks'
if (D/'manifest.json').exists():
    for file,digest in json.loads((D/'manifest.json').read_text()).items():
        assert hashlib.sha256((D/file).read_bytes()).hexdigest()==digest,file
    print('PASS 00  package file fingerprints')
def load(name):
    with open(C/(name+'.csv'),encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
def eq(x,y):
    assert math.isclose(float(x),float(y),rel_tol=1e-9,abs_tol=1e-11),(x,y)
def prod(rows,fn):return math.prod(fn(r) for r in rows)
assert hashlib.sha256((D/'00_试算前约定.md').read_bytes()).hexdigest()=='4cd9cf808e6f54d62ce15fc1145f54094d6e1f2c2ef4f5776a85bc5a9a02f3c4'
paper=load('paper_months');assert len(paper)==357
for s in load('paper_summary'):
    lines=[x for x in paper if x['month']>=s['first']]
    assert len(lines)==int(s['n'])
    wealth=prod(lines,lambda r:1+float(r[s['asset']]))
    eq(wealth,s['end']);eq(wealth**(12/len(lines))-1,s['cagr'])
for r in paper:
    eq(r['cash_path'],(1-int(r['off']))*float(r['spy']))
    eq(r['bond_path'],float(r['cash_path'])+float(r['defensive_contrib']))
    assert r['eq_date']==r['bond_date']
assert [(r['month'],r['off']) for r in paper if r['month'] in ('2003-02','2009-02','2020-04')]==[('2003-02','0'),('2009-02','0'),('2020-04','1')]
assert sum(int(r['off']) for r in paper if r['month'][:4]=='2022')==0
assert sum(int(r['switch']) for r in paper)==24
assert sum(int(r['off']) for r in paper)==58
ctrl=load('control_switch')
assert [x['day'] for x in ctrl]==['2022-02-01','2023-02-01','2025-04-01','2025-06-02','2026-04-01','2026-05-01']
assert [round(float(x['open']),2) for x in ctrl]==[364.43,294.41,467.30,517.24,581.48,669.16]
y=next(x for x in load('control_summary') if x['entry']=='open')
eq(float(y['hold'])*prod(ctrl,lambda x:float(x['open'])**(1 if x['side']=='out' else -1)),y['active'])
assert round(float(y['hold']))==18657 and round(float(y['active']))==18130
print('PASS 01  357 months, stock/cash/bond attribution and 6 published QQQ decisions')
tr=load('us_roundtrips');us=load('us_runs')
for r in us:
    pairs=[x for x in tr if x['run']==r['run']]
    assert len(pairs)==int(r['cycles'])
    yrs=(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days/365.2425
    cash=1;btc=float(r['bp'])*.0001;last=r['start']
    for v in pairs:
        assert v['exit_obs']<v['in_obs']<v['back'] and last<v['exit']<v['back']
        for obs,trade in [('exit_obs','exit'),('in_obs','back')]:
            a=date.fromisoformat(v[trade]);b=date.fromisoformat(v[obs])
            assert (a.year-b.year)*12+a.month-b.month==1+int(r['lag'])
        last=v['back']
        ratio=(1-btc)/(1+btc)/(1+float(v['held_return']))
        eq(ratio,1+float(v['units_delta']));cash*=ratio
    eq(cash*float(r['end_q']),r['end_active'])
    eq(math.exp(math.log(cash)/yrs)*(1+float(r['qqq']))-1,r['active'])
    marks=[x for x in load('us_month_end') if x['run']==r['run']]
    for k in ['active','qqq','spy','mix']:eq(float(marks[-1][k])**(1/yrs)-1,r[k])
    print('PASS   ',r['run'],len(pairs),'round trips',round(float(r['active'])*100,3),'vs',round(float(r['qqq'])*100,3))
base=us[0];b=[x for x in tr if x['run']=='base']
for r in load('leaveout'):
    s=r['remove']
    arr=[v for v in b if not (v['cohort']==s or s.endswith(v['exit']) or (s=='2000-2009' and v['exit']<'2010'))]
    f=prod(arr,lambda v:1+float(v['units_delta']))
    eq((1+float(base['qqq']))*f**(1/float(base['years']))-1,r['cagr'])
rot=load('rotation');eq(rot[0]['cagr'],base['active']);assert len({v['off_intervals'] for v in rot})==1
assert len(rot)==321 and sum(float(x['cagr'])>=float(rot[0]['cagr'])-1e-10 for x in rot)==12
print('PASS 02  terminal wealth, fees, event removal, rotation rank')
for y in ('recent','from13'):
    r=next(x for x in us if x['run']==y)
    trips=[x for x in tr if x['run']==y]
    def end(subset):return math.prod(1+float(t['units_delta'])*a for t,a in zip(trips,subset))
    best=max(end(w) for w in itertools.product([0,1],repeat=len(trips)))
    print('Post-hoc upper bound, fixed whole trips only',y,round(100*((1+float(r['qqq']))*best**(1/float(r['years']))-1),4),'%')
if (C/'cn_calendar.csv').exists():
    assert [int(x['exit_count']) for x in load('cn_calendar')]==[3,3,0,0]
    print('PASS 03  domestic counts only, no realized local profit asserted')
print('Only arithmetic is verified from exports. Source checks require raw data.')
if (C/'secondary_spy.csv').exists():
    assert hashlib.sha256((D/'01_第二篇对照约定.md').read_bytes()).hexdigest()=='1598051b44b73b032beee121b02170d8da52fd54a81ba297822242cef7f37852'
    annual=load('secondary_annual')
    assert sum(int(x['months']) for x in annual)==1106
    for row in load('secondary_paper'):
        k=row['name'];a=sum(float(x[k]) for x in annual)*12/1106
        eq(a,row['ann_log']);eq(math.expm1(a),row['cagr'])
    for x in load('secondary_spy'):
        periods=[y for y in load('secondary_events') if y['start']==x['start'][:7]]
        f=prod(periods,lambda y:(1 if int(y['initial']) else .9995/1.0005)/(1+float(y['stock'])))
        eq(f*float(x['baseline_final']),x['active_final'])
        eq(float(x['active_final'])**(1/float(x['t']))-1,x['active'])
    print('PASS 04  secondary annual aggregation and fixed SPY exits')
