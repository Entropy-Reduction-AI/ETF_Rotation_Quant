# V7 第 5 轮｜扩大选择要赚回多少钱？

2026-12-17 · Asia/Taipei · ETF_Rotation_Quant · 规划预测与复核附件 · 无策略冻结 · 不含境内账户收益

**建议交独立复审，暂缓完整开发。** 在统一单边 0.20% 的情景下，改投资金每年相对 W 的毛优势要超过 **1.18 个百分点**，才能补偿新增换仓。若其他项归零，完整账户要比各半每年多 1 个百分点，则这部分资金需要约 **5.36 个百分点**的毛优势。前者只管扩大范围值不值，后者还要支付宽基切换费。两道门槛都缺足够的独立证据。这不证明目标永远无法实现。

[主规划](./2026-12-15-v7-action-value-plan.md) · [逐轮复审与取证委托](./2026-12-17-v7-independent-review.md) · [第 4 轮固定版本](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/tree/fc67912712f2a0422d23b90f9c879b0b861b59b9/operations/planning) · [预测纪律 D38](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/reference/strategy-design-review.md#L28-L47)

## 一、先区分两个目标

用 2022-08-29 至 2026-09-30 约 4.09 年里的既有目标，估算每年会换多少钱。核心仓 90%，四份各 22.5%。A 股卫星沿用已有 10%，不同核心之间保持不变。P 是两宽基各半，W 是两只中选强，R 是扩大范围仍按原排序选第一。C 仅用于解释固定入场时少换的影响。**这是线性年度资金预算，不能当作 CAGR 差或统计置信区间。** 所有金额以全账户每年百分点为单位，局部资金的 g、指数差 D 和单次基点另标。1 点相当于每 10 万元一年 1,000 元。

| 问题 | 保留的比较 | 判断 |
| --- | --- | --- |
| 扩大范围值不值 | 同九成核心与同一卫星的 R 相对 W，保守净增量严格大于 0 | 未证实，暂停把扩大池子当作已成立的改进 |
| 值不值得开发 | 完整 R 账户相对全额 P，保守年增量至少 1 点 | 未证实，不投入完整开发。1 点只是研究投入线，长期目标不降低 |
| 能不能定稿 | 需独立复审、Owner 看预测、再决定是否起草规则。单持 513100 和 513500 仍需各自比较 | 本次可送审，不能冻结。未提交任何外部评审 |

**最有价值的取证对象。** R 相对 W 的 3,129 个分仓日差异中，1,544 个是 W 拿普通纳指、R 拿纳指科技，占 49.34%。另有 104 个是标普对纳指科技。分仓日可重叠，不能当独立次数。在全部 3,964 个分仓日里，第一对占全账户约 35.06% 的名义资金时间。若所有毛优势只靠这一对，其余贡献为零，且支付 R 全部切换费，这一对在对应时段的年化毛优势需达 **10.85 点**，完整账户才多 1 点。要优先查选对时点是否优于一直偏重科技，而不能只找科技大涨的年份。

## 二、开盘卖、尾盘买如何处理

[第六次尝试原实现](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L235-L278)在信号后下一交易日按开盘处理双边，开盘缺失时曾用前收代替。第 4 轮草案已改成先核卖款、再取可执行报价，并放弃前收补价。下列是本轮建议的简化口径，仅用于评审。没有改变原代码、买卖信号、溢价决策或卫星规则。

1. **T 日收盘选定标的和计划比例。** 按当时可见资料一次决定。同一份资金从下一交易日的旧持仓开始，先检查库存、资格与已知的停牌。已知整笔不能做时不发单。只换需要调的部分，继续持有的份额不动。
2. **次交易日按旧基金实际开盘卖。** 10:30 复牌首次撮合就用该次开盘作估价。停牌未复、未成交或部分成交，分别保留未卖库存。卖出前风险仍属原仓。已成交的资金分可用和待到账。没有预支卖款。
3. **统一在该日尾盘安排买入。** 即使上午资金已经可用也不提前挑价。优先研究收盘集合竞价。根据当时已知限价、实际可用资金、费用和交易单位向下取整，事前报量。不可看到最终收盘价再倒算竞价份额。卖出后等待部分按现金处理。新持仓从实际买成时开始受益，不能赚到已错过的日内涨幅。
4. **另一个可行渠道是盘后固定价格。** 沪深现行规则允许 ETF 在 15:05–15:30 按时间优先、当日收盘价撮合。可在收盘后按已知价报单，仍须确认券商支持、证券资格、现金和对手量。若用于处理尾盘未成交余量，须先核实前单结果，不能重复买。先独立列示这条渠道，不事后选择更有利的一条来补回测。
5. **成交失败和对照。** 已卖未买部分留现金，未卖部分留旧仓，失效余单不自动追。缺成交资料标未知，不能记为成交或失败。下一次按实际库存递推。相同假设覆盖 W、R、C、主动建仓、退回 P 及 P 自身按月调仓的买卖部分。股息、份额折算、同刻净额、零股和最低佣金须另核。完整账户对全额 P 的差额还要加上卫星与再平衡，严禁把单独 P 的支出全送给策略当收益。

### 不能把今天的交易制度搬回过去

| 原目标买方 | R 笔数 | W 笔数 | C 笔数 | 可用证据与判断 |
| --- | ---: | ---: | ---: | --- |
| 2026-07-06 前沪市 | 13 | 22 | 11 | 当时基金收盘价为最后一笔交易前一分钟含该笔的成交量加权平均价。尾盘成交可估，但不能假定正好买到该均价 |
| 同期深市 | 26 | 0 | 18 | 采用尾盘集合竞价。须核是否参加撮合和是否成交 |
| 2026-07-06 起深市 | 2 | 0 | 0 | R 仅 07-22、08-03 两笔买 159502。不能凭两笔说明新机制下的成交率 |
| 同日起沪市 | 0 | 0 | 0 | 本窗口无该类买单，不能沿用其他市场的成交假设 |

交易所来源包括[上交所旧制](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/c_20210531_5478087.shtml)、[2023 年第 4.1.3 条](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)、[沪市 2026 年修订说明](https://www.sse.com.cn/aboutus/mediacenter/hotandd/c/c_20260424_10816474.shtml)、[新规第 3.7 节](https://www.sse.com.cn/lawandrules/sselawsrules2025/stocks/exchange/c/c_20260424_10816482.shtml)、[深市基金规则第十二条](https://docs.static.szse.cn/www/lawrules/rule/fund/W020220610536157903323.pdf#page=3)、[深市施行通知](https://www.szse.cn/lawrules/rule/trade/current/t20260424_620190.html)、[第 3.6 节](https://docs.static.szse.cn/www/lawrules/rule/trade/current/W020260424690713155663.pdf#page=20)及[明确列出跨境 ETF 的技术通知](https://www.szse.cn/marketServices/technicalservice/notice/t20260424_620199.html)。新规按 2026-07-06 分界。日成交量含其他时段，不能说明尾盘或盘后有足够数量。

## 三、预测表，逐项换成每年账户百分点

**两种零要分开。** 本表缺乏可靠正贡献依据的项目暂不给预算，真实值可能为负。未核费用和成交误差在基准算例置零，再单独施压。因此下面的数字不构成实际收益下界。没有证据支持给出完整账户未来回报的概率区间。

| 项目 | 金额、范围或敏感度 | 把握及处理 |
| --- | --- | --- |
| 仓位偏差 | 同期 W 纳指目标 3,021/3,964，约 76.21%。相对各半的账户系数 0.23590。若年差 D 在 −10 至 +10 点，按五折压力为 −1.179 至 +1.179 点 | 目标高，未来差低。D 是纳指减标普的情景，不以事后权重交易。基准记 0 |
| W 的择时 | 第 4 轮美国行业与全市场比较，换固定偏重对照后区间跨零。缺直接两宽基可迁移区间 | 低，正贡献记 0。需从 W 的总差额里先拆静态偏向 |
| R 的额外选择和时点 | 全部额外资金占账户 0.9 × 3,129/3,964。局部年化毛优势每多 1 点，正贡献五折后约多 0.355 点 | 资金占用高，优势低。基准记 0。挑选、入场、续持、换位不能重计，外部的 146 次不乘入 |
| 溢价 | 只有可实际兑现、与净值及汇率时差拆清的变化才计。暂无可迁移的收益范围 | 低，记 0。若毛优势已用场价，不能再加一遍。159509 保留，159529 尖峰单列 |
| W 切换成本 | 22 次，年均 5.38 次。每次占账户 22.5%，双边合计每年 −0.121 至 −0.484 点 | 次数可复核，费率是假设。已包含在 R 总成本对照里 |
| R 切换成本 | 进入 9、内部 27、退出 5 次。统一单边 20 基点时每年各 −0.198、−0.594、−0.110 点，合计 −0.902。单边 5 基点合计 −0.226 | 与 W 作差后新增 −0.105 至 −0.418 点。按未舍入数相减 |
| 等待买入 | 若每笔等待导致相对提前成交多付或少付 10 基点，R 每年约 ±0.226 点，W 约 ±0.121 点 | 假设，非实测。纯等待不含已计价差、溢价或滑点。成交失败另算 |
| A 股卫星 | 同卫星比较不另加。完整账户以 0 为中性，另看 −0.25 和 −1.90 点旧情景 | [D59 §6a](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md)平常和反弹失败的旧量级，未核成新 P 下预测。旧大行情不据以加分，负项照扣 |
| 再平衡与其他 | 若全账户相对 P 还多付 0.10 点，则总预算再减 0.10。若 P 净多付 0.10，方向相反 | 未核。实际漂移、分红、失败、最低佣金和净额不能靠目标精确还原 |

**费用拆开以后，0.418 并非绝对上限。** 以下是单份目标调整的买卖腿数。每腿每基点折成年账户点数为 0.225 ÷ 4.09 ÷ 100。按[原费用背景 D59 §10a](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md)同时列单边 5、20 基点，规划判断侧重压力档。没有取得逐产品费率上界。

| 基金 | W 卖/买 | R 卖/买 | C 卖/买 | R 比 W 多付，5 基点 | 20 基点 |
| --- | --- | --- | --- | --- | --- |
| 159502 | 0/0 | 5/9 | 0/3 | 0.039 | 0.154 |
| 159509 | 0/0 | 12/12 | 7/8 | 0.066 | 0.264 |
| 159518 | 0/0 | 3/3 | 3/3 | 0.017 | 0.066 |
| 159529 | 0/0 | 4/4 | 4/4 | 0.022 | 0.088 |
| 513100 | 9/13 | 5/5 | 5/5 | −0.033 | −0.132 |
| 513290 | 0/0 | 5/5 | 4/4 | 0.028 | 0.110 |
| 513500 | 13/9 | 4/0 | 4/0 | −0.050 | −0.198 |
| 513850 | 0/0 | 3/3 | 2/2 | 0.017 | 0.066 |
R 有 68 条其他基金交易腿和 14 条宽基腿，W 有 44 条宽基腿。其他基金单边费用为 e、宽基为 b 时，额外成本为 `(68e − 30b) × 0.225 / 4.09 / 100` 点。若 e=20、b=5，额外成本增至 0.666 点，局部回本线升至 **1.87 点**。反向极端 e=5、b=20 得 −0.143 点。两者都是压力假设，不能以对某一方有利的费率作为事实。C 按统一 20 基点花 0.638 点，较 R 省 0.264 点，机会损益未知。

每年约 2.20 次从宽基转出、6.60 次在扩展池内切换、1.22 次回到宽基，合计约 10.02 次。单向名义换手折账户约 225.55%，W 约 121.03%。这只包含目标切换。

### 等待成本为何不能只算 19 笔

41 与 22 笔只有 5 天同一分仓同时换，只有 2025-08-01 同买 513100，且卖出代码不同。成本差可以在统一费率下按净次数算，日内等待需按各自实际订单算。设 u=0.225/4.09/100，dR、dW 为对应每笔纯等待的平均不利变化，单位为基点，负数表示有利。则等待对 R−W 的一阶影响为 `−u × (41dR − 22dW)`。以原本能成交的时点作比较，不能将无法买到的开盘当成交。估不出来就保留情景。若后续直接用实际成交路径净值比较，不再额外扣一次等待。

### 加总后还差多少

记 B 为九成 W 相对九成 P 的静态和择时毛贡献经证据折扣后的点数。g 是 R 改投资金相对同期 W、扣除所列执行项目以前的局部年化毛优势。用已接触历史支持的正贡献打五折，成本与不利压力不打折。表中 D 的对称变化单列为对已折扣估值的敏感度，不能替代下行风险测试。S 为卫星相对全额 P 的净影响，U 为未单列的账户摩擦净额减去 P 可抵扣费用。表内 B、g、S、U 默认取零。

- W 主动预算约为 B − 22u(2c + dW)。
- R 相对 W 约为 0.355209 × g − u(38c + 41dR − 22dW)。这里只写统一费率，差异费率按前表替换。资金比例与折扣不能再乘一遍。
- 账户相对全额 P 约为 B + 0.355209 × g + S − 41u(2c + dR) − U。W 费用已抵消。该简式假定组间未计摩擦差为零，若有差异须逐组补列。**W 的等待变化只改变两段归因，不改变 R 账户本身。**

| 情景 | W 主动预算 | R−W 预算 | 账户对 P 预算 | R−W 回本 g | 账户达 1 点所需 g |
| --- | --- | --- | --- | --- | --- |
| 单边 5 基点 | −0.121 | −0.105 | −0.226 | 0.294 | 3.450 |
| 单边 20 基点 | −0.484 | −0.418 | −0.902 | 1.177 | 5.355 |
| 两边都多付 10 基点 | −0.605 | −0.523 | −1.128 | 1.471 | 5.990 |
| 两边都少付 10 基点 | −0.363 | −0.314 | −0.677 | 0.883 | 4.720 |
| R 多付 10，W 少付 10 | −0.363 | −0.765 | −1.128 | 2.153 | 5.990 |
| R 少付 10，W 多付 10 | −0.605 | −0.072 | −0.677 | 0.201 | 4.720 |
| 卫星 −0.25 点 | −0.484 | −0.418 | −1.152 | 1.177 | 6.059 |
| 卫星 −1.90 点 | −0.484 | −0.418 | −2.802 | 1.177 | 10.704 |
| 两边多付 10 基点且卫星 −0.25 点 | −0.605 | −0.523 | −1.378 | 1.471 | 6.694 |
| D 为 −10，仅看 W 偏向敏感度 | −1.664 | −0.418 | −2.082 | 1.177 | 8.676 |
| D 为 +10，仅看 W 偏向敏感度 | 0.695 | −0.418 | 0.277 | 1.177 | 2.035 |
| 其他多付 0.10 点 | −0.484 | −0.418 | −1.002 | 1.177 | 5.637 |
| P 净多付 0.10 点 | −0.484 | −0.418 | −0.802 | 1.177 | 5.074 |
各行预算均以 g=0 算。回本线取等号，投入须严格超过 R−W 这一条。1 点线允许等号。除首行外均取统一 20 基点。等待 ±10 基点仅用来测量灵敏度，不能声称实际落在此范围。若 R 比 W 的等待分别为 +10 与 −10 基点，叠加 e=20、b=5，局部回本线约 **2.85 点**。没有把同一项成本扣两次。

**建议。** 在未获得可信的局部优势和可执行成本区间前，不把扩大范围写成交易规则，也不把“留第二”升级为策略。优先求证 159509 相对普通纳指的时点价值，再核剔除它之后还有多少跨行业收益。W 的独立价值仍可研究。若新证据只能支持控制回撤，应另报该价值，不能代替原定的收益目标。

## 四、如何复算与反驳

1. 取[第 4 轮证据附件](./2026-12-17-v7-round4-evidence.md)第六节的 domestic.py、market.sqlite 和 sp5.csv。上一轮五张核对表可省略。程序只读取原始市场输入、重建历史目标及检查字段是否存在。请在空目录运行，程序会重新生成同名 r4、r5 输出文件。
2. 下方保存为 round5.py，使用 Python 3.12 正常运行 `python round5.py`，保留断言。四份目标从信号日算到下一信号日之前，截止 2026-09-30 之前。窗口开始前已经存在的目标在窗口内仍占 38 个分仓日。若仅筛信号日期会错数成 3,926。另按区间交集核回 3,964 的分母。订单用拟执行日切窗。旧原始输入和第 4 轮脚本均校验 SHA256。
3. 生成 r5-orders、r5-funds、r5-exposures、r5-budget 四份 CSV。逐笔检查全额互换与买方日线字段存在性，不计算项目成交收益。费用用有理数，检查两个门槛正负两侧和加总恒等式。四舍五入差以原数为准。
4. 合成账只检验执行次序和资金守恒。432 组交叉早开与延后、资金等待、是否有买方撮合、部分卖买、价格超限及事先可下单性。买入数量只看假定限价和已到账净款，不看未来成交价。参数只供检验，数目不代表成交概率。没有仿真整个策略、研究新规则或读取 20 期的后续收益来判定输赢。

**还未过的关。** 交易所制度不代替本人回报单。两套目标可重复不保证历史发布日期无误。后续须处理主题回填、ETF 跟踪差、腾讯减法复权、份额折算假跳空。独立评审若支持进一步研究，仍需 Owner 决定是否写规则，再做六类完整合成行情、八问与风险画像、另行登记和授权。不能从本表直接进入历史验证、模拟盘或实盘。

<details>
<summary>round5.py · 复算脚本</summary>

```python
"""R5 planning only. No project return series. Use original R4 domestic.py and its two inputs."""
import csv, itertools, runpy, hashlib, io, math
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import redirect_stdout
from fractions import Fraction as F
def sha(file):
    with open(file,'rb') as x:return hashlib.file_digest(x,'sha256').hexdigest()
assert sha('domestic.py')=='a7e931979d2055672d8828caa4bb0726f4e5c20ee6e7e514bc8549411579c63b'
with redirect_stdout(io.StringIO()) as log:
    raw=runpy.run_path('domestic.py')
print(*(x for x in log.getvalue().splitlines() if x.startswith('Not supplied')),sep='\n')
assert sha('r4-legs.csv')=='5191d9f8dc6bc15ab3c713d118aafb1a351e9329c5724273e52cc9a676ae8837'
db,cal,paths,save=(raw[x] for x in ('db','cal','paths','put'))
start,stop,change='2022-08-29','2026-09-30','2026-07-06'
W,R,C='W','R','C'
legs=defaultdict(list); purchases=defaultdict(set); fees=Counter(); tags=Counter()
turn=Counter(); rowout=[]; dates=set()
rows=raw['clocks']
for x,y in zip(rows[::2],rows[1::2],strict=True):
    k,d,t,p,cat=x[:5]
    if k not in (W,R,C) or not start<=t<=stop:continue
    assert x[:5]==y[:5] and (x[5],y[5])==('卖','买') and cat!='半份'
    a,b=x[6],y[6]
    assert d<t and (k,t) not in dates
    dates.add((k,t))
    # Existence checks only. No close or post-decision returns loaded.
    valid=db.execute("""select open>0,close>0,volume>0 from bars
        where adj='raw' and date=? and code=?""",(t,b)).fetchone()
    assert valid==(1,1,1),(t,b)
    mkt='沪' if b.startswith('5') else '深'
    when='新制' if t>=change else '旧制'
    legs[k].append((t,p,a,b))
    purchases[k].add((t,p,b));tags[k,mkt,when]+=1;turn[k,cat]+=1
    for side,v in [('卖',a),('买',b)]:fees[k,v,side]+=1
    rowout.append((k,t,p,cat,a,b,mkt,when,'待核'))
save('r5-orders','路径 执行日 分仓 原因 卖出 买入 买入市场 七月六日分界 成交',rowout)
print('events',turn,tags)
print('common',purchases[W]&purchases[R])
assert [len(legs[k]) for k in (W,R,C)]==[22,41,29]
assert len({(t,p) for t,p,a,b in legs[R]} & {(t,p) for t,p,a,b in legs[W]})==5
assert (len(purchases[W]&purchases[R]),len(purchases[R]&purchases[C]))==(1,28)
assert [tags[R,'沪','旧制'],tags[R,'深','旧制'],tags[R,'深','新制'],tags[W,'沪','旧制']]==[13,26,2,22]
# Target calendar. Include the portions of August positions decided before the window.
inv=defaultdict(lambda:('P','P'));pairs=Counter();fund=Counter();grid=Counter()
for (d,p),(w,old,r,h,c,q,rank) in paths.items():
    grid[d,p]=(w,r)
for d in cal[:-1]:
    for ph in raw['prev']:
        if (d,ph) in grid:inv[ph]=grid[d,ph]
        if start<=d<stop:
            w,r=inv[ph]
            assert w in ('513500','513100')
            fund[w]+=1
            if w!=r:pairs[w,r]+=1
assert sum(fund.values())==3964 and fund['513100']==3021 and sum(pairs.values())==3129
assert pairs['513100','159509']==1544
# Independent count by intersecting four sets of signal intervals.
other=Counter(); decision_only=0
for (d,p),(w,old,r,h,c,q,rank) in paths.items():
    i=raw['nexti'](d,p)
    n=max(0,i-max(cal.index(start),cal.index(d)))
    if d>=start:decision_only+=n
    if w!=r and n:other[w,r]+=n
assert pairs==other and decision_only==3926
save('r5-exposures','W目标 R目标 分仓日 账户占用百分比',[(w,r,n,round(90*n/3964,6)) for (w,r),n in pairs.most_common()])
print('exposure',fund,pairs)
Y=F(409,100); unit=F(9,40)/Y/100 # annual account percentage points per bp per sleeve event
assert 0<unit<.001
def cost(k,bp):
    return 2*bp*unit*len(legs[k])
def f(x):return round(float(x),6)
lines=[]
for code in sorted(set(k[1] for k in fees)):
    vec=[fees[k,code,s]for k in (W,R,C) for s in ('卖','买')]
    lines.append([code,*vec,*[f(unit*(sum(vec[2:4])-sum(vec[:2]))*bp) for bp in (5,20)]])
save('r5-funds','代码 W卖 W买 R卖 R买 C卖 C买 增量费5bp 增量费20bp',lines)
assert abs(sum(v[-1]for v in lines)-float(cost(R,20)-cost(W,20)))<.000005
# Risk budgets only. No positive selection, timing or premium credit without new evidence.
# D is the gross annual NDX minus SPX spread in points. g is extra allocation advantage vs W.
tilt=F(9,10)*(F(3021,3964)-F(1,2));q=F(9,10)*F(3129,3964)
out=[]
def forecast(tag,bp,dr,dw,sat,D=0,g=0,unpaid=0,credit=0):
    base=tilt*D/2
    gain=q*g/2
    w=base-cost(W,bp)-22*unit*dw
    extra=gain-(cost(R,bp)-cost(W,bp))-unit*(41*dr-22*dw)
    total=w+extra+sat-unpaid+credit
    assert total==base+gain+sat-cost(R,bp)-41*unit*dr-unpaid+credit
    min_g=(cost(R,bp)-cost(W,bp)+unit*(41*dr-22*dw))*2/q
    req=(1-base-sat+cost(R,bp)+41*unit*dr+unpaid-credit)*2/q
    out.append([tag,bp,dr,dw,float(sat),D,g,*map(f,(unpaid,credit,w,extra,total,min_g,req))])
for b in (5,20):forecast('仅换仓费',b,0,0,0)
for ds in [(10,10),(-10,-10),(10,-10),(-10,10)]:forecast('等待敏感性',20,*ds,0)
for s in [F(-1,4),F(-19,10)]:forecast('卫星压力',20,0,0,s)
forecast('共同等待加卫星',20,10,10,F(-1,4))
for d in [-10,10]:forecast('静态偏向',20,0,0,0,d)
forecast('补入其他净成本',20,0,0,0,unpaid=F(1,10))
forecast('P额外成本抵扣',20,0,0,0,credit=F(1,10))
save('r5-budget','名称 单边bp R等待bp W等待bp 卫星净点 D点 g点 额外成本点 P成本抵扣点 W主动预算点 R减W预算点 账户预算点 R减W平衡g 账户达1所需g',out)
print('values',*[f(z)for z in (unit,tilt,q,cost(C,20),cost(R,20)-cost(C,20),2*(1+cost(R,20))/(F(9,10)*F(1544,3964)))])
# Synthetic cash accounting only. One old lot, sell as filled, buy using a known limit and available cash.
cases=Counter()
for sale_time,credit_minute,auction,oldlots,filled,buy_price,eligible in itertools.product(
    (565,630),(1,300),(True,False),(0,2,4),(0,1,3),(90,100,110),(True,False)):
    # Toy minutes after midnight plus credit delay. Submission check at 14:56.
    ready=sale_time+credit_minute<=896
    c=F(1,500);old=4;limit=100
    sold=oldlots if eligible else 0
    net=sold*100*(1-c)
    cash=net if ready else 0
    pending=net-cash
    ordered=cash//(limit*(1+c)) if eligible else 0
    bought=min(ordered,filled) if auction and buy_price<=limit else 0
    cash-=bought*buy_price*(1+c)
    charge=(sold*100+bought*buy_price)*c
    assert 0<=bought<=ordered and cash>=0 and pending>=0
    assert (old-sold)*100+bought*buy_price+cash+pending+charge==400
    if not eligible or not sold or not ready or not auction or buy_price>limit:assert bought==0
    cases['partial' if 0<bought<ordered else 'bought' if bought else 'no_fill']+=1
assert sum(cases.values())==432 and all(cases[key]>0 for key in ('bought','partial','no_fill'))
print('synthetic states',cases)


# Independent verification: compare market-specific costs by counting each side.
for extra,base in [(5,20),(20,5),(20,20),(5,5)]:
    def side(v):return base if v in ('513500','513100') else extra
    def amount(k):return unit*sum(side(a)+side(b) for _,_,a,b in legs[k])
    assert amount(R)-amount(W)==unit*(68*extra-30*base)
    print('cost sensitivity (other,broad,R-W)',extra,base,f(amount(R)-amount(W)))
# Finite-difference benefit just above and below both thresholds.
for row in out:
    tag,b,dr,dw,sat,D,g,u,v,w,inc,total,g0,g1=row
    assert abs(inc+g0*float(q)/2)<.000002
    assert abs(total+g1*float(q)/2-1)<.000002
    assert abs(total-w-inc-sat+u-v)<.000002
    assert inc+(g0-.001)*float(q)/2<0<inc+(g0+.001)*float(q)/2
    assert total+(g1-.001)*float(q)/2<1<total+(g1+.001)*float(q)/2
```

</details>
