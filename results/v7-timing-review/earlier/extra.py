from trial import *
if __name__!='__main__':raise SystemExit()
# Individual interval accounting and exhaustive maps. No historical inputs after Sep 2026.
cost=.0005; factor=(1-cost)/(1+cost)
alls=[];evs=[];prem=[]
def rates(s,day):return tr[s][day][3]/nav[s][day]-1
def nextday(d):return CN[right(CN,d)]
for s in basket:
 for d0 in dict.fromkeys([joint,ipos[s]]):
  prem.append([s,d0,cap,100*(tr[s][cap][3]/tr[s][d0][3]-1),100*(nav[s][cap]/nav[s][d0]-1),100*rates(s,d0),100*rates(s,cap)])
 for source in ['X',s]:
  dates=sorted(clock(source))
  intervals=[(d,dates[i+1]) for i,d in enumerate(dates) if d>=joint and clock(source)[d][6]]
  for start,stop in intervals:
   evs.append([s,source,start,stop,*[100*(ratio-1) for ratio in [
   tr[s][stop][0]/tr[s][start][0],tr[s][stop][3]/tr[s][start][3],nav[s][stop]/nav[s][start],
   tr[s][nextday(stop)][0]/tr[s][nextday(start)][0],tr[s][stop][2]/tr[s][start][1],tr[s][stop][1]/tr[s][start][2]]]])
  for how in ('open','close','nav','delay','best','worst'):
   def ratio(a,b):
    if how=='nav':return nav[s][b]/nav[s][a]
    if how=='delay':a,b=nextday(a),nextday(b)
    ix={'open':(0,0),'close':(3,3),'best':(1,2),'worst':(2,1),'delay':(0,0)}[how]
    return tr[s][b][ix[1]]/tr[s][a][ix[0]]
   for choices in itertools.product((0,1),repeat=len(intervals)):
    runs=[]
    for take,(l,r) in zip(choices,intervals):
     if not take:continue
     if runs and runs[-1][1]==l:runs[-1][1]=r
     else:runs.append([l,r])
    rel=math.prod(factor/ratio(a,b) for a,b in runs)
    alls.append([s,source,how,''.join(map(str,choices)),len(runs),(rel-1)*100])
   if source=='X':
    z=[x for x in alls if x[:3]==[s,source,how] and x[4]]
    assert len(z)==7
    if how in ('open','close','nav'):assert max(x[-1] for x in z)<0
    print(s,how,'best relative excluding all-in',round(max(x[-1] for x in z),3),'winner',max(z,key=lambda x:x[-1])[3])
export('upper','资产 价格信号 口径 空仓掩码 往返次数 比单持多百分比',alls)
export('weak','资产 价格信号 起日 止日 开盘涨幅 收盘涨幅 净值涨幅 延迟开盘涨幅 最有利涨幅 最不利涨幅',evs)
export('prem','资产 起日 止日 场价收盘累计涨幅 净值累计涨幅 起点表观溢价 终点表观溢价',prem)
# Additional historical mechanisms. Same QQQ gate for every ticker. 
xlfile=Path('XLK.csv')
assert sha(xlfile)=='1a1f627e630a7c77afedcf730117be54fbe272e395344dd64301eac88e8c0f4b'
xl={}
for r in csv.DictReader(xlfile.open()):
 if r['date']<='2023-04-13':xl[r['date']]=(float(r['open'])*float(r['adjclose'])/float(r['close']),float(r['adjclose']))
assets={'QQQ':{d:(row[0],row[3]) for d,row in q.items()},'XLK':xl,'SOX':{d:(o,c) for d,(o,h,l,c) in raw('SOX').items() if o and c}}
hrows=[];rem=[];records=[]
for a in ['2000-01-03','2007-01-03',ipos[N]]:
 for end in ['2023-04-13',cap]:
  for code,prices in assets.items():
   if code!='QQQ' and end==cap:continue
   for method in 'ABCD':
    times=[d for d in clock('Q') if a<d<=end]
    assert all(d in prices for d in times)
    risk=signal('Q',method,'own')
    base=prices[end][1]/prices[a][0]/(1+cost)
    ratios=[];beg=None
    assert risk[max([d for d in risk if d<=a])]
    for day in times:
     if not risk[day] and not beg:beg=day
     elif risk[day] and beg:
      r=factor*prices[beg][0]/prices[day][0];ratios.append([beg,day,r])
      records.append([a,end,code,method,beg,day,(r-1)*100])
      beg=None
    assert beg is None
    yr=delta(a,end)/365.2425
    final=base*math.prod(r[-1] for r in ratios)
    annual=lambda z:100*(z**(1/yr)-1)
    hrows.append([a,end,code,method,annual(final),annual(base),annual(final)-annual(base),sum(x[-1]>1 for x in ratios),len(ratios)])
    if code=='QQQ':
     assert abs(account('Q',method,a,end)[0]-final*100)<.00001
    if method=='D' and code=='QQQ':
     # Preceding month-end high; episode runs until recovery or sample end. Remove log contribution to relative return, time held fixed.
     exit_groups=defaultdict(list);peak=0;under=False
     for m,(md,val) in mx['Q'].items():
      if md>=end:break
      if val>=peak:
       peak=val;peakday=md;under=False
      elif not under:anchor=peakday;under=True
      for fr,to,ratio in ratios:
       if clock('Q')[fr][1]==m:
        assert under
        exit_groups[anchor].append((fr,to,ratio))
     assert sum(map(len,exit_groups.values()))==len(ratios)
     for anchor,runs in exit_groups.items():
      f=math.prod(x[-1] for x in runs)
      rem.append([a,end,anchor,runs[0][0],runs[-1][1],len(runs),100*(f-1),annual(final/f),annual(base),annual(final/f)-annual(base)])
export('external','起日 止日 标的 规则 年化 单持年化 年化差 赢次 往返次数',hrows)
export('external_roundtrips','起日 止日 标的 规则 卖出 买回 增减份额百分比',records)
export('QQQ_remove','起日 止日 前峰 首次避险 最后回补 次数 该组累计增份额百分比 该组贡献归零年化 单持年化 归零后净超额',rem)
print('done',len(alls))

