# V7 第 1–5 轮独立复审（Opus）｜规划可复现，暂不投入开发；W 的择时比扩大选择更值得查

## Metadata

- Project: ETF_Rotation_Quant
- Task: v7-action-value-plan · 独立复审
- Date: 2026-12-17（Asia/Taipei）
- Owner: L. Loric
- Reviewer: Claude（Claude Code）
- Route: review-only
- Source of truth: [AGENTS.md](../../AGENTS.md)、[D38 设计评审细则](../../docs/reference/strategy-design-review.md)
- 评审版本：[839eeac](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/tree/839eeacb411d394494cab77a2770da56383652f0/operations/planning)（PR #408 分支），按其中的[独立复审委托](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/839eeacb411d394494cab77a2770da56383652f0/operations/planning/2026-12-17-v7-independent-review.md)执行。行情库为 LFS 真文件，SHA256 `0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8`。
- 已接触范围：上一轮（#409）看过第 1 轮的境内目标统计；本轮读第 4、5 轮数字前先写下预测（见文末）。未读 Neon 本轮意见，未读取 20 个分仓期的后续收益，未改业务代码与数据库。

## 三句话

1. **第一处会改变结论的错误在第 4 轮 B。** 外部样本里动态组合的平均行业权重只有 49%，静态偏重项约等于 0。所以“相对固定 75% 区间跨零”测的是 1928–2005 年 BusEq 平均跑赢市场，不是“择时不存在”。择时协方差项在 12、10、30 三种行业划分下都为正，区间都不含零。
2. **最有价值的新证据有两条。** 一是第 4 轮 A 的费前符号随行业划分翻转（12 行业 −44、10 行业 +20、30 行业 −24 基点），不能作为“留第二”的证据。二是信号日可见的溢价：“留第二”路径 C 在溢价收敛压力下比 R 每年多背约 1.0 个账户点，大于它省下的 0.264 点费用。
3. **停止起草 R 扩大选择和“留第二”的规则；保留 W−P 的静态与择时拆分作为唯一继续的研究线。** 159509 相对普通纳指只做按净值计的机制检查。

## 五轮结论

| 轮 | 结论 | 依据 | 影响 |
| --- | --- | --- | --- |
| 1 对照 | **成立** | 用另一位作者写的 D56 原引擎（`scripts/preflight_v7/sixth.py` 的 `run_sleeve`，只换成纯 ETF 载体）独立重建 W、R：W 的 515 条与 domestic.py **全部一致**，R 有 509 条一致。分母 3,964、3,129、1,544，以及 0.9 核心、同卫星的口径，经 round5.py 断言和手算复核均成立 | 无 |
| 2 载体 | **需修正** | R 不一致的 6 条全是 159529，起止 2025-02-18 至 08-21，原因是消费信号从 XLY 改为 SP5CSSUP，规划已披露。时滞（指数 T−1、净值 T−2）、流动性、门槛、去重的实现与描述一致，两套美元汇率在共同日期上完全相同。**盲区**：R 四次在 159529 溢价 +17.0% 至 +27.8% 时买入（2025-03-31、04-08、05-26、06-16），相对它自身 60 日中位数的偏离只有 −16.2 至 +2.2 点，D40 的相对 5 点规则不会拦下 | 消费尖峰没有被现有溢价规则识别，需要一条绝对溢价或相对卖出方溢价的检查 |
| 3 递推 | **成立** | domestic.py 六个输出哈希在我这里逐一复现（Python 3.13）。round5.py 的全部断言通过：22/41/29 笔、逐只基金的买卖腿、38 个窗口前分仓日、3,926 对 3,964 的切窗 | 无 |
| 4 外证 | **需修正** | 我另写实现（`myext.py`，附后），与第 4 轮全部数值逐位一致，自助区间也一致，说明代码无误。但 A 的费前符号依赖行业划分，B 的解读用错了对照，见下节 | A 只能说明“费用重要”；B 支持择时机制，但不能迁移到境内 |
| 5 预测 | **需修正** | 门槛算术全部成立：0.418、0.902、1.18、5.36、10.85、1.87、6.69。但“溢价记 0”漏了一个量级更大的压力项，见下节 | “少换省费”在溢价压力下反向；R−W 的历史诊断会被溢价主导 |

## 第 4 轮：三种行业划分的复算

