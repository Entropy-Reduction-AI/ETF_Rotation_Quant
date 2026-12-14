"""Owner 问：A 股主题顶底都很尖，快的被收割、慢的吃不到反转，有没有专门的办法。
只做描述和对账，不试新规则：
A. 点名的主题和沪深300 的每一段大涨大跌有多“尖”，一段行情的 t 值是多少（指数口径，2016-01 → 2026-09）。
B. 正式检验里 v6 的 A 股名额在这些主题上实际的进出点，对照这一段的底和顶。
C. A 股这一腿“按信号进出”（K2A 的做法）对“仓位减半、一直在场”，同样平均仓位下各自的结果。
"""
import sqlite3, csv, numpy as np, pandas as pd
con = sqlite3.connect('data/market.sqlite')
END = '2026-09-30'
def px(code, start=None):
    f = pd.read_sql_query("select date, close from bars where code=? and adj='raw' and close>0 and date<=? order by date", con, params=(code, END))
    s = pd.Series(f.close.astype(float).values, pd.to_datetime(f.date)); s = s[~s.index.duplicated(keep='last')]
    return s.loc[start:] if start else s

NAMES = {'中证酒': '399987', '半导体材料设备': '931743', '全指半导体': 'H30184', '新能源汽车': '930997',
         '光伏产业': '931151', '创新药': '931152', '科创50': '000688', '沪深300全收益': 'H00300'}
THR = np.log(1 / 0.7)   # 从极值反向 30%（跌 30% 或涨 43%）算一次转折

def zigzag(s, thr=THR):
    """返回转折点 [(日期, 价格, '底'|'顶')]，最后一个是未确认的极值。"""
    l = np.log(s.values); piv = []; hi = lo = 0; direction = 0
    for i in range(1, len(l)):
        if direction >= 0 and l[i] > l[hi]: hi = i
        if direction <= 0 and l[i] < l[lo]: lo = i
        if direction == 0:
            if l[i] - l[lo] >= thr: piv.append((lo, '底')); direction = 1; hi = i
            elif l[hi] - l[i] >= thr: piv.append((hi, '顶')); direction = -1; lo = i
        elif direction == 1 and l[hi] - l[i] >= thr:
            piv.append((hi, '顶')); direction = -1; lo = i
        elif direction == -1 and l[i] - l[lo] >= thr:
            piv.append((lo, '底')); direction = 1; hi = i
    piv.append((hi if direction == 1 else lo, '顶' if direction == 1 else '底'))
    return [(s.index[i], s.values[i], k, i) for i, k in piv]

print('=== A. 每段行情有多尖（指数口径；从极值反向 30% 算转折）')
rows = []; PIV = {}
for nm, code in NAMES.items():
    s = px(code, '2016-01-01'); PIV[nm] = (s, zigzag(s)); lr = np.log(s).diff()
    p = PIV[nm][1]
    for (d0, v0, k0, i0), (d1, v1, k1, i1) in zip(p[:-1], p[1:]):
        T = i1 - i0; M = np.log(v1 / v0); sd = lr.iloc[i0 + 1:i1 + 1].std()
        first20 = np.log(s.values[min(i0 + 20, i1)] / v0) / M
        last20 = np.log(v1 / s.values[max(i1 - 20, i0)]) / M
        rows.append(dict(标的=nm, 段='涨' if M > 0 else '跌', 起=d0.date(), 止=d1.date(), 交易日=T, 涨跌幅=round((v1 / v0 - 1) * 100),
                         日波动=round(sd * 100, 2), t值=round(abs(M) / (sd * T ** .5), 2), 头20日占比=round(first20 * 100), 末20日占比=round(last20 * 100),
                         匀速时20日占比=round(2000 / T)))
A = pd.DataFrame(rows); print(A.to_string(index=False))
th = A[A.标的 != '沪深300全收益']
print('\n主题 %d 段：交易日中位 %d；t 值中位 %.2f（四分位 %.2f–%.2f）；涨段 %d 段涨幅中位 %+d%%，跌段 %d 段跌幅中位 %+d%%' % (
    len(th), th.交易日.median(), th.t值.median(), th.t值.quantile(.25), th.t值.quantile(.75),
    (th.段 == '涨').sum(), th[th.段 == '涨'].涨跌幅.median(), (th.段 == '跌').sum(), th[th.段 == '跌'].涨跌幅.median()))
