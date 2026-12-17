# V7 第 5 轮｜改投的回本线与逆风压力

2026-12-17 · 复审后修订 · [主规划](./2026-12-15-v7-action-value-plan.md) · [第 4 轮](./2026-12-17-v7-round4-evidence.md) · [Opus · #409](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a21553dd8e3073a1d49813dc8c69203d5faddfac/operations/reviews/2026-12-17-v7-independent-review-opus.md) 与 [Carbon · #408](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/baab168d65bb670c7abe861823e4a112475edaac/operations/reviews/2026-12-17-v7-independent-review-neon.md)

**扩池要回本，改投资金相对宽基的年化毛优势须超过约 1.04 点。完整账户多 1 点需约 4.73 点。** 静态偏向逆风 10 点且卫星相对贡献固定时升到 10.61 点。统一单边 20 基点是假设，均为当前可核候选下的压力预算。没有跑境内新策略收益，没有可承诺的收益下界。完整账户长期目标不变。

## 一、先对齐观察窗和分母

- 按信号日计目标，从 2022-08-29 起到 2026-09-30 前，共 991 天 × 4 份。按拟执行日计订单，到 09-30 当日止。窗口前定下的 38 个分仓日也在总数内。只从窗内新增信号数会得到 3,926，漏掉这 38 个。窗口两端没有换仓单。
- W 的普通纳指目标占 3,021 / 3,964。R 与 W 不同为 3,539 / 3,964。按次日更新改为 3,535，差 4 个来自普通纳指与 159502。真实成交时钟未知。分仓跨日延续，不代表独立观察，也未反映价格漂移。
- 其中普通纳指与纳指科技占 1,954 / 3,539，折全账户名义资金时间为 44.3643%。只靠这一对、其余增量为零而承担 R 全部切换费，达 +1 需 8.575370 点。受美国 50 缺分波及 966 个分仓日，902 个就在这对里。剔除对应区间的 40.89% 只用于说明集中度，不能直接拿新分母配老费用。
- W、R、C 分别 22、41、29 笔拟换仓。R 有 9 笔宽基转入、27 笔池内、5 笔回宽基。W 与 R 有 5 次同日同分仓都动，只有 2025-08-01 月末分仓同买 513100。R 和 C 有 28 次同日同分仓同买，未必同卖或同量，不能直接对消。

## 二、开盘卖、尾盘买如何处理

[第六次尝试原实现](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L235-L278)在信号后下一交易日按开盘处理双边，开盘缺失时曾用前收代替。第 4 轮草案已改成先核卖款、再取可执行报价，并放弃前收补价。以下简化口径用于检查可执行性。没有改变原代码、买卖信号、溢价决策或卫星规则。

1. **T 日收盘选定标的和计划比例。** 按当时可见资料一次决定。同一份资金从下一交易日的旧持仓开始，先检查库存、资格与已知的停牌。已知整笔不能做时不发单。只换需要调的部分，继续持有的份额不动。
2. **次交易日按旧基金实际开盘卖。** 10:30 复牌首次撮合就用该次开盘作估价。停牌未复、未成交或部分成交，分别保留未卖库存。卖出前风险仍属原仓。已成交的资金分可用和待到账。没有预支卖款。
3. **统一在该日尾盘安排买入。** 即使上午资金已经可用也不提前挑价。按下表先判市场与日期。只有具备收盘集合竞价的情形才考虑该撮合。根据当时已知限价、实际可用资金、费用和交易单位向下取整，事前报量。不可看到最终收盘价再倒算竞价份额。卖出后等待部分按现金处理。新持仓从实际买成时开始受益，不能赚到已错过的日内涨幅。
4. **另一个可行渠道是盘后固定价格。** 仅在 2026-07-06 起，沪深相关规则允许 ETF 在 15:05–15:30 按时间优先、当日收盘价撮合。可在收盘后按已知价报单，仍须确认券商支持、证券资格、现金和对手量。若用于处理尾盘未成交余量，须先核实前单结果，不能重复买。先独立列示这条渠道，不事后选择更有利的一条来补回测。
5. **成交失败和对照。** 已卖未买部分留现金，未卖部分留旧仓，失效余单不自动追。缺成交资料标未知，不能记为成交或失败。下一次按实际库存递推。相同假设覆盖 W、R、C、主动建仓、退回 P 及 P 自身按月调仓的买卖部分。股息、份额折算、同刻净额、零股和最低佣金须另核。完整账户对全额 P 的差额还要加上卫星与再平衡，严禁把单独 P 的支出全送给策略当收益。

### 沪深尾盘按生效日分开

| 原目标买方 | R 笔数 | W 笔数 | C 笔数 | 可用证据与判断 |
| --- | ---: | ---: | ---: | --- |
| 2026-07-06 前沪市 | 13 | 22 | 11 | 当时基金收盘价为最后一笔交易前一分钟含该笔的成交量加权平均价。尾盘成交可估，但不能假定正好买到该均价 |
| 同期深市 | 26 | 0 | 18 | 采用尾盘集合竞价。须核是否参加撮合和是否成交 |
| 2026-07-06 起深市 | 2 | 0 | 0 | R 仅 07-22、08-03 两笔买 159502。不能凭两笔说明新机制下的成交率 |
| 同日起沪市 | 0 | 0 | 0 | 本窗口无该类买单，不能沿用其他市场的成交假设 |

交易所来源包括[上交所旧制](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/c_20210531_5478087.shtml)、[2023 年第 4.1.3 条](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)、[沪市 2026 年修订说明](https://www.sse.com.cn/aboutus/mediacenter/hotandd/c/c_20260424_10816474.shtml)、[新规第 3.7 节](https://www.sse.com.cn/lawandrules/sselawsrules2025/stocks/exchange/c/c_20260424_10816482.shtml)、[深市基金规则第十二条](https://docs.static.szse.cn/www/lawrules/rule/fund/W020220610536157903323.pdf#page=3)、[深市施行通知](https://www.szse.cn/lawrules/rule/trade/current/t20260424_620190.html)、[第 3.6 节](https://docs.static.szse.cn/www/lawrules/rule/trade/current/W020260424690713155663.pdf#page=20)及[明确列出跨境 ETF 的技术通知](https://www.szse.cn/marketServices/technicalservice/notice/t20260424_620199.html)。新规按 2026-07-06 分界。日成交量含其他时段，不能说明尾盘或盘后有足够数量。

**制度检查。** 旧沪市 13 笔 R 与 22 笔 W 均无收盘竞价。缺少当时可下单的价格与成交数量则保持未知，不能用收盘均价替代。旧深市有收盘竞价。沪深新制仍须查产品当日资格、券商支持与对手量。合成例中的 14:56 只验证资金到位前不能下单，未作为统一交易规则。432 个组合中 408 个没买到、18 个完成、6 个部分完成，均按实际成交量和费用核对现金与库存。这些比例不代表市场成交率。

## 三、把有利贡献和不利压力分开算

年差、预算与毛优势以百分点计，成本、等待以基点计。1 基点为 0.01 个百分点。这里是等额名义分仓的一阶年化归因，未来账户需逐笔复合。P 为月初恢复各半的机会成本，A 是固定规则的 10% A 股卫星。

| 量 | 定义 | 核对 |
| --- | --- | --- |
| q | 0.9 × 3,539 / 3,964 = 0.803507 | 改投对应的账户资金时间 |
| g | 改投时段、改投资金相对 W 的年化毛优势 | 不能把已是全组合差的证据再乘 q |
| D 和 t | D 为纳指减标普的年差，t = 0.9 × (3,021 / 3,964 − 0.5) = 0.235898 | 静态倾斜贡献为 t × D。W 额外择时贡献暂不给正预算 |
| S | 0.1 × (A 净回报 − P 净回报) | S = 0 代表卫星与 P 持平 |
| F(x) | 正的历史优势取 x / 2，零与负值原样保留 | 只折一次。实际费用、等待和已给定的净压力另列 |
| K | 每腿费用及每笔等待基点合计 × 0.225 / 4.09 / 100 | K_R、K_W 各算一遍，等待按换仓次数 |
| E | 额外核心费用减去同口径 P 可抵扣的费用 | 不得重复计入已含费用的 S，也不把 P 所有支出赠给策略 |

- W 的主动预算为 F(t × D) − K_W。R 对 W 的增量为 F(q × g) − (K_R − K_W)。合计相对全额 P 为 F(t × D) + F(q × g) − K_R + S − E。每行都核对相加后 W 费用完全抵消。
- 待补的账户点数为 y。若 y 大于零，需 g = 2y / q。否则 g = y / q。每行代回两个临界点，另向两侧扰动以核验方向。R−W 严格为正须超过平衡点。
- 若 D = −10 且 S 固定，静态偏向为 −2.359 点，W 主动预算 −2.843、完整账户 −3.261。单改负值打折的旧算例 8.676 → 11.996，合并 q 更新后为 10.606463。若卫星绝对收益与标普不变，P 随 D 移动，在基准 S 为零的假设下，S 改为 −0.05D，要求为 9.361918。两种压力不可叠加。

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
R 有 68 条其他基金交易腿和 14 条宽基腿，W 有 44 条宽基腿。其他基金单边费用为 e、宽基为 b 时，额外成本为 `(68e − 30b) × 0.225 / 4.09 / 100` 点。若 e=20、b=5，额外成本增至 0.666 点，局部回本线升至 **1.66 点**。反向极端 e=5、b=20 得 −0.143 点。两者都是压力假设，不能以对某一方有利的费率作为事实。C 按统一 20 基点花 0.638 点，较 R 省 0.264 点，机会损益未知。


**18 个情景。** 两组费率、等待和 S 按行代入，前三列预算均在 g = 0 时展示。等待正数表示多付。表中所有零假设均可受挑战，未核项目置零不能解释为免费或无风险。各项用分数计算，展示到六位。

| 条件 | 宽基/扩展费 | R/W 等待 | S | D | 其他净成本 | W 主动 | R−W | 账户差 | 回本 g | 达 +1 的 g |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 统一低费 | 5/5 | 0/0 | 0.0 | 0 | 0.0 | -0.121027 | -0.104523 | -0.22555 | 0.260168 | 3.050504 |
| 统一压力 | 20/20 | 0/0 | 0.0 | 0 | 0.0 | -0.484108 | -0.418093 | -0.9022 | 1.040671 | 4.734748 |
| 等待差异 | 20/20 | 10/10 | 0.0 | 0 | 0.0 | -0.605134 | -0.522616 | -1.127751 | 1.300839 | 5.296162 |
| 等待差异 | 20/20 | -10/-10 | 0.0 | 0 | 0.0 | -0.363081 | -0.31357 | -0.67665 | 0.780503 | 4.173333 |
| 等待差异 | 20/20 | 10/-10 | 0.0 | 0 | 0.0 | -0.363081 | -0.76467 | -1.127751 | 1.903332 | 5.296162 |
| 等待差异 | 20/20 | -10/10 | 0.0 | 0 | 0.0 | -0.605134 | -0.071516 | -0.67665 | 0.178009 | 4.173333 |
| 卫星压力 | 20/20 | 0/0 | -0.25 | 0 | 0.0 | -0.484108 | -0.418093 | -1.1522 | 1.040671 | 5.35702 |
| 卫星压力 | 20/20 | 0/0 | -1.9 | 0 | 0.0 | -0.484108 | -0.418093 | -2.8022 | 1.040671 | 9.464019 |
| 等待和卫星 | 20/20 | 10/10 | -0.25 | 0 | 0.0 | -0.605134 | -0.522616 | -1.377751 | 1.300839 | 5.918435 |
| 静态偏向 | 20/20 | 0/0 | 0.0 | -10 | 0.0 | -2.843088 | -0.418093 | -3.261181 | 1.040671 | 10.606463 |
| 静态偏向 | 20/20 | 0/0 | 0.0 | 10 | 0.0 | 0.695383 | -0.418093 | 0.27729 | 1.040671 | 1.79889 |
| 账户多付 | 20/20 | 0/0 | 0.0 | 0 | 0.1 | -0.484108 | -0.418093 | -1.0022 | 1.040671 | 4.983657 |
| P多付 | 20/20 | 0/0 | 0.0 | 0 | -0.1 | -0.484108 | -0.418093 | -0.8022 | 1.040671 | 4.485839 |
| 宽基低费 | 5/20 | 0/0 | 0.0 | 0 | 0.0 | -0.121027 | -0.665648 | -0.786675 | 1.656857 | 4.447194 |
| 宽基低费与等待 | 5/20 | 10/-10 | 0.0 | 0 | 0.0 | 0.0 | -1.012225 | -1.012225 | 2.519519 | 5.008609 |
| 扩展低费 | 20/5 | 0/0 | 0.0 | 0 | 0.0 | -0.484108 | 0.143032 | -0.341076 | -0.178009 | 3.338058 |
| 卫星收益与标普固定 | 20/20 | 0/0 | 0.5 | -10 | 0.0 | -2.843088 | -0.418093 | -2.761181 | 1.040671 | 9.361918 |
| 卫星收益与标普固定 | 20/20 | 0/0 | -0.5 | 10 | 0.0 | 0.695383 | -0.418093 | -0.22271 | 1.040671 | 3.043435 |

## 四、溢价回落会抵消少换省下的费用吗？

**用同一口径核对两边。** 每一笔拟换仓取信号日 T 的收盘价及不晚于 T−2 的最近单位净值。剔除上市前数据并对宽基份额折算重置历史。定义水平代理为 100 × (收盘价 / 净值 − 1)，相对偏离减去含当日的最近 60 个有效观察中位数。另列最新不晚于 T−2、价格净值同日配对的滞后偏离。两项都缺净值实际披露时刻，均不得单独决定成交或给未知日期补值。

| 路径 | 笔数 | 买方减卖方水平代理合计 | 单笔至少 +10 点 | 单笔至多 −10 点 | 假设收敛的年成本 |
| --- | ---: | ---: | ---: | ---: | ---: |
| W | 22 | −3.630 | 0 | 0 | −0.200 |
| R | 41 | −10.323 | 8 | 10 | −0.568 |
| C | 29 | +4.941 | 4 | 5 | +0.272 |

**读法。** 假设每笔差值均收敛，用合计 × 0.225 / 4.09 得账户年成本点数，负号表示该假设下有利。Opus 旧路径约 +1.00 点，合并信号和日历修正后 C−R 为 +0.840，统一单边 20 基点省费 +0.264，若两项同时发生仍多付约 0.576 点。R−W 溢价压力差为 −0.368。本表没有处理期初期末敞口、实际可兑现时间、复合、市场时差或交易失败。R 有 18 笔绝对差至少 10 点，不能据此估计未来方差。压力不并入基础情景，也不与已含场价变化的 g 重复计算。

**两个反例。** 159529 四次均未超 5 点相对偏离，但四次水平代理均约为 17% 或更高。159509 在补齐指数后，12 次拟转入有 4 次不足 60 日，4 次超线，4 次未超。2026-04-08 两个口径的偏离为 +6.81 与 −1.70 点。相对偏离、绝对水平、买卖双方净差和成交证据应分别列示。未知的公允价没有被改写成可下单的价格。详见[主规划第五节](./2026-12-15-v7-action-value-plan.md)。

## 五、从附件重新生成预算

先按第 4 轮第六节提取三个脚本并准备五个输入文件。用 LF 保存脚本，把本附件原始 Markdown 保存为 `budget.md`，提取下方唯一带 source 标记的代码块。保留断言执行 `python round5.py`，它校验本次 `domestic.py` 和订单腿哈希并重新生成境内目标。表中记录数不含表头，文件哈希按字节计。

```python
from pathlib import Path
import re
body = Path('budget.md').read_text(encoding='utf-8').split('<!-- source '+'round5.py -->'+chr(10), 1)[1]
fence = chr(96)*3
source = re.match(fence+'python'+chr(10)+'(.*?)'+fence, body, re.S).group(1)
Path('round5.py').write_bytes(source.encode('utf-8'))
```

| 文件 | 记录数 | SHA-256 |
| --- | ---: | --- |
| fix-premium.csv | 92 | `e7694cdeb6ed07fe04e5983b1800766dc94cb96c73ba43ce469c359e24148c40` |
| fix-stress.csv | 3 | `df6d6c79d0f6c12e61c2fd55ed2f16e9ab9e0b8efe8c798127444ed75077e0de` |
| fix-timing.csv | 10 | `1d79d2106ae5b8eed746a0202a62c1a9a3cffb11063ff7cc0484aef3d3f365e1` |
| r5-budget.csv | 18 | `9a43cbc851a3c568ed330008a824afd937667e2d129a30c720f3ddf36bad67ca` |
| r5-exposures.csv | 10 | `708d69fcbd57d1e13329519b8eb7ed470a9804279b84e8fbd5c9cf5622dbb414` |
| r5-funds.csv | 8 | `acc9eee650344160d54ba6c4069d5b4e1801cc2982405c0a4b4a3aa838c239ce` |
| r5-orders.csv | 92 | `03dc055591054b1eda2b790cb43471a13dcd1edd2ffe5c65cf3c12a4a000ce0a` |

<!-- source round5.py -->
```python
"""R5 planning only. No project return series. Use revised R4 domestic.py and its three inputs."""
import csv, itertools, runpy, hashlib, io, math
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import redirect_stdout
from fractions import Fraction as F
def sha(file):
    with open(file,'rb') as x:return hashlib.file_digest(x,'sha256').hexdigest()
assert sha('domestic.py')=='1c3298f27594dd50bd741a7f87d1ae61bfd45ed7782c5eeb0831f7569c31525d'
with redirect_stdout(io.StringIO()) as log:
    raw=runpy.run_path('domestic.py')
print(*(x for x in log.getvalue().splitlines() if x.startswith(('MSCI gaps','calendar','dates','amount/noquote'))),sep='\n')
assert sha('r4-legs.csv')=='f0bf42c6dec13d215a850dbed42ff4c00ba00cf22938055c421b4aadedcea70d'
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
print('lens',len(legs[W]),len(legs[R]),len(legs[C]))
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
assert sum(fund.values())==3964 and fund['513100']==3021 and sum(pairs.values())==3539
assert pairs['513100','159509']==1954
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
# Exposure diagnostics do not guess the missing MSCI scores or resimulate filtered accounts.
gap=Counter(); mask={}
for v in raw['ledger']:
    d,t,p,old,r,w,h,c,kind,n,rank,chosen,qty,missing,trade=v
    if missing:
        assert w!=r and r=='159509'
        gap[w,r]+=n
    mask[d,p]=bool(missing)
assert gap=={('513100','159509'):902,('513500','159509'):64}
assert (sum(pairs.values())-sum(gap.values()),pairs['513100','159509']-gap['513100','159509'])==(2573,1052)
print('without affected intervals',1052/2573)
# Same dates as decision log, but mark ownership changes at T+1 (target day only,
# not fills). Reconcile both window edges, preserving holdings at the left edge.
inv=defaultdict(lambda:('P','P'));traded=Counter();dmap=defaultdict(list)
for (d,p),(w,r) in grid.items():dmap[cal[cal.index(d)+1]].append((p,w,r))
for d in cal:
    for p,w,r in dmap[d]:inv[p]=(w,r)
    if start<=d<stop:
        for w,r in inv.values():
            if w!=r:traded[w,r]+=1
print('day shift',sum(traded.values()),traded['513100','159509'])
save('fix-timing','W R 信号日计分仓日 次交易日起计 受美国50缺口影响',[[w,r,n,traded[w,r],gap[w,r]]for (w,r),n in pairs.most_common()])
# Signal-time premiums. Unknown publication times -> scenario only, never a veto.
from bisect import bisect_right
from statistics import median
def proxy(f):
    px=raw['col'](f)
    nav=raw['col'](f,'fund_nav','unit_nav','1')
    keys=[d for d in nav if d>=raw['listed'][f]]; a={}; recent=[];same=[];paired={}
    reset={'513100':'2022-01-13','513500':'2022-03-29'}.get(f,'')
    for day in keys:
        if day in px and day>reset:
            y=100*(px[day]/nav[day]-1)
            same.append(y)
            paired[day]=y-median(same[-60:]) if len(same)>=60 else None
    matched=list(paired)
    for i,d in enumerate(cal[:-1]):
        if i<2 or d not in px or d<=reset:continue
        j=bisect_right(keys,cal[i-2])-1
        if j<0 or keys[j]<=reset:continue
        p=100*(px[d]/nav[keys[j]]-1)
        recent.append(p)
        jj=bisect_right(matched,cal[i-2])-1
        a[d]=(keys[j],p,p-median(recent[-60:]) if len(recent)>=60 else None,
              paired[matched[jj]] if jj>=0 else None)
    return a
pr={f:proxy(f) for f in set(x[1]for x in fees)}
gaps=defaultdict(list);prem=[];alarms=Counter();altalarm=Counter()
def show(v):return '不足' if v is None else round(v,6)
for k,t,p,cat,s,b,ex,era,fill in rowout:
    d=cal[cal.index(t)-1]
    ns,x,_,_=pr[s][d];nb,y,dev,alt=pr[b][d]
    assert max(ns,nb)<=cal[cal.index(d)-2]<d
    gaps[k].append(y-x)
    state='不足' if dev is None else '超线' if dev>5 else '未超'
    if k=='R':
        alarms[b,state]+=1
        altalarm[b,'不足' if alt is None else '超线' if alt>5 else '未超']+=1
    prem.append((k,d,p,s,ns,show(x),b,nb,show(y),show(y-x),show(dev),state,show(alt)))
save('fix-premium','路径 信号日 分仓 卖 卖净值日 卖代理点 买 买净值日 买代理点 买减卖点 买方60日偏离 诊断 最近可配对日偏离',prem)
summary=[]
for k in 'WRC':
    x=gaps[k]
    summary.append([k,len(x),show(sum(x)),sum(a>=10 for a in x),sum(a<=-10 for a in x),show(sum(x)*float(100*unit))])
save('fix-stress','路径 笔数 代理净差点 正向至少10点 负向至少10点 收敛压力账户年成本点',summary)
print('premium stress',summary)
print('alarms',alarms,altalarm)
assert [alarms['159509',k]for k in ('超线','未超','不足')]==[4,4,4] and alarms['159529','未超']==4
assert [(x[1],round(x[8],2))for x in prem if x[0]=='R' and x[6]=='159529']==[('2025-03-31',26.96),('2025-04-08',17.0),('2025-05-26',27.84),('2025-06-16',20.76)]
# Positive evidence is halved once. Negative pressure and all costs are carried in full.
tilt=F(9,10)*(F(fund['513100'],sum(fund.values()))-F(1,2))
q=F(9,10)*F(sum(pairs.values()),sum(fund.values()))
def evidence(v):return v/2 if v>0 else v
def solve(v):return (2*v if v>0 else v)/q
def fees_at(k,b,e):
    return unit*sum((b if t in ('513500','513100') else e) for _,_,x,y in legs[k] for t in (x,y))
out=[]
def forecast(tag,b=20,e=20,dr=0,dw=0,sat=0,D=0,extra=0,credit=0):
    # sat = 0.1 * (satellite net - P net). credit for incremental P friction
    # on the core only. extra includes all still-unaccounted core costs.
    base=evidence(tilt*D)
    wc=fees_at(W,b,e)+len(legs[W])*unit*dw
    rc=fees_at(R,b,e)+len(legs[R])*unit*dr
    def totals(g):
        w=base-wc
        inc=evidence(q*g)-(rc-wc)
        total=w+inc+sat-extra+credit
        assert total==base+evidence(q*g)+sat-rc-extra+credit
        return w,inc,total
    w,inc,total=totals(0)
    lo,hi=solve(-inc),solve(1-total)
    assert totals(lo)[1]==0 and totals(hi)[2]==1
    eps=F(1,10000)
    assert totals(lo-eps)[1]<0<totals(lo+eps)[1]
    assert totals(hi-eps)[2]<1<totals(hi+eps)[2]
    out.append([tag,b,e,dr,dw,f(sat),D,*map(f,(extra,credit,w,inc,total,lo,hi))])
forecast('统一低费',5,5);forecast('统一压力')
for i,j in [(10,10),(-10,-10),(10,-10),(-10,10)]:forecast('等待差异',dr=i,dw=j)
for s in [F(-1,4),F(-19,10)]:forecast('卫星压力',sat=s)
forecast('等待和卫星',dr=10,dw=10,sat=F(-1,4))
for d in [-10,10]:forecast('静态偏向',D=d)
forecast('账户多付',extra=F(1,10));forecast('P多付',credit=F(1,10))
forecast('宽基低费',b=5);forecast('宽基低费与等待',b=5,dr=10,dw=-10)
forecast('扩展低费',e=5)
# If the satellite and SPX absolute returns are fixed, P moves with half of D.
for d in [-10,10]:forecast('卫星收益与标普固定',D=d,sat=-F(d,20))
save('r5-budget','名称 宽基单边bp 扩展单边bp R等待bp W等待bp 卫星相对净点 D点 额外成本点 P抵扣点 W主动预算点 R减W预算点 账户预算点 R减W平衡g 账户达1所需g',out)
assert len(out)==18 and out[9][-1]>10 and out[15][-2]<0
print('thresholds',f(q),f(tilt),f(2*(1+cost(R,20))/(F(9,10)*F(1954,3964))))
# Synthetic order checks for distinct regimes. An earlier Shanghai close is not a fill.
def mode(market,day):
    return '无收盘竞价' if market=='沪' and day<change else '候选竞价'
assert sum(mode(z[6],z[1])=='无收盘竞价' for z in rowout if z[0]==R)==13
def post(day,supported,volume):return day>=change and supported and volume>0
assert not post('2026-07-03',True,100) and not post(change,True,0) and not post(change,False,100) and post(change,True,100)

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
assert sum(traded.values())==3535 and traded['513100','159509']==1954
assert [(x[3],x[4])for x in summary]==[(0,0),(8,10),(4,5)]
assert abs(summary[2][-1]-summary[1][-1]-.839722)<.000002
assert abs(summary[1][-1]-summary[0][-1]+.368183)<.000002
assert evidence(F(-10))==-10 and evidence(F(10))==5
```