同一约定（t−12 至 t−2 复合、跳 t−1、上一榜首恰为第二、单月配对、区块重抽 10,000 次、种子 408），只换行业表。12 行业为原约定表；10 行业取仓库 #406 的同版 ZIP；30 行业为本次从 French 官网下载。B 的集中行业依次为 BusEq、HiTec、BusEq。单位为每月基点。

| 指标 | 12 行业（原约定） | 10 行业 | 30 行业 | 结论 |
| --- | ---: | ---: | ---: | --- |
| A 事件数 | 146 | 154 | 155 | — |
| A 换减留 · 零费 | −44.2 [−113.6, 16.9] | **+19.7** [−33.8, 75.4] | −24.1 [−150.7, 84.9] | **费前符号不稳** |
| A 换减留 · 单边 20 | −84.4 [−153.7, −23.4] | −20.7 [−74.2, 35.0] | −64.6 [−191.0, 43.9] | 只有原表区间全负 |
| B 平均倾斜 | −0.14 | −0.21 | +0.40 | 静态项约为 0 |
| B 切换时点 | 11.1 [0.2, 19.4] | 11.9 [1.4, 20.2] | 16.9 [7.4, 27.8] | **三表都为正，区间不含零** |
| B 相对 75% | 6.7 [−2.8, 16.0] | 7.9 [−1.1, 16.9] | 12.7 [3.4, 24.7] | 差值取决于该行业平均是否跑赢 |

**A。** 换后多付的两腿费用（单边 20 基点时约 40 基点）是唯一稳的部分。另外，单月期末双方都变现，等于默认“留下”永远省掉这两腿；而境内 C 一般只是晚换几期。所以这个数会高估少换的价值。下一版若要用外部证据，应按境内规则配对：原仓留到跌出前二为止，两边都持有到同一终点。

**B。** 境内 W 的平均纳指目标是 78.8%，外部样本只有 49%。所以外部结果不能拿来区分“偏重纳指”和“择时”。它能说明的是：在约 80 年的美国数据里，按 12−1 在一个集中行业和市场之间切换，确实有正的时点协方差，这一点不依赖行业划分。参考量级：BusEq 减市场的月差标准差为 3.62%（1928–2005），纳指减标普为 4.41%（2000–2015，只算波动）。两者同一量级，境内这一对在结构上不吃亏。

**换成钱：仅支持机制。** 若硬按同比例迁移，作为上限示意：择时项 11–17 基点/月，相对各半折合每年 1.3–2.0 点；乘 0.9 核心、打五折后约 0.6–0.9 个账户点，再扣 W 在 20 基点下的 0.484 点，只剩约 0.1–0.4 点。即使迁移成立，也够不到 1 点线。

## 第 5 轮：溢价不是 0

只取信号日 T 当时可见的数据：T 日收盘价除以估值日不晚于 T−2 的单位净值。对每笔拟换仓计算“买入方溢价减卖出方溢价”。不读任何持有期收益。压力假设：各持仓溢价最终收敛到同一水平（规划第五节已列的“归零”情景）。

| 路径 | 拟换仓笔数 | Σ(买入溢价 − 卖出溢价)，分仓点 | 单笔差 ≥ 10 点的笔数 | 收敛压力下的账户点/年 |
| --- | ---: | ---: | ---: | ---: |
| W | 22 | −3.63 | 0 | 基准 |
| R | 41 | −2.54 | 18 | R−W **+0.06** |
| C（留第二） | 29 | +15.63 | 9 | C−W **+1.06**，C−R **+1.00** |

- **R−W 的均值不受影响，方差被溢价主导。** R 有 18 笔单次溢价差超过 10 点。按每份 22.5% 计，一笔 20 点的差就是约 4.5 个账户点的一次性损益，相当于 R−W 年费用预算的十倍以上。这一窗口里按场价测得的 R−W，主要会是溢价的结果。
- **“留第二”省费的方向在溢价压力下反转。** R 独有的 15 笔换仓里，多笔是在 159509 溢价 +14% 至 +25% 时卖出、换成平价附近的 159502（例如 2026-01-16、07-21、07-31）。C 不做这些换仓，于是背着高溢价继续持有。C 每年省 0.066–0.264 点费用，但收敛压力下要多付约 1.0 点。
- **留一例、否一例，都是当时可知的。** 应保留：2026-01-16 卖 159509（溢价 +19.95%）、买 159502（−0.60%）。应否决：2025-05-26 卖 513850（+0.08%）、买 159529（+27.84%），而 D40 的相对规则只看到 +2.22 点偏离。
- 预测表的“溢价”一行应改为：基准 0、压力情景单列 R−W +0.06、C−R +1.00 点/年，并注明单笔波动的量级。

