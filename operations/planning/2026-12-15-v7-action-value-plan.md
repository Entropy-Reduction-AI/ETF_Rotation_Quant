# V7 研究规划｜换到另一只 ETF，究竟多赚了什么？

**2026-12-16 修订 · 两份独立评审有条件通过 · 未冻结。** 先核实当时能买什么、哪一刻能成交。下一步只核查可行性，未运行新收益检验。已看过的三四年行情可用于淘汰方案，单靠它不足以证明长期优势或启动开发。

最终看完整账户能否长期、稳定、大幅跑赢标普与纳指各半，且值得放弃单持其中一只的简单做法。拿同一笔核心资金比较各半持有（P）、宽基二选一（W）和扩大选择（R），分清扩大选择、偏向科技、持续持有和产品溢价各贡献多少。

## 一、QDII 溢价能留下多少钱？

**场内能兑现的收益照实记。能否在下一轮继续赚到，另做判断。** [外汇额度约束可能限制申购和份额供给](https://www.sse.com.cn/disclosure/fund/announcement/c/new/2024-07-03/513220_20240703_TQDU.pdf#page=10)。溢价也会受供需、汇率和境内外交易时差影响。缺少当期证据时，不把所有价差归因于额度。

| 研究对象 | 12 月 16 日确定的处理 |
| --- | --- |
| 纳指科技 159509、纳指 513100、标普 513500，以及全球芯片 501225 | 接受可成交的溢价变化对收益的贡献。基准里的溢价也保留，比较双方的增量。501225 是 QDII-LOF，保留在旧组合归因和产品案例中，纯 ETF 主比较不纳入 |
| 标普消费 159529 的急升与坍缩 | 将短时冲高且无法兑现或随后回吐的账面超额列为虚假优势，预测中不给可重复的正贡献。若确实能在高位卖出，保留该笔一次性盈利。高溢价买入后遭受的损失全部保留 |
| 其他产品或上述产品进入新阶段 | 同样查当时的申购限制、同类载体价差、持续时间、成交能力和风险公告。不能仅凭基金代码判定。无法确认的部分单列，暂不给正向预测 |

[旧 D56 记录](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/work_logs/2026-12-11-d56-attempt6-round1-run.md#L36-L39)中，501225 期末溢价 34.4%，两只底座平均 12.7%。这是当时的溢价水平。159529 在 2025 年的买入溢价为 24% 至 47%，该产品对 B 美股部分累计贡献为 −17.8 点，包含标的本身的表现，不能全算成溢价损失。

### 同一笔钱保留三种读数

1. **场内账户为主。** P、W、R 和对应单持均按实际可成交的人民币价格、分红、折算和费用记账。分列可按规则完成的卖出、期末仍持有的估值和受阻订单。历史模拟的可成交收益与真实成交记录分开。溢价已经在价格里，不再按买入溢价率扣一次。
2. **净值用于归因。** 固定同一组决策、交易时点及期初资金，用同一估值时点的人民币基金净值重估各组。先拆底层指数回报差，再拆净值相对指数的跟踪差、场价相对净值的变化，成本单列。用逐段财富或对数分解对账，交互项、汇率和时间差无法分清时列残差。没有同步开盘净值时只报告收盘归因与隔夜残差，不把滞后净值当成开盘真值。净值优势消失时，保留可兑现的产品收益，单独判断选行业的能力。
3. **回落压力。** 期末对各组未卖头寸同时试算维持现状、回到各自信号日前常态、回到零溢价。保持净值不变，列出 R−W、R−P 和完整账户优势还剩多少。已完成的交易不改写。对急升案例另列剔除整段后的差异，主账保留所有损益。预测只给事前有依据、跨独立时段可兑现的部分正贡献，压力下的损失保留。不能用事后高点作退出价。

**防止事后挑案例。** 核查表按产品逐日记录公告生效时间、申购及限额、同指数其他产品、可见净值日期与汇率时点。拟用信号日前 60 个有效交易日的溢价中位数作常态参照，附历史分位和近 5 日变化，样本不足记未知。这是待登记的描述口径，不触发买卖。事后发生的坍缩只用于解释与压测。任何交易过滤规则都须在看收益前另行登记。

**算例。** 单段无分红、无费用且时点一致时，场价收益为 `(1 + 净值收益) × (1 + 退出溢价) / (1 + 买入溢价) − 1`。假设净值涨 8%，溢价维持 5%，场价也涨 8%。由 5% 升至 10% 并能卖出，场价涨 13.14%。若以 35% 溢价买入、以 5% 卖出，场价跌 16%。这些是机制演示，单只产品的场价与净值之差还需减去基准对应的差额。

## 二、先核查旧记录

我把 [D56 第一轮 B 核心仓目标](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/results/v7-preflight/sixth-b-core-picks.csv) 与 [A 的前三名](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/results/v7-preflight/sixth-a-picks.csv) 按信号日和分仓对应，逐只核对产品类型及上市日期。两张表的第一名与基金代码在全部 516 处一致，含两表都没有合格候选的记录。

| 核查对象 | 只用旧记录得到的结果 | 对下一步的影响 |
| --- | --- | --- |
| 美股族的 21 个信号标的 | 9 个有 ETF 映射，7 个只配了 LOF，5 个没有场内产品映射 | 同指数多只基金只计一个选择。9 是这套映射的上限 |
| 4 份资金各 129 条目标 | 244 条选中 ETF，236 条选中 LOF，36 条留在各半组合 | 目标条数包括重复持有，不能代表成交笔数、资金占比或独立样本数 |
| 236 条 LOF 目标 | 155 条所在标的只配了 LOF，另 81 条的对应 ETF 当时尚未上市 | 直接删行会丢掉最需要重新做决定的时期 |
| 按上市日逐条还原 | 320 条当时最多只有标普、纳指两种 ETF 敞口。其余 196 条才有机会选第三种 | 仍须再查当时的信号、流动性和成交条件 |
| 分仓内连续两期从一个非空标的换到另一个 | 115 次，只有 22 次两端都是 ETF，分布在 13 个信号月份。其余 93 次至少一端是 LOF | 旧表筛剩的 22 次无法代表纯 ETF 重新选择后的全部换仓 |

以 2022 年油气行情为例，D56 用过的 162411 是 LOF。它对应的两只 ETF [159518](https://www.szse.cn/disclosure/notice/t20231110_604556.html) 和 [513350](https://www.sse.com.cn/disclosure/fund/announcement/c/new/2023-11-28/513350_20231128_04TM.pdf) 到 2023 年 11 月才上市。半导体方向的 [501225](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/config/v3/universe.toml#L3975-L3983) 也属 LOF，登记表注明无跟踪标的。[基金合同](https://www.sse.com.cn/disclosure/fund/announcement/c/new/2026-05-01/501225_20260501_7R32.pdf#page=135)只把费城半导体指数作为业绩比较基准的一部分。

当时有没有别的选择？逐条查看这 236 条对应的 A 榜。按原顺序找第一只 ETF，167 条指向标普或纳指，67 条指向其他 ETF，另有 2 条前三名中没有 ETF。原榜做过行业去重，可能已挤掉同业 ETF。**这组数只说明旧榜上看得见什么。** 纯 ETF 对照要先限制载体，再从全体合格候选重新排序。

上述范围仅限 [PR #407](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/pull/407) 登记的美股族。全市场是否另有合格 ETF 仍须独立核查。旧版允许场内 LOF，历史结果保留原口径。

### 两个容易误读的数字

- **集中度。** 2022-08-29 起 196 条旧目标中，112 条是 LOF。只看余下 84 条，纳指科技与美国 50 占 68 条，即 81.0%。若从旧 A 榜顺次找首只 ETF，44 条为两只底座，1 条找不到，151 条为其他 ETF，其中两者占 72 条，即 47.7%。差距来自分母与替代选择。两种口径都不能当作新 R 的仓位，须在排序和行业去重前先限定 ETF。
- **36 条回退。** 按信号日为 2015 年末 1 条、2016 年 31 条、2019 年 4 条。[存档行情](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/tree/80a0d3dee99cca0ed4c3e61167a5728ca751513b/incoming/2026-10-29-v4-r1e/raw/kline)中取 513500、513100 各自后复权 K 线内的成交额字段，按近 5 个自身交易日的中位数复核，29 条均低于 200 万元，3 条只有纳指达标，4 条均达标。2019-01-08、01-15、06-24、06-28 不能仅靠流动性解释。此处仅用归档行情旁证，正式库的未复权成交额尚未复现。先在旧 D56 全池核对各载体、原始成交额、信号缺失、门槛、同分与日历，再逐条说明新 W 的差异。旧 B 的空目标数不作为 W 的预设答案。

## 三、扩大选择能多赚多少？

**扩大到两只宽基以外，能否提高长期净复利？** 先研究最有历史线索的美股核心仓。照 [D59 §6a、§10](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md#L271-L290) 保留 10% A 股卫星及原规则，三组比较时把它固定。旧 D56 的 70/30 组合只用于核查来源。主线限定 A 股场内可成交的 ETF、公开金融数据、无杠杆。暂不接入 Serenity，不加新因子。

| 对照 | 同一笔核心资金可以做什么 | 回答什么 |
| --- | --- | --- |
| P · 各半持有 | 513500 和 513100 各半，每月首个交易日恢复权重 | 不做主动选择的机会成本 |
| W · 宽基二选一 | 每份资金在标普和纳指间选 12−1 更强且过线的合格者，无人过线则目标回 P | W−P 衡量集中持有强者的增量 |
| R · 扩大选择 | 沿用 W 的信号、门槛、日历、回退方式和执行约束，排序前加入当时合格的其他美股族 ETF | **R−W 为主比较**。R−P 衡量相对各半的总增量 |

[原门槛](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L274-L297)是两只宽基 12−1 对数动量的均值。两者信号齐全、不同且强者可买时，强者必过线，即使都在跌。四份资金各自决策，全账户可以同时持有两者。同分、门槛缺失或强者不可买时，记录原因，回 P 的目标也须能成交。

标普、纳指在三组统一用同一对产品，避免靠换基金改变比较结果。若从原映射去掉同指数其他代码会改变可买性，逐日标记，不偷换成别的标的。主比较用同起止日的费后复合年化收益率之差。三组须满足 `R−P = (R−W) + (W−P)`。在首个额外 ETF 上市前，R、W 的决定与净值须逐日一致。另列自 2022 年 8 月 29 日起的配对差，避免早期相同路径稀释增量。该段只作分解。

先给核心仓结果，再用相同卫星、同一再平衡方式算完整账户。账户逐年并列全额持有 P、单持 513100、单持 513500 和 BM-主。BM-主沿用人民币全收益的沪深 300 七成、标普与纳指各一成半。另报回撤、恢复时间、最长落后、集中度和换手。单独披露输给任何一只可直接持有的宽基的幅度，不事后换基准。

**预先列明的反例检验，不择优替换主比较。**

- 从 159509 上市日 2023-08-08 起取共同可执行区间，比单持 159509。列 R、W 相对 513100 的 Beta、波动和集中度，并检查 R−W 对纳指减标普的暴露。只作解释，短样本下不宣称识别了独立能力。
- 保留两只底座，另跑剔除 159509、美国 50（513850 / 159577）、道指 513400 的对照。对剩余医疗、能源、消费逐个验明映射。若增量随剔除消失，停止把它归给跨行业选择。另报仅去掉 159509 的敏感性，区分单品依赖。
- 每次 R 改投额外 ETF 时，用同日同金额同区间的其他合格非底座标的逐一替换，比较它们的平均净结果。只有一只可选时记为无法检验。此项只检查选谁，不控制风险暴露，也不检验出手时点。

## 四、下单前先查信号和成交

**信号是否对应买到的资产？** [旧附表](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/prereg/etf-multiasset-rotation-prereg-v6.md#L640-L645)把 XLY 和 159529 写作同一指数。[XLY](https://www.ssga.com/mainfund/XLY)覆盖可选消费，[159529](https://www.igwfmc.com/main/jjcp/product/159529/detail.html)跟踪的[标普 500 消费精选 15/60 指数](https://www.spglobal.com/spdji/en/indices/equity/sp-500-consumer-select-15-60-index/)同时覆盖可选与必需消费。旧 B 中有 14 条该基金目标。主比较优先核对 [SP5CSSUP 序列](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/src/v51/d37_round6.py#L482-L491)的可见性和完整窗口，缺证据则暂缺。XLY 仅作历史近似代理。21 项逐一标注同指数、相近、无跟踪或缺证，避免两个信号重复代表同一风险。美国上市的中概风险仍单列在池外。

**换仓的两条腿能否在同一时刻完成？** [第 10 日分仓](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/results/v7-preflight/sixth-b-core-picks.csv#L369-L373)在 2025-03-14 目标从 159529 转到 159509，06-16 从 513850 转到 159529。159529 在[3 月 17 日](https://static.cninfo.com.cn/finalpage/2025-03-17/1222804403.PDF)和[6 月 17 日](https://epaper.stcn.com/att/202506/17/ZQ17B060-QX_eBook.pdf)均从开市停牌至 10:30，[日线仍有开盘价](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/incoming/2026-10-24-qdii-nav-min/159529_px.json)。用这两天分别测试卖出受阻与买入受阻，不能据日线断言旧账户已成交或资金已重复使用。

例如原持仓下一期涨 6%，新标的涨 3%，各半组合涨 1%。换过去跑赢了基准 2 点，却比不动少赚 3 点，还要付交易费。两种比较都要留。

1. **先还原能做的选择。** 沿用 [D56 的 12−1 排序和四个分仓日](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-11-d56-v7-attempt6-registration.md#L53-L73)。按产品类型、上市退出日、当时已发布的信号和近 5 个自身交易日成交额中位数至少 200 万元筛选，上市不足 5 日沿用已有交易日。公开指数和净值可作信号，记录实际可见时间。仅用基金自身人民币含分红后复权价格结算。核查指数回填、指数与基金偏差、腾讯减法复权、份额折算。
2. **收盘定目标，次日正常开盘执行。** 美股指数至少滞后一个交易日，净值至少两个，实际发布更晚则后移。修正[旧底座月初先重置权重再计算隔夜收益的时序](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L151-L169)。先让旧仓承担隔夜涨跌，再按开盘价恢复 P 权重及执行其他调仓。先核对净订单、库存和可用资金。任一必要腿停牌、无价或不可成交，该笔关联换仓整组保留原仓、记失败、不补单。不得挪用晚到的卖款，不以前收填开盘。四份钱独立演进，同一时点同代码的可执行净额计费，内部抵消需留账。首次建仓与回退 P 同样检查，未投入资金留现金。P 的定期再平衡也计费。
3. **给这次决定留一条不动的路径。** 从同一份原仓、同一时点出发，比较执行与原仓不动，到该份下一次正常调仓的执行时点，双方按同一口径变现。净差等于两条路径期末净资产之差除以期初资产。已有持仓的买入成本属过去，双方只扣新发生的每条腿。若终点无法共同变现，单列未完成与估值敏感性，不能只留成功交易。
4. **区分进入、续持、换标的、退回各半。** 续持对照为当时退回各半，其他动作对照为原仓不动。另列被迫换载体。同一波连续持有保留完整净值路径，检查进入后首期与以后各期分别贡献多少。逐次变现仅用于配对诊断，不能相加成年化，也不能给连续账户重复扣费。

按原行业标签合并四份资金中重叠或相接的持有区间，宽基按指数合并。报告按日历月汇总的账户主动收益、连续行情段、最大几段贡献和逐段剔除后的变化。赢家集中时追问下一次能否事前识别。事后最强者、峰谷、5 至 250 日各窗口只可用于描述错过了什么，不反推买点或挑持有期。

## 五、算一算需要多大的优势

以账户年化多 2 个百分点做量级演示，沿用 [D56 的历史参照](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-11-d56-v7-attempt6-registration.md#L168-L175)。这不定义“大幅跑赢”。假设宽基倾斜和卫星暂时贡献为零，所有增量都靠扩大选择。设 q 为核心仓全年平均改投其他 ETF 的比例，g 为这部分资金的年化毛优势，N 为相对 W 多出的等值整仓换标的次数，c 为单边费率。按 [D38](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/reference/strategy-design-review.md#L28-L47) 对历史毛优势打五折，粗算账户年增量为 `0.9 × (0.5 × q × g − 2 × N × c)`。

| 假设情景，均非收益预测 | 要贡献 2 点，原始年化毛优势 g 至少需要 |
| --- | ---: |
| 全年全部核心仓都有机会，忽略成本 | 4.44 点 |
| 平均只有一半核心仓有机会，每年多换两次，单边 0.05% | 9.69 点 |
| 同样仓位与换手，单边 0.20% | 12.09 点 |

N 按买卖合计除以二，换算到整份核心仓。正式预测对每种载体按有依据的成本上限估算，单边 0.20% 作为当前保守情景，0.05% 仅作参照。若流动性或价差要求更高，按更高值并列依据。未反映在成交价中的费用另列，已在场价中的溢价变化及已计费用不重复扣。预测表分列仓位、挑选、进出、可重复溢价贡献和成本的范围与把握，缺乏依据的正贡献先记零。

从首个额外 ETF [513290 于 2022 年 8 月 29 日上市](https://www.sse.com.cn/disclosure/fund/announcement/c/new/2023-03-31/513290_20230331_D5PV.pdf#page=5)到旧数据截止仅约四年。若年化跟踪误差为 10 点，按独立收益近似，达到 t≈2 需年化算术超额约 10 点。这里只说明分辨能力，实际须按月度主动收益考虑序列相关。不能拿 516 当独立样本量。

2023-08-08 才有第二个额外 ETF 敞口。按上市日算到 2026-09-30 约 3.15 年，实际合格期可能更短。相同假设下分辨门槛约 11.3 点。这是账户主动收益的示例，不能直接与上表局部资金的 g 比。

## 六、下一步和停止条件

| 节点 | 交付与判断 |
| --- | --- |
| 现在 · 只查可行性 | 交 21 项映射、36 条回退对账、逐日候选与四分仓目标、失败订单、独立机会和换手成本预算。逐日截断未来不改今日决策。只读当时信息，不计算后续收益。无法排清关键缺口时暂停并列明影响 |
| 预测表 | 扩大选择的保守净增量 R−W 须大于零。完整账户相对全额 P 的保守年增量须至少 1 个百分点，否则不投入完整开发。两条是研究投入门槛，不定义“大幅跑赢”。Owner 确认预测后再起草规则 |
| 登记与验证 | 先用慢牛、急跌、慢熊、V 形反转、震荡和市场接力验证行为与现金守恒。补测双方同溢价、急升坍缩、卖出受阻、买入受阻和额度恢复。经设计评审后再申请冻结 |
| 证据边界 | 2006–2015 只查一致性。2016 至 2026 年 9 月已看过，另获授权后才做一次历史诊断。之后的数据逐项登记接触情况，未接触且在规则确定后取得的前向证据另存 |
| 如获准诊断 | R≤W 时暂停扩大范围。R 胜 W 却不胜 P 时停止组合升级。若收益依赖一次溢价尖峰、不可执行交易或单一产品，停止相应的优势主张。若净值不胜而可兑现的溢价有贡献，单列产品层线索。R 胜 W 和 P 也只保留为待验证假设，不用旧收益单独启动开发或调参挽救 |

**后续方向由钱落在哪里决定。** 若收益主要来自续持，优先研究什么情况下少换一次有利。若换仓本身有增益，再检验事前可见的领先持续性是否比固定执行更有用。国债防守单独与留在宽基及持有现金比较，连同错失反弹一起结算。看到各期赢家后再给市场贴标签，无法证明自适应有用。

## 评审处理与复算依据

[原稿 0390fa7](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/0390fa7080229995a51bf5ac12f253fc217d751b/operations/planning/2026-12-15-v7-action-value-plan.md)收到两份有条件通过。下列意见已写入设计，执行核查仍待完成。

- [Opus · #409](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a0ed91d6b4c92a9e8bbe32db88f3c1057dbe6ef0/operations/reviews/2026-12-15-v7-action-value-plan-review.md)提出的门槛、36 条回退、溢价拆解、成本上限和停止线，见第一至三节、第五及六节。
- [Neon · #408](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/21b3e7f7dfef45de75268170cccae0af1b23a356/operations/reviews/2026-12-16-v7-action-value-plan-review-neon.md)提出的集中度、剔除对照、单持、风险暴露及临停，见第二至四节。81% 仅描述旧榜的子集。
- 12 月 16 日按 Owner 意见，场内溢价贡献分产品和阶段判断。净值对照负责解释来源，不能单独否决可兑现的溢价收益。标普消费的急升坍缩保留为风险案例。

<details>
<summary>复算路径与版本信息</summary>

- Project: ETF_Rotation_Quant
- Task: v7-action-value-plan
- Date: 2026-12-15 初稿，2026-12-16 修订（Asia/Taipei）
- Owner: L. Loric
- Route: plan
- Status: draft，独立评审后修订，未冻结
- Source of truth: [AGENTS.md](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/AGENTS.md)、[第六次尝试](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/work_logs/2026-12-11-d56-attempt6-round1-run.md)、[D59](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md)、[PR #408 评审](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/5e50c8ca650f4d215ffbf6f95bfca1732c31c730/operations/reviews/2026-12-15-v7-step1-exploration-and-step2-plan-review.md)
- 复算固定在 #407 的 `6f30855157eec3a92231a0a3bee62f39e4cab57e`。从 [v6 附表 A](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/prereg/etf-multiasset-rotation-prereg-v6.md#L640-L655) 取 15 个美股族标的，并入 [EXTRA 六项](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L42-L54)，按 [CARRIERS](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L37-L45) 和 EXTRA.funds 找基金。[v3 登记表](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/config/v3/universe.toml) 各 execution 的 name、list_date 用于分类和上市日核查。[v4 类型列](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/config/v4/universe.toml#L4256-L4263) 对本次 14 只入选基金都写作 qdii_etf，其中 7 只是 LOF，不能直接据此筛选。
- 对 B 表分 phase 按 date 排序，排除每份首行，512 对中 376 对目标不变、11 对从底座进入、10 对退回底座、115 对非空标的互换。后者按 ETF→ETF、ETF→LOF、LOF→ETF、LOF→LOF 分别为 22、33、28、32。限定两端均为 ETF 后，2016 年 1 次、2019 年 8 次、2025 年 13 次。月份按信号日期去重。
- 236 条 LOF 中，162411 共 77 条，最晚 2023-03-07。161127 共 4 条，最晚 2023-06-21，[159502](https://www.szse.com.cn/disclosure/notice/fund/t20240105_605561.html) 于 2024-01-10 上市。其余 155 条来自 160140、161128、162415、162719、501225。按映射里每个标的最早 ETF 上市日累计，2、3、4、6、7、9 种敞口分别覆盖 320、46、13、7、3、127 条目标。
- 代码核查点包括 [期内第 k 日](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L312-L320) 在短月份可能顺延到下月，以及 [缺少开盘价时沿用前收](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L250-L260)。排期照录原始日期，另标日历异常。缺价回填对收益的影响尚未量化。

</details>