print('主题：头 20 个交易日占整段的中位 %d%%，末 20 日 %d%%，匀速应占 %d%%' % (th.头20日占比.median(), th.末20日占比.median(), th.匀速时20日占比.median()))
up = th[th.段 == '涨']
print('主题涨段：见底后头 20 日占整段涨幅中位 %d%%，见顶前末 20 日 %d%%' % (up.头20日占比.median(), up.末20日占比.median()))
for z in (1.0, 1.5, 2.0):
    f = (z / th.t值) ** 2
    print('  门槛 z=%.1f：每一头要先放掉这段的 (z/t)^2，中位 %d%%；两头合计 %d%%' % (z, f.median() * 100, min(200, 2 * f.median() * 100)))
c3 = A[A.标的 == '沪深300全收益']
print('沪深300：%d 段，t 值中位 %.2f' % (len(c3), c3.t值.median()))
yrs = (pd.Timestamp(END) - pd.Timestamp('2016-01-01')).days / 365.25
print('转折次数/年：' + '，'.join(f"{nm} {((len(PIV[nm][1]) - 1) / ((pd.Timestamp(END) - PIV[nm][0].index[0]).days / 365.25)):.2f}" for nm in NAMES))

print('\n=== B. v6 A 股名额在这些主题上的实际进出，对照这段行情的底和顶')
pos = [r for r in csv.DictReader(open('results/v6/oneshot/supplement/positions-monthly.csv')) if r['名额'] == 'A股' and r['月份'] >= '2016']
KEY = {'theme-中证酒': '中证酒', 'theme-中证半导体材料设备主题': '半导体材料设备', 'theme-中证全指半导体产品与设备': '全指半导体',
       'theme-中证新能源汽车': '新能源汽车', 'theme-中证光伏产业': '光伏产业', 'theme-中证创新药产业': '创新药'}
dates = [pd.Timestamp(r['月份']) for r in pos]
held = {k: [k in [r[f'持有{i}'] for i in range(1, 7)] for r in pos] for k in KEY}
out = []
for k, nm in KEY.items():
    s, piv = PIV[nm]; h = held[k]; i = 0
    while i < len(h):
        if not h[i]: i += 1; continue
        j = i
        while j + 1 < len(h) and h[j + 1]: j += 1
        d_in = s.index[s.index.searchsorted(dates[i], 'right')]          # 信号日的下一个交易日
        d_out = s.index[min(s.index.searchsorted(dates[j + 1] if j + 1 < len(h) else pd.Timestamp(END), 'right'), len(s) - 1)]
        lows = [p for p in piv if p[2] == '底' and p[0] <= d_in]; t0 = lows[-1] if lows else None
        if t0 is not None:
            seg = s.loc[t0[0]:d_out]; pk = seg.idxmax()
            out.append(dict(主题=nm, 持有月数=j - i + 1, 底=t0[0].date(), 进=d_in.date(), 顶=pk.date(), 出=d_out.date(),
                            底到顶=round((s[pk] / t0[1] - 1) * 100), 进场前已涨=round((s[d_in] / t0[1] - 1) * 100),
                            持有期涨跌=round((s[d_out] / s[d_in] - 1) * 100), 顶到出场=round((s[d_out] / s[pk] - 1) * 100),
                            进场晚了几个月=round((d_in - t0[0]).days / 30.4, 1)))
        i = j + 1
B = pd.DataFrame(out); print(B.to_string(index=False))
big = B[B.持有月数 >= 3]
print('持有 ≥3 个月的 %d 段：进场前已涨中位 %+d%%，进场距底中位 %.0f 个月；持有期涨跌中位 %+d%%；顶到出场中位 %+d%%' % (
    len(big), big.进场前已涨.median(), big.进场晚了几个月.median(), big.持有期涨跌.median(), big.顶到出场.median()))
# 同一段行情会被多次持有重复计到，所以不按段加总，只报每次持有的中位数。

print('\n=== C. A 股这一腿：按信号进出 对 仓位减半一直在场（同样的平均仓位）')
df = pd.read_csv('results/v6/oneshot/returns-daily.csv', parse_dates=['date']).set_index('date')
m = (1 + df).groupby([df.index.year, df.index.month]).prod() - 1
m.index = pd.PeriodIndex([f'{y}-{mo:02d}' for y, mo in m.index], freq='M')
c, sp = m['沪深300全收益'], m['标普500全收益']; nd = (m['BM-同仓位'] - 0.4 * c - 0.3 * sp) / 0.3; us = 0.5 * sp + 0.5 * nd
a_ins = 2 * m['K2A'] - us
b10 = px('CBA04501'); b0 = px('CBA00601')
bond_d = pd.concat([b0.pct_change().loc[:'2007-12-31'], b10.pct_change().loc['2008-01-03':]]).reindex(df.index).fillna(0)
bond = (1 + bond_d).groupby([df.index.year, df.index.month]).prod() - 1; bond.index = m.index
half = 0.5 * c + 0.5 * bond
on = ((a_ins - c).abs() < 0.004).mean()
beta = np.polyfit(c, a_ins, 1)[0]
print('K2A 的 A 股腿：%.0f%% 的月份和沪深300 一样（满仓在场）；对沪深300 的月度斜率 %.2f' % (on * 100, beta))
ann = lambda r: (np.prod(1 + r) ** (12 / len(r)) - 1) * 100
def mdd(r):
    nav = pd.concat([pd.Series([1.0]), (1 + r).cumprod().reset_index(drop=True)]); return (nav / nav.cummax() - 1).min() * 100