## 另一项研究建议

**先把 W−P 拆成静态偏重和择时，再谈扩大选择。** 理由有三。外部择时机制在三种划分下都稳；W 只用两只宽基，指数历史长、溢价干扰小；R 的四年窗口被溢价主导，第 5 轮自己也算出 t≈2 需要约 10 点。

最短取证方案：
- 样本：纳指 100 与标普 500 指数，2000–2015（只作一致性），另找两个以上市场的“集中指数对宽基”配对（例如日本、欧洲的科技或成长指数对本国宽基）。
- 对照：各半；固定偏重，权重取动态组合在同一样本内的平均权重；单持。
- 分解：按第 4 轮 B 的 `E[(w−E[w])d]`。
- 成本：单边 20 基点。
- 否定条件：在两个以上新市场里，择时项区间含零或跨段翻号，就停止 W 的择时主张。
- 门槛：若折半后择时项低于每年约 1.1 点（W 的 0.484 点费用除以 0.45），就不值得为 W 写规则。

## 两个判断

- **规划是否可靠：可靠。** 第 1–5 轮的数字和代码我都能从原始输入独立复现；两处需修正的是解读（第 4 轮 B）和遗漏的压力项（第 5 轮溢价），不是计算错误。
- **是否已有理由投入开发：没有。** R 扩大选择和“留第二”都没有可信的正贡献下界，而且境内证据被溢价主导；W 的择时只有外部机制支持。

## 预测与实际（看数字前写下）

| 项 | 我的预测 | 实际（12 行业） | 偏差 |
| --- | --- | --- | --- |
| A 费前 | 约 0，区间 [−15, +25] 基点 | −44.2 | 点估计偏离，但三表符号不一，与“噪声”一致 |
| A 单边 20 | −20 至 −50 | −84.4 | 低估了原表的负值 |
| B 择时项 | ≤ 5 基点，可能跨段翻号 | 11.1，两段同号 | **我错了**：择时项比预期稳 |

<details>
<summary>复算路径</summary>

- 境内：按第 4 轮附件第六节提取 `domestic.py`，配上 LFS 行情库和 `sp5.csv`（SHA256 `e3761c88…f56f0b`）运行。r4 六个输出哈希与附件一致。`round5.py` 断言全过。
- 独立引擎：在 `6f30855` 的 `scripts/preflight_v7/` 下（pandas 2.2.3、numpy 2.3.5），把 SOX、DWRTF、XLK、XLV、XLE 移出 `an.CARRIERS`，SPX→513500、NDX→513100、DJIA→513400、NBI→513290、XLY→159529；`EXTRA` 中 SPSIBI→159502、SPSIOP→159518/513350，DJSOEP、IXY 置空。对四个 phase 分别跑 `sx.run_sleeve(m, '2016-01-04', top=1, cols=sx.us_cols(m))`（R）和 `cols=['SPX','NDX']`（W），再与 domestic.py 的 `paths` 逐行比对。
- French：12 行业 ZIP `3b8d703f…2e7c`、三因子 ZIP `f1a8f8fb…029ba`、Siccodes12 `d801141a…fafff`，均与更正记录一致。10 行业 ZIP `33f09b68…bad1`（#406）。30 行业 ZIP `8a31da81e7c9b2857a7ab3c2c73a1b75fdea094793e56eecaa45ec3cdfa1b0cd`（2026-12-17 下载）。运行 `python -I myext.py <行业表.csv> F-F_Research_Data_Factors.csv <集中行业列>`。
- 溢价：在 round5.py 的工作目录运行 `python -I premium_stress.py`。

