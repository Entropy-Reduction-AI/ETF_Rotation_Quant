# V7 研究规划｜换到另一只 ETF，究竟多赚了什么？

**先查扩大选择范围值多少钱。** 过去十年多的记录里，按原项目的产品清单，直到 2022 年 8 月才出现标普、纳指以外的第一种美股族 ETF 敞口。用整段历史判断跨行业 ETF 轮动，容易把多拿纳指的收益算成选行业的本事。

最终仍看完整账户能否长期、稳定、大幅跑赢标普与纳指各半，并且值得放弃单持其中一只的简单做法。首次独立评审先判断这套设计能否识别收益来源。已核查旧目标和产品清单，尚未计算新对照的收益。研究设计未冻结。

## 一、已经查清的事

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

## 二、第一轮只判断一件事

**扩大到两只宽基以外，能否提高长期净复利？** 先研究最有历史线索的美股核心仓。照 [D59 §6a、§10](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md#L271-L290) 保留 10% A 股卫星及原规则，三组比较时把它固定。旧 D56 的 70/30 组合只用于核查来源。主线限定 A 股场内可成交的 ETF、公开金融数据、无杠杆。暂不接入 Serenity，不加新因子。

| 对照 | 同一笔核心资金可以做什么 | 回答什么 |
| --- | --- | --- |
| P · 各半持有 | 513500 和 513100 各半，每月首个交易日恢复权重 | 不做主动选择的机会成本 |
| W · 两者间轮动 | 只在标普、纳指两种敞口上沿用 D56 的强弱排序，取高于原门槛的第一名，无合格者留在 P | W 减 P 衡量宽基之间的倾斜 |
| R · 扩大选择 | 保持 W 的信号、门槛、日历、回退方式和执行约束，在排序前加入当时合格的其他美股族 ETF | **R 减 W 为主比较**。R 减 P 检查用户实际能否受益 |

标普、纳指在三组统一用同一对产品，避免靠换基金改变比较结果。若从原映射去掉同指数其他代码会改变可买性，逐日标记，不偷换成别的标的。主比较用同起止日的费后复合年化收益率之差。三组须满足 `R−P = (R−W) + (W−P)`。在首个额外 ETF 上市前，R、W 的决定与净值须逐日一致。另列自 2022 年 8 月 29 日起的配对差，避免早期相同路径稀释增量。该段只作分解。

先给核心仓结果，再用相同卫星、同一再平衡方式算完整账户。账户逐年并列全额持有 P、单持 513100、单持 513500 和 BM-主。BM-主沿用人民币全收益的沪深 300 七成、标普与纳指各一成半。另报回撤、恢复时间、最长落后、集中度和换手。单独披露输给任何一只可直接持有的宽基的幅度，不事后换基准。

## 三、把每次行动与继续持有配对

例如原持仓下一期涨 6%，新标的涨 3%，各半组合涨 1%。换过去跑赢了基准 2 点，却比不动少赚 3 点，还要付交易费。两种比较都要留。

1. **先还原能做的选择。** 沿用 [D56 的 12−1 排序和四个分仓日](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-11-d56-v7-attempt6-registration.md#L53-L73)。按产品类型、上市退出日、当时已发布的信号和近 5 个自身交易日成交额中位数至少 200 万元筛选，上市不足 5 日沿用已有交易日。公开指数和净值可作信号，记录实际可见时间。仅用基金自身人民币含分红后复权价格结算。核查指数回填、指数与基金偏差、腾讯减法复权、份额折算。
2. **当天收盘作决定，下一可执行时点计价。** 沿用次日开盘假设，隔夜收益归原仓。美股指数至少滞后一个交易日，基金净值至少两个交易日。按旧实现逐列核对，实际发布更晚则后移。无开盘价、停牌或无法成交时保留原仓并记失败，该笔不补单，不以前收盘价充当成交。四份钱按原日历独立演进，账户按同一时点同一代码的净成交额计费，三组口径一致。
3. **给这次决定留一条不动的路径。** 从同一份原仓、同一时点出发，比较执行与原仓不动，到该份下一次正常调仓的执行时点，双方按同一口径变现。净差等于两条路径期末净资产之差除以期初资产。已有持仓的买入成本属过去，双方只扣新发生的每条腿。若终点无法共同变现，单列未完成与估值敏感性，不能只留成功交易。
4. **区分进入、续持、换标的、退回各半。** 续持对照为当时退回各半，其他动作对照为原仓不动。另列被迫换载体。同一波连续持有保留完整净值路径，检查进入后首期与以后各期分别贡献多少。逐次变现仅用于配对诊断，不能相加成年化，也不能给连续账户重复扣费。

按原行业标签合并四份资金中重叠或相接的持有区间，宽基按指数合并。报告按日历月汇总的账户主动收益、连续行情段、最大几段贡献和逐段剔除后的变化。赢家集中时追问下一次能否事前识别。事后最强者、峰谷、5 至 250 日各窗口只可用于描述错过了什么，不反推买点或挑持有期。

## 四、先算这件事值不值得做

以账户年化多 2 个百分点做量级演示，沿用 [D56 的历史参照](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-11-d56-v7-attempt6-registration.md#L168-L175)。这不定义“大幅跑赢”。假设宽基倾斜和卫星暂时贡献为零，所有增量都靠扩大选择。设 q 为核心仓全年平均改投其他 ETF 的比例，g 为这部分资金的年化毛优势，N 为相对 W 多出的等值整仓换标的次数，c 为单边费率。按 [D38](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/reference/strategy-design-review.md#L28-L47) 对历史毛优势打五折，粗算账户年增量为 `0.9 × (0.5 × q × g − 2 × N × c)`。

| 假设情景，均非收益预测 | 要贡献 2 点，原始年化毛优势 g 至少需要 |
| --- | ---: |
| 全年全部核心仓都有机会，忽略成本 | 4.44 点 |
| 平均只有一半核心仓有机会，每年多换两次，单边 0.05% | 9.69 点 |
| 同样仓位与换手，单边 0.20% | 12.09 点 |

N 按买卖合计除以二，换算到整份核心仓。真实测算按各笔净成交额计费，单边 0.05% 为原口径，0.20% 为压力情景，流动性不足另估上限。已经扣费的结果不再扣一次。没有独立依据的挑选、择时增益先记零。正式预测表另列仓位差、挑选、时点和成本的范围与把握。

从首个额外 ETF [513290 于 2022 年 8 月 29 日上市](https://www.sse.com.cn/disclosure/fund/announcement/c/new/2023-03-31/513290_20230331_D5PV.pdf#page=5)到旧数据截止仅约四年。若年化跟踪误差为 10 点，按独立收益近似，达到 t≈2 需年化算术超额约 10 点。这里只说明分辨能力，实际须按月度主动收益考虑序列相关。不能拿 516 当独立样本量。

## 五、如何决定继续或停止

| 到达的节点 | 检查与下一步 |
| --- | --- |
| 现在 · 独立评审 | 先审产品分类、遗漏、比较对象和可能推翻结论的反例。两位审查者各自提交意见后再对照 |
| 不看未来收益的可行性核查 | 只交逐日可选清单、逐分仓目标、换手与成本预算。检查真实独立机会、截断未来不改今日目标。若没有可区分的选择，或关键映射无法核验，到此停止并标明缺口 |
| 起草新规则前 | 交一页正式预测表。沿用 D56 提到的研究门槛，若有依据的保守期望相对各半不足每年 1 点，不投入完整策略开发。此线只决定研究投入。由 Owner 确认预测后再起草规则 |
| 登记与验证 | 先用慢牛、急跌、慢熊、V 形反转、震荡、市场接力检查行为和现金守恒，补足设计评审后再申请冻结。2006–2015 只查一致性。2016 至 2026 年 9 月均已看过，须另获授权，仅作一次历史诊断。后续已接触的资料逐项登记，隔离尚未使用的资料 |
| 结果解释 | 若 R 不优于 W，暂停扩大范围。若 R 胜 W 却不胜 P，保留局部发现，停止组合升级。两者都赢仍须排查风险暴露、执行成本和跨行情重复性。证据不足时保留未知，不调参挽救 |

R 胜 W 仍可能只是多承担了集中风险。同步安排一个反例检验。每次 R 选择额外标的时，比较同日、同金额、到该分仓下次调仓为止，随机选其他合格非底座标的的净结果。逐一计算备选方案再取均值，避免抽签波动。若仅有一个合格选择，记为无法检验排序。该比较只诊断选谁，不评价何时出手。

**后续方向由钱落在哪里决定。** 若收益主要来自续持，优先研究什么情况下少换一次有利。若换仓本身有增益，再检验事前可见的领先持续性是否比固定执行更有用。国债防守单独与留在宽基及持有现金比较，连同错失反弹一起结算。看到各期赢家后再给市场贴标签，无法证明自适应有用。

## 独立审查说明

请 Opus 和 Neon 分别先给出一个足以改变结论的反例，并附可复核的文件、行号或最小算例。重点检查三件事。

- 登记范围是否漏掉当时能买、能表达同一风险的 ETF？请区分同标的和近似替代。
- 在完全没有预测力的情形下，R 能否只凭风险暴露、产品溢价或成交假设显得优于 W？最少还要加什么对照？
- 下一轮的证据最多能支持什么决定？哪些结果应当停止，哪些只能判为尚无法区分？

<details>
<summary>复算路径与版本信息</summary>

- Project: ETF_Rotation_Quant
- Task: v7-action-value-plan
- Date: 2026-12-15（Asia/Taipei）
- Owner: L. Loric
- Route: plan
- Status: draft，独立审查前，未冻结
- Source of truth: [AGENTS.md](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/AGENTS.md)、[第六次尝试](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/work_logs/2026-12-11-d56-attempt6-round1-run.md)、[D59](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/operations/planning/2026-12-14-d59-v7-prototype.md)、[PR #408 评审](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/5e50c8ca650f4d215ffbf6f95bfca1732c31c730/operations/reviews/2026-12-15-v7-step1-exploration-and-step2-plan-review.md)
- 复算固定在 #407 的 `6f30855157eec3a92231a0a3bee62f39e4cab57e`。从 [v6 附表 A](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/docs/prereg/etf-multiasset-rotation-prereg-v6.md#L640-L655) 取 15 个美股族标的，并入 [EXTRA 六项](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L42-L54)，按 [CARRIERS](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L37-L45) 和 EXTRA.funds 找基金。[v3 登记表](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/config/v3/universe.toml) 各 execution 的 name、list_date 用于分类和上市日核查。[v4 类型列](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/config/v4/universe.toml#L4256-L4263) 对本次 14 只入选基金都写作 qdii_etf，其中 7 只是 LOF，不能直接据此筛选。
- 对 B 表分 phase 按 date 排序，排除每份首行，512 对中 376 对目标不变、11 对从底座进入、10 对退回底座、115 对非空标的互换。后者按 ETF→ETF、ETF→LOF、LOF→ETF、LOF→LOF 分别为 22、33、28、32。限定两端均为 ETF 后，2016 年 1 次、2019 年 8 次、2025 年 13 次。月份按信号日期去重。
- 236 条 LOF 中，162411 共 77 条，最晚 2023-03-07。161127 共 4 条，最晚 2023-06-21，[159502](https://www.szse.com.cn/disclosure/notice/fund/t20240105_605561.html) 于 2024-01-10 上市。其余 155 条来自 160140、161128、162415、162719、501225。按映射里每个标的最早 ETF 上市日累计，2、3、4、6、7、9 种敞口分别覆盖 320、46、13、7、3、127 条目标。
- 代码核查点包括 [期内第 k 日](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/anchor.py#L312-L320) 在短月份可能顺延到下月，以及 [缺少开盘价时沿用前收](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/6f30855157eec3a92231a0a3bee62f39e4cab57e/scripts/preflight_v7/sixth.py#L250-L260)。排期照录原始日期，另标日历异常。缺价回填对收益的影响尚未量化。

</details>