legs = {'沪深300 一直满仓': c, '按信号进出（K2A 的 A 股腿）': a_ins, '一半沪深300 一半国债，一直在场': half, '10 年国债': bond}
print(pd.DataFrame({k: dict(**{f'{s}起': round(ann(r[s:]), 1) for s in ('2006-01', '2009-01', '2016-01')}, 最深回撤=round(mdd(r)), 年波动=round(r.std() * 12 ** .5 * 100)) for k, r in legs.items()}).T.to_string())
y = (1 + pd.DataFrame(legs)).groupby(c.index.year).prod() - 1
print((y * 100).round(0).astype(int).T.to_string())
print('--- 组合：美股 60% + A 股这一腿 40%，每月再平衡')
mix = {'A 股腿按信号进出': 0.6 * us + 0.4 * a_ins, 'A 股腿减半一直在场（20% 沪深300 + 20% 国债）': 0.6 * us + 0.4 * half,
       '各一半（20% 按信号 + 10% 沪深300 + 10% 国债）': 0.6 * us + 0.2 * a_ins + 0.2 * half, 'A 股腿满仓不防': 0.6 * us + 0.4 * c}
print(pd.DataFrame({k: dict(**{f'{s}起': round(ann(r[s:]), 1) for s in ('2006-01', '2009-01', '2016-01')}, 最深回撤=round(mdd(r), 1), 最低剩万=round(100 + mdd(r), 1),
                               **{f'{yy}年': round(((1 + r[str(yy)]).prod() - 1) * 100) for yy in (2008, 2009, 2019, 2024)}) for k, r in mix.items()}).T.to_string())
dd = df['沪深300全收益']
for a, b in [('2024-09-23', '2024-10-08'), ('2019-01-03', '2019-03-07'), ('2008-11-04', '2008-12-04'), ('2020-03-23', '2020-07-09'), ('2014-11-20', '2014-12-31')]:
    seg = dd.loc[a:b].iloc[1:]; print(f'沪深300全收益 {a} 收盘后 → {b}：{len(seg)} 个交易日 {((1 + seg).prod() - 1) * 100:+.0f}%')

print('\n=== D. 这种“尖”和随机游走分得开吗：把每个主题自己的日涨跌打乱顺序（总涨幅、波动都不变），同样标底和顶，重复 300 轮')
THEMES = [k for k in NAMES if k != '沪深300全收益']
def leg_stats(logret):
    l = np.concatenate([[0.0], np.cumsum(logret)]); s = pd.Series(np.exp(l)); p = zigzag(s); out = []
    for (_, v0, _, i0), (_, v1, _, i1) in zip(p[:-1], p[1:]):
        T = i1 - i0; M = np.log(v1 / v0); sd = np.std(logret[i0:i1], ddof=1) if T > 2 else np.nan
        out.append((T, abs(M) / (sd * T ** .5) if T > 2 else np.nan, np.log(s.values[min(i0 + 20, i1)] / v0) / M, np.log(v1 / s.values[max(i1 - 20, i0)]) / M, M))
    return out
def pooled(series_list):
    legs = [x for lr in series_list for x in leg_stats(lr)]; a = np.array(legs, float); n_days = sum(len(lr) for lr in series_list)
    return dict(每年转折=len(a) / (n_days / 243), 一段多少天=np.nanmedian(a[:, 0]), t值=np.nanmedian(a[:, 1]), 头20日占比=100 * np.nanmedian(a[:, 2]), 末20日占比=100 * np.nanmedian(a[:, 3]),
                涨段涨幅=100 * (np.exp(np.median(a[a[:, 4] > 0, 4])) - 1), 跌段跌幅=100 * (np.exp(np.median(a[a[:, 4] < 0, 4])) - 1))