```python
# myext.py — reviewer's independent implementation of R4 A/B
import sys, numpy as np
def first_monthly(path):
    hdr, rows = None, []
    for l in open(path, encoding='latin-1').read().splitlines():
        p = [x.strip() for x in l.split(',')]
        if hdr is None:
            if len(p) > 2 and p[0] == '' and all(p[1:]): hdr = p[1:]
        elif len(p[0]) == 6 and p[0].isdigit(): rows.append((int(p[0]), [float(x) for x in p[1:]]))
        elif rows: break
    return hdr, rows
ih, ir = first_monthly(sys.argv[1]); fh, fr = first_monthly(sys.argv[2]); col = sys.argv[3]
ir = [(m, v) for m, v in ir if 192607 <= m <= 200512]; fr = {m: v for m, v in fr if 192607 <= m <= 200512}
months = [m for m, _ in ir]; R = np.array([v for _, v in ir]) / 100; K = len(ih)
assert len(months) == 954 and (R > -0.99).all()
mkt = np.array([(fr[m][fh.index('Mkt-RF')] + fr[m][fh.index('RF')]) / 100 for m in months])
score = lambda i, j: np.prod(1 + R[i:j + 1], axis=0) - 1
ranks = lambda s: sorted(range(K), key=lambda k: (-s[k], k))
t0, ci, ev, bw = months.index(192801), ih.index(col), [], []
for t in range(t0, len(months)):
    now, prev = ranks(score(t - 12, t - 2)), ranks(score(t - 13, t - 3))
    if prev[0] == now[1]: ev.append((months[t], prev[0], now[0], R[t, now[0]], R[t, prev[0]]))
    si, sm = score(t - 12, t - 2)[ci], np.prod(1 + mkt[t - 12:t - 1]) - 1
    bw.append((months[t], 1.0 if si > sm else 0.0 if si < sm else 0.5, R[t, ci] - mkt[t]))
sw = lambda n, o, c: (1 - c) ** 2 * (1 + n) / (1 + c) - (1 - c) * (1 + o)
def stats(e, b):
    o = {'A%g' % c: 1e4 * np.mean([sw(n, x, c) for *_, n, x in e]) for c in (0, .0005, .002)}
    w = np.array([x[1] for x in b]); d = np.array([x[2] for x in b])
    o.update(tilt=1e4 * (w.mean() - .5) * d.mean(), timing=1e4 * np.mean((w - w.mean()) * d),
             vs75=1e4 * np.mean((w - .75) * d), vs100=1e4 * np.mean((w - 1) * d))
    return o
yrs = sorted({m // 100 for m, *_ in bw}); rng = np.random.default_rng(408)
evy = {y: [e for e in ev if e[0] // 100 == y] for y in yrs}; bwy = {y: [x for x in bw if x[0] // 100 == y] for y in yrs}
boots = []
for _ in range(10000):
    ys = [y for s in rng.choice(range(1928, 2004), 26) for y in (s, s + 1, s + 2)]
    boots.append(stats(sum((evy[y] for y in ys), []), sum((bwy[y] for y in ys), [])))
full = stats(ev, bw); print('events', len(ev))
for k in full:
    b = np.array([x[k] for x in boots]); print(k, round(full[k], 3), np.percentile(b, [2.5, 97.5]).round(3))
```

```python
# premium_stress.py — signal-day premium levels only; no holding-period return is read
import sqlite3, csv, bisect
db = sqlite3.connect('file:market.sqlite?mode=ro&immutable=1', uri=True)
cal = [r[0] for r in db.execute("select date from calendar where date<='2026-09-30' order by date")]
ix = {d: i for i, d in enumerate(cal)}
orders = list(csv.DictReader(open('r5-orders.csv', encoding='utf-8-sig')))
codes = {r['卖出'] for r in orders} | {r['买入'] for r in orders}
px = {c: dict(db.execute("select date,close from bars where adj='raw' and code=? and close>0 and date<='2026-09-30'", (c,))) for c in codes}
nav = {c: sorted(db.execute("select date,unit_nav from fund_nav where code=? and unit_nav>0 and date<='2026-09-30'", (c,))) for c in codes}
def prem(c, d):
    j = bisect.bisect_right([x for x, _ in nav[c]], cal[ix[d] - 2]) - 1
    return 100 * (px[c][d] / nav[c][j][1] - 1)
u, tot = 0.225 / 4.09, {}
for path in 'WRC':
    gaps = [prem(r['买入'], cal[ix[r['执行日']] - 1]) - prem(r['卖出'], cal[ix[r['执行日']] - 1]) for r in orders if r['路径'] == path]
    tot[path] = sum(gaps); print(path, len(gaps), round(tot[path], 2), sum(abs(g) >= 10 for g in gaps))
print('R-W %.3f C-W %.3f C-R %.3f' % ((tot['R'] - tot['W']) * u, (tot['C'] - tot['W']) * u, (tot['C'] - tot['R']) * u))
```

</details>

本评审未批准新检验、规则起草、参数冻结、模拟盘或实盘。
