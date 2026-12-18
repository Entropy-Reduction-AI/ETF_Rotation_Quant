# Gemini 任务单｜机构什么时候才换仓，这个动作在境内值多少钱？

## Metadata

- Project: ETF_Rotation_Quant
- Task: v7-factor-gemini
- Date: 2026-12-18（Asia/Taipei）
- Owner: project owner
- Route: direct-execute
- Source of truth: [共同口径与研究边界](./2026-12-18-v7-factor-parallel.md) · [项目合同](../../AGENTS.md)
- Scope: 机构方法、成交与归因。真实行情试评未开放。

**请直接做研究并提交自己的 PR。** 从共同委托 PR 指定的提交开分支 `cursor/v7-factor-institutions-gemini`，回交到 `cursor/v7-factor-parallel-research`。先读共同口径，独立成稿，不用等 Opus 的因子。请把“预测谁会赢”和“如何少做无效交易”分开评价。

## 先拆机构规则

**如果只领先一点点，机构还会卖掉原持仓吗？** 请找到实际条款，复原一次“换”和一次“留”。在只剩标普和纳指两个名次时，排名缓冲可能只剩永远不动或每次都换。若原方法退化，直接说明，不能自行发明一个最优阈值。

| 起点 | 已知线索 | 请补的证据与判断 |
| --- | --- | --- |
| [Nasdaq Dorsey Wright 主题轮动指数，第 1–3 页](https://indexes.nasdaqomx.com/docs/methodology_NDWTR.pdf) | 用 ETF 相对强弱矩阵选五只，现有成员落后到一定程度才卖 | 核对入选、退出、平局、观察日、公告日和实施日。报告哪些阈值确实公开，哪些无法还原。不可用今天的成员回填历史 |
| [MSCI Momentum 2025 年 4 月版，第 2 节及 3.1.1](https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf) | 个股动量有风险调整和成分留存缓冲 | 拆开预测、持仓惯性和成本。核对月数与跳月定义，别把其 12 个月直接等同于 #412 的 12−1。指出单持、两只、多只时哪些条款失效 |
| [AQR 收录的时间序列动量原研究](https://www.aqr.com/insights/research/journal-article/time-series-momentum) · [交易成本研究，NBER 20721](https://www.nber.org/system/files/working_papers/w20721/w20721.pdf) | 期货及远期的自身趋势与个股的买入、续持门槛涉及两种不同动作 | 查只做多、无杠杆、跨市场和发表后反证。对照[既有择时探索](../../results/v7-timing-review/README.md)，避免重复既有检验。实盘、指数回填、论文和营销图分别标明 |

请另找一份清单以外的公开机构规则，优先查有实施日期或实际调仓记录的 ETF。查无原件时写明检索范围和缺口。每种方法请给原件版本、页码、适用对象、仓位、时钟、换手、费用和最强反证。找不到细则的只列作启发。最多提名一个动作，可以全部否决。

## 交一笔能核算的换仓账

1. **先做成对反例。** 用同一组预先给定的强弱排序，构造短暂翻转后恢复、领先者持续扩大两条合成路径。分别计算马上换与继续持有。逐腿列卖出额、买入额、成本、等待损失和最终份额。不能只展示省下的手续费。原规则没有可复算阈值时，给能区分两个动作的成本临界值并标明它只是算术边界。
2. **核对单位。** 一次全仓 A 换 B 是两笔，换回共四笔。按等额名义本金、单边 5 / 20 基点，往返约 20 / 80 基点。只动半仓约 10 / 40 基点。实际比较扣除双方费用差，按成交前漂移后的持仓算换手。若费用参数已经是双腿合计，不能重复扣。
3. **把上轮数据结论收实。** 沿用[上轮独立报告](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/17217fecdd73aab4cd6ecb02e78edcfc7b9cbb06/operations/reviews/2026-12-18-v7-signal-evaluation-gemini.md)和[原 34 期表](../../results/v7-signal-evaluation/pair.csv)，逐行给出场内、底层指数、净值和汇率的时间戳或可见边界。对照 33 个完整区间与含末段两种口径。待复核的数是两者各有 9 次胜负翻转，场内累计收益差减同日净值累计收益差分别约为 5.95 和 11.01 个百分点。这是口径差，尚不能全归给溢价。沿用[原有溢价处理](./2026-12-15-v7-action-value-plan.md)，区分持续额度溢价、突升坍缩、估值错位及跟踪残差。没有发布时间的净值只供事后解释。
4. **只查可用性。** 用既有日历核 2014-01 至 2026-09 的月末决定、次日参考点和完整持有段，三者分母分别报告。核两次拆分、停牌和长假究竟落在持有段还是实际换仓点。触及涨跌幅限制只凭日线不能断定两腿一定成交或一定失败。不得把新信号接入真实收益，不延长已看过的 34 期收益表。

## 回交

报告放 `operations/reviews/2026-12-18-v7-factor-gemini.md`，原件索引、合成路径、逐笔账、34 期归因核对和离线复算说明放 `results/v7-factor-research/gemini/`。首行写起点 SHA 与唯一建议。没有足够证据时注明最小缺件。若新日期交付，按实际日期命名。

独立稿提交后，再从 Opus 的提名或否决里抽一项，查原始价格单位、可见时间和执行时差。差异追加到自己的 PR。