real = [np.log(PIV[nm][0]).diff().dropna().values for nm in THEMES]
act = pooled(real); rng = np.random.default_rng(20261207); sims = []
for _ in range(300):
    sims.append(pooled([rng.permutation(lr) for lr in real]))
S = pd.DataFrame(sims)
D = pd.DataFrame({'实际': act, '打乱后均值': S.mean(), '打乱后5%': S.quantile(.05), '打乱后95%': S.quantile(.95), '实际排在打乱的百分位': {k: (S[k] < act[k]).mean() * 100 for k in act}}).round(2)
print(D.to_string())
# 保留波动聚集：只打乱涨跌的正负号的顺序，幅度的先后不变
sims2 = []
for _ in range(300):
    sims2.append(pooled([np.abs(lr) * rng.permutation(np.sign(lr)) for lr in real]))
S2 = pd.DataFrame(sims2)
print('只打乱正负号（保留波动聚集）：' + '；'.join(f"{k} 实际 {act[k]:.2f} 对 {S2[k].mean():.2f}（百分位 {(S2[k] < act[k]).mean() * 100:.0f}）" for k in act))

print('\n--- D 续：涨段、跌段分开看头 20 日和末 20 日（实际 对 打乱顺序）')
def split(series_list):
    a = np.array([x for lr in series_list for x in leg_stats(lr)], float); u, d = a[a[:, 4] > 0], a[a[:, 4] < 0]
    return dict(涨段_见底后头20日=100 * np.nanmedian(u[:, 2]), 涨段_见顶前末20日=100 * np.nanmedian(u[:, 3]), 跌段_见顶后头20日=100 * np.nanmedian(d[:, 2]), 跌段_见底前末20日=100 * np.nanmedian(d[:, 3]),
                涨段天数=np.median(u[:, 0]), 跌段天数=np.median(d[:, 0]), 涨段t=np.nanmedian(u[:, 1]), 跌段t=np.nanmedian(d[:, 1]))
act2 = split(real); rng = np.random.default_rng(20261208)
S3 = pd.DataFrame([split([rng.permutation(lr) for lr in real]) for _ in range(300)])
print(pd.DataFrame({'实际': act2, '打乱后均值': S3.mean(), '打乱后5%': S3.quantile(.05), '打乱后95%': S3.quantile(.95), '百分位': {k: (S3[k] < act2[k]).mean() * 100 for k in act2}}).round(1).to_string())
# 换一个转折门槛看结论稳不稳：反向 20%、40%
for cut in (0.8, 0.6):
    thr_bak = THR; globals()['THR'] = np.log(1 / cut)
    zz = zigzag.__defaults__; zigzag.__defaults__ = (np.log(1 / cut),)
    a_ = pooled(real); s_ = pd.DataFrame([pooled([rng.permutation(lr) for lr in real]) for _ in range(200)])
    print(f'转折门槛改为反向 {round((1 - cut) * 100)}%：' + '；'.join(f"{k} {a_[k]:.1f} 对 {s_[k].mean():.1f}（百分位 {(s_[k] < a_[k]).mean() * 100:.0f}）" for k in ('一段多少天', 't值', '头20日占比', '末20日占比')))
    zigzag.__defaults__ = zz

print('\n--- D 稳健性：去掉全指半导体（和半导体材料设备几乎同一条线），其余 6 个指数')
six = [np.log(PIV[nm][0]).diff().dropna().values for nm in THEMES if nm != '全指半导体']
a6 = split(six); rng = np.random.default_rng(20261209)
S6 = pd.DataFrame([split([rng.permutation(lr) for lr in six]) for _ in range(300)])
print(pd.DataFrame({'实际': a6, '打乱后均值': S6.mean(), '百分位': {k: (S6[k] < a6[k]).mean() * 100 for k in a6}}).round(1).to_string())
bottoms = sorted({p[0].strftime('%Y-%m') for nm in THEMES for p in PIV[nm][1][:-1] if p[2] == '底'})
tops = sorted({p[0].strftime('%Y-%m') for nm in THEMES for p in PIV[nm][1][:-1] if p[2] == '顶'})
print('7 个指数的底落在这些月份：', ' '.join(bottoms), f'（{len(bottoms)} 个不同月份）')
print('7 个指数的顶落在这些月份：', ' '.join(tops), f'（{len(tops)} 个不同月份）')
cc = pd.DataFrame({nm: np.log(PIV[nm][0]).diff() for nm in THEMES}).loc['2020-01-01':].corr()
print('2020 年起日收益两两相关的均值 %.2f；两个半导体指数 %.2f' % (cc.values[np.triu_indices(len(cc), 1)].mean(), cc.loc['半导体材料设备', '全指半导体']))
