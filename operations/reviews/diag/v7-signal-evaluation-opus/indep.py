"""Independent recompute: pair.csv from own SQL, state quadrants & BM from own code, own block bootstrap."""
import sqlite3, csv, sys, numpy as np
DB=sys.argv[1]; R=sys.argv[2]
db=sqlite3.connect(f"file:{DB}?mode=ro&immutable=1",uri=True)
# own calendar: dates where 513500 traded (not the calendar table)
def raw(c,a,b): return dict(db.execute("select date,close from bars where code=? and adj='raw' and date between ? and ?",(c,a,b)))
s5,s1=raw('513500','2023-11-01','2026-09-30'),raw('513100','2023-11-01','2026-09-30')
d=sorted(set(s5)&set(s1)); firsts=[]
for x in d:
    if x>='2023-12-01' and (not firsts or x[:7]!=firsts[-1][:7]): firsts.append(x)
firsts.append('2026-09-30')
mine=[(a,b,s5[b]/s5[a]-1,s1[b]/s1[a]-1) for a,b in zip(firsts,firsts[1:])]
ref=list(csv.reader(open(f"{R}/pair.csv")))[1:]
dif=max(abs(m[2]-float(r[2]))+abs(m[3]-float(r[3])) for m,r in zip(mine,ref))
print("pair rows",len(mine),len(ref),"dates equal",[m[:2] for m in mine]==[tuple(r[:2]) for r in ref],"max abs diff",dif)
w=sum(m[2]>m[3] for m in mine); print("SPX wins",w,"of",len(mine))
# hfq total-return check for the same window: do qfq/hfq rows exist?
for c in ('513500','513100'):
    print(c, db.execute("select adj,count(*),min(date),max(date) from bars where code=? and date between '2023-12-01' and '2026-09-30' group by adj",(c,)).fetchall())
# states
rows=list(csv.reader(open(f"{R}/rank-ic.csv")))[1:]
g=[r for r in rows if r[7] and r[8]]
x=np.array([float(r[7]) for r in g]); y=np.array([float(r[8]) for r in g]); z=np.array([float(r[6]) for r in g])
st=(x>0)*2+(y>0); print("quadrants",np.bincount(st), "means",[round(z[st==i].mean(),6) for i in range(4)])
ov=sum(b[0]<a[1] for a,b in zip(g,g[1:])); print("overlaps",ov)
# Own bootstrap: circular blocks, 12, 5 seeds
for seed in (1,2,3):
    rng=np.random.default_rng(seed); n=len(z); out=[]
    for _ in range(4000):
        idx=np.concatenate([(s+np.arange(12))%n for s in rng.integers(0,n,9)])[:n]
        out.append([z[idx][st[idx]==i].mean() for i in range(4)])
    print("seed",seed,np.round(np.nanquantile(np.array(out),[.025,.975],axis=0),3).tolist())
# group difference ++ minus -+ (the only kind of claim that would switch), bootstrap
rng=np.random.default_rng(7); n=len(z); dd=[]
for _ in range(4000):
    idx=np.concatenate([(s+np.arange(12))%n for s in rng.integers(0,n,9)])[:n]
    a=z[idx][st[idx]==3]; b=z[idx][st[idx]<3]
    dd.append(a.mean()-b.mean())
print("++ minus others",round(z[st==3].mean()-z[st<3].mean(),4),np.round(np.quantile(dd,[.025,.975]),3))
