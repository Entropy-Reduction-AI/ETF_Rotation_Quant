# V7 第 4 轮｜成本与有效证据复核

2026-12-17 · 复审后修订 · [Opus · #409](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a21553dd8e3073a1d49813dc8c69203d5faddfac/operations/reviews/2026-12-17-v7-independent-review-opus.md) 与 [Carbon · #408](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/baab168d65bb670c7abe861823e4a112475edaac/operations/reviews/2026-12-17-v7-independent-review-neon.md)。只更新规划证据与复算脚本，不修改历史报告和底库。

**单月美国行业对照只证明费用会改变结论。** 原始名次、已持有产品、经济暴露和实际交易时间均需配对。三种行业划分里，换第一的毛差有正有负。行业与全市场之间的时点项有正证据，不能据此给境内宽基择时计入正收益。

[主规划](./2026-12-15-v7-action-value-plan.md) · [第 3 轮结束时的版本](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/operations/planning/2026-12-15-v7-action-value-plan.md) · [检验约定提交](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/commit/5eac4b6f8efa7e2a01c3f5058e1819292999bcfe) · [计算前更正提交](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/commit/685a326a792e0c196a6827d140b5f58d02620d66)

## 一、输入和递推先过哪些检查？

1. 按[主规划](./2026-12-15-v7-action-value-plan.md)第 2 至 4 节先限 ETF，再排序。全期 515 个分仓决策。仍用原 D56 信号时滞与 200 万元门槛，流动性只看本产品最近 5 个有效成交日，不跨无行情日沿用资格。纳指科技前缀与原库分开读。净值不取上市前。缺美国 50 指数的决策按可核候选计算并标记，保留缺分产品的待查端点。
2. W 取两宽基中过线者。R 取全池首位。H 在去重后前二保留原仓，含宽基。C 只允许原有额外产品这样做，且断言进入与离开额外产品的日期同 R。分仓只从自身前一目标递推。记录成交假设前先锁定订单差异。不把 P 当成一定能买的实盘回退。
3. 跨月错误删除后，2026-01-23 第 15 日这一份的右端从 03-02 顺延至 03-20，下次拟执行从 03-03 移到 03-23。R 与 C 少一次重复分歧，分歧总日数没变。该份 R 由 513290 换入 159502 的时点确实改变，交易费笔数未变，溢价压力需要重算。

**研究边界。** 外部检验按此前写入的约定。原约定把 10 行业列名 HiTec 写进 12 行业表。下载核对表头与 SIC 后、计算前已另行更正为 BusEq，未改样本。首条约定和更正均保留。归并分歧、筛出 5 次及替代净值传导是看过境内目标后的补充诊断，未事先锁定这些细分。没有读取原 20 个或修订后 19 个分歧期的后续表现来判断输赢，没有调整业务代码、改变溢价规则或生成境内收益曲线。

## 二、原仓退到第二，换还是留？

[French 数据库](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)的[12 行业](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_12_ind_port.html)市值加权含分红月表和三因子月表。使用 202610 CRSP 版本。两表各取 1926-07 至 2005-12 共 954 个月，评价 1928-01 至 2005-12 共 936 个月。无缺月、缺值或排名并列。按修订后历史查现象，未证明数据当时逐月可得。这是时间错开的外部例子，与项目市场、资产、入选门槛及分仓频率均不同，不能称为本项目的干净样本外。

评价月 t 的排序取 t−12 至 t−2，上一榜取 t−13 至 t−3。用过去 11 个月复合回报，跳过最近一个月，评价月回报只在选定后结算。若上期第一正好成为本期第二，则比较同一原仓、同一本金、在 t 月换第一相对继续拿的差额。单边费 c 下，换后期末值为 (1−c)²×(1+新收益)/(1+c)，留仓为 (1−c)×(1+旧收益)，两边均期末卖出。一次事件后不向下期传递仓位。

**146 次事件分布在 67 个年份。** 前段 1928–1966 年有 82 次，后段 1967–2005 年有 64 次。下表 A 为每次事件的一个月差值，B 为每月差值，除行业权重外均为基点，100 基点等于 1 个百分点。A 的 5 和 20 指单边费用基点。B 为不计费用的分解。前后段各自重算。区间为全段按日历年连续三年、非环形重叠区块有放回重抽，起点 1928–2003，每次 26 块，种子 408，10,000 次，取 2.5% 和 97.5% 线性分位。只在原始序列形成信号，重抽时重新计算各均值和风险比例。区间只描述这种重抽下的不确定性，未作多重检验校正。

| 指标 | 全段 | 前段 | 后段 | 全段区间低 | 全段区间高 |
| --- | --- | --- | --- | --- | --- |
| 换减留 · 零费 | -44.192 | -26.280 | -67.141 | -113.604 | 16.877 |
| 换减留 · 5 | -54.276 | -36.420 | -77.153 | -123.641 | 6.790 |
| 换减留 · 20 | -84.406 | -66.716 | -107.070 | -153.708 | -23.416 |
| 行业权重 % | 49.145 | 54.701 | 43.590 | 39.637 | 57.802 |
| 平均倾斜 | -0.144 | 1.555 | -0.035 | -0.928 | 2.716 |
| 切换时点 | 11.085 | 12.021 | 8.342 | 0.231 | 19.351 |
| 相对各半 | 10.941 | 13.576 | 8.307 | 0.242 | 20.242 |
| 相对 75% 行业 | 6.739 | 5.308 | 8.169 | -2.754 | 16.032 |
| 相对全行业仓位 | 2.536 | -2.959 | 8.032 | -9.263 | 15.606 |
| 同波动相对各半 | 11.234 | 16.739 | 5.810 | -0.457 | 20.314 |
| 同波动相对 75% | 13.588 | 16.166 | 10.884 | 2.374 | 22.829 |
| 同波动相对 100% | 16.039 | 16.103 | 15.393 | 4.138 | 26.875 |

**反例和边界。** 换减留的中位数依费率为 −57.50、−67.94、−99.13 基点。主情景单边 20 基点时，146 次中仍有 61 次换仓更好。1931-12 从零售等行业 Shops 转向医疗 Hlth，多 1,092.53 基点。1939-07 从耐用品 Durbl 转向通信 Telcm，少 1,147.22 基点。剔除两边任何一只为 BusEq 的事件后剩 109 次，三种费用下均值为 −83.54、−93.61、−123.70 基点。

| 单边 20 基点，去掉几次 | 去掉换仓最有利 | 去掉换仓最不利 | 两端各去掉 |
| --- | ---: | ---: | ---: |
| 1 | −92.52 | −77.08 | −85.20 |
| 2 | −100.55 | −70.73 | −86.91 |
| 3 | −108.18 | −64.79 | −88.66 |

收费从零提高到单边 20 基点，差额均值再少约 40.21 基点。**只有最高费用档的区间全为负。** 零费和低费下仍允许换仓有益，不能宣称第二名有稳定预测力。不能把 84.41 基点当作少换一次必赚的收益，也不能乘境内的 12 次或 19 期。

**跨行业表复查。** Opus 的 12、10、30 行业各有 146、154、155 个事件。零费差依次为 −44.2、+19.7、−24.1 基点，单边 20 基点时为 −84.4、−20.7、−64.6，只有 12 行业的该档区间全负。三套划分共用同一市场与年月，不能当三份独立证据。外部单月双边清仓，境内 C 可能只推迟卖出。对应判断限于成本敏感性。

## 三、平均偏重、切换时点与再平衡费

B 只用 BusEq 商业设备组合与 Mkt−RF 加 RF 的美国全市场。行业包括计算机、电子和软件等，全市场本身也含该行业。两者均非纳指或标普替身。动态组合把仓位放在动量更高的一边。w 为行业权重，d 为行业减市场的当月收益。比较每月恢复同一权重的静态配置。上表的 100% 指全仓 BusEq。

- 相对各半，月均 10.941 基点分解为平均倾斜 −0.144 加切换时点 11.085。即 (E[w]−0.5)E[d] 加 E[(w−E[w])d]。样本中的正差不能全部归给静态倾斜。这里 w 均值仅 49.15%，和境内 W 的 79.02% 纳指目标明显不同。
- 75% 参照已看过的境内暴露取整，属于解释性对照。相对它只剩 6.74 基点，区间过零。相对全仓行业，前后段从 −2.96 转到 +8.03。不能认定动态方案稳定占优。
- 反过来，按各段实际月超额波动率把四组都降到最小值，余款放 RF，相对 75% 和 100% 的费前区间都在零以上。相对各半的区间又跨零。这个结果支持继续区分风险和时点，不能充当事前交易方案。这里的事后风险比例、均值和美元收益均不得进入境内目标。

**新加的计费核对。** 127 次整仓切换，主费率单边 20 基点。每月平均切换费为 127 × 40 / 936 = 5.427 基点。固定权重也有股价漂移，每月底按两边交易额计下一期再平衡费。以期末行业权重与固定目标的绝对距离乘两倍单边费率，排除首次投入和末次清仓。此处用算术月均差的一阶费用近似，未重抽费后区间。下表单位为基点/月。

| 固定行业权重 | 费前差 | 仅扣动态费 | 对照自身费用 | 双方都扣费后的差 |
| --- | ---: | ---: | ---: | ---: |
| 50% | +10.941 | +5.514 | 0.262 | +5.776 |
| 75% | +6.739 | +1.311 | 0.197 | +1.508 |
| 100% | +2.536 | −2.891 | 0 | −2.891 |
| 全段平均 49.145% | +11.085 | +5.658 | 0.262 | +5.920 |

复审摘要中 2.54 与 1.31 分属不同对照。本表按同一行扣费。平均权重由全样本反推，只作归因。三种行业表的时点项是 +11.1、+11.9、+16.9 基点/月，均为费前。12 行业为本次复算，10 和 30 行业数字取自 [Opus 原表](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a21553dd8e3073a1d49813dc8c69203d5faddfac/operations/reviews/2026-12-17-v7-independent-review-opus.md)。时点协方差为正与“控制偏重后净优势不足”可以同时成立。

**更接近宽基的例子。** 按 [Carbon 复审及脚本](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/baab168d65bb670c7abe861823e4a112475edaac/operations/reviews/2026-12-17-v7-independent-review-neon.md)复核原有两个起点和 2022-08-26 同一终点。使用 SPY、QQQ 美元复权数据和原型分仓，单边 20 基点。静态比例每月重置，并非零交易。下表为该外部样本的复合年化百分比，与上表频率、比较物不同。

| 起点 | 各半 | 固定 75% QQQ | 动态 W | W 减固定 | 解读 |
| --- | ---: | ---: | ---: | ---: | --- |
| 2000-03-31 | 6.127 | 5.815 | 6.328 | +0.51 点 | W 平均纳指目标约 66.85% |
| 2007-06-29 | 11.494 | 12.786 | 12.262 | −0.52 点 | W 平均纳指目标约 81.95%，零费差约 +0.03 点 |

起点相互嵌套，没有两份独立样本。2007 起胜各半却输固定偏重，足以阻止把 W−P 全部归于择时。未重做整套行业和 QDII 发行映射池。复审中的同波动、删最好年份和按事后发行清单选样只作反证，不向境内迁移点数。

## 四、真正能比较的境内选择有几次？

| 统计对象 | 结果 | 限制 |
| --- | --- | --- |
| 从 R 自身上一仓看 | 14 次旧额外产品能留在去重前二，其中原始第二 10 次 | 不等于 C 此时持有同一只 |
| R、C 按各自历史递推 | 分歧 19 期，11 期延续，8 次从同一原仓开始 | 后续分歧不可再当新实验 |
| 同仓开始的 8 次 | 3 次靠同业去重，5 次原始排名就是第二 | 只剩 5 次。3 次原仓是纳指科技，另 2 次换回纳指科技 |
| 合并跨分仓重叠 | 385 个分仓日，202 个去重交易日。2025-03-07 至 04-22、2026-01-16 至 09-30，右端不含 | 仅两个连续区间，后一段在截止日截断 |
| 生科、油气换用 ETF 自身净值 | 6 条 R 目标改变，R 与 C 分歧 20 期，6 次同仓起始，3 次原始第二 | 两套口径共同保留 2025-03-07、03-21，替代口径新增 2026-01-09 |

H 推迟 9 次入场，66 期合计 1,327 个分仓日。C 只在额外产品内减少 12 次切换。名义年节省按 12 × 0.225 × 双边费率 / 4.09 算，为 0.066 至 0.264 个账户百分点。对照[第 5 轮](./2026-12-17-v7-round5-budget.md)的溢价收敛压力，无法预先给少换计入净优势。

## 五、把目标翻译成订单后，哪里可能出错？

两条路径共有 74 笔相同名义换仓。有差异的 16 个拟执行日中，13 日只有 R 换，1 日只有 C 换，2 日都换但卖出的基金不同。下表列 18 笔，每一行都假定此前动作已完成。若上次未成交，需按真实库存递推，后来的相同订单也不能直接对消。2025 年 8 月标普消费的四次拟卖出都在相同订单中，详见本节下方。

| 拟执行日 | 分仓与路径 | 卖出至买入 | 卖方开 | 买方开 | 买方日低至日高 | 停至 10:30 的证据 |
| --- | --- | --- | --- | --- | --- | --- |
| 2025-03-10 | 第5日 R | 159509 至 513850 | 1.443 | 1.312 | 1.312 至 1.319 | 待核 |
| 2025-03-24 | 第15日 R | 159509 至 513850 | 1.448 | 1.307 | 1.307 至 1.313 | 待核 |
| 2025-04-09 | 第5日 R | 513850 至 159529 | 1.128 | 1.344 | 1.336 至 1.374 | [159529 公告](https://epaper.stcn.com/pic/202504/09/896d49c4c2a71921747ba949fc3e9366.pdf#page=6) |
| 2025-04-09 | 第5日 C | 159509 至 159529 | 1.205 | 1.344 | 1.336 至 1.374 | [159529 公告](https://epaper.stcn.com/pic/202504/09/896d49c4c2a71921747ba949fc3e9366.pdf#page=6) |
| 2025-04-23 | 第15日 C | 159509 至 513850 | 1.348 | 1.228 | 1.223 至 1.237 | 待核 |
| 2026-01-19 | 第10日 R | 159509 至 159502 | 2.25 | 1.296 | 1.29 至 1.301 | [159509 公告全文](https://www.igwfmc.com/upload/20260119/20260119083751678.pdf) |
| 2026-01-26 | 第15日 R | 159509 至 513290 | 2.2 | 1.535 | 1.517 至 1.538 | [159509 公告全文](https://www.igwfmc.com/upload/20260126/20260126083631408.pdf) |
| 2026-02-02 | 月末 R | 159509 至 159502 | 2.179 | 1.273 | 1.257 至 1.28 | [159509 报载摘录](https://epaper.cs.com.cn/zgzqb/html/2026-02/02/nw.D110000zgzqb_20260202_4-A12.htm) |
| 2026-02-09 | 第5日 R | 159509 至 159502 | 2.131 | 1.283 | 1.279 至 1.288 | [159509 公告全文](https://pdf.dfcfw.com/pdf/H2_AN202602081819825036_1.pdf) |
| 2026-03-23 | 第15日 R | 513290 至 159502 | 1.397 | 1.229 | 1.208 至 1.229 | 待核 |
| 2026-04-01 | 月末 R | 159502 至 159509 | 1.297 | 1.982 | 1.97 至 2.011 | [159509 公告全文](https://pdf.dfcfw.com/pdf/H2_AN202603311820916888_1.pdf) |
| 2026-04-09 | 第5日 R | 159502 至 159509 | 1.32 | 2.087 | 2.067 至 2.096 | [159509 公告全文](https://disc.static.szse.cn/download/disc/disk03/finalpage/2026-04-09/b29fb68d-2334-4e5d-966e-ec69747cdeea.PDF) |
| 2026-04-23 | 第15日 R | 159502 至 159518 | 1.384 | 1.145 | 1.141 至 1.198 | 待核 |
| 2026-04-23 | 第15日 C | 159509 至 159518 | 2.31 | 1.145 | 1.141 至 1.198 | [159509 公告全文](https://static.cninfo.com.cn/finalpage/2026-04-23/1225144167.PDF) |
| 2026-06-23 | 第15日 R | 159502 至 159509 | 1.461 | 2.71 | 2.65 至 2.714 | [159509 公告全文](https://disc.static.szse.cn/disc/disk03/finalpage/2026-06-23/5215765b-4156-4d81-a03d-c75e37a53964.PDF) |
| 2026-07-01 | 月末 R | 159502 至 159509 | 1.628 | 2.681 | 2.652 至 2.688 | [159509 转载](https://www.sohu.com/a/1043990126_120988533) |
| 2026-07-22 | 第15日 R | 159509 至 159502 | 2.66 | 1.55 | 1.537 至 1.554 | [159509 报道](https://www.nbd.com.cn/articles/2026-07-21/4490433.html) |
| 2026-08-03 | 月末 R | 159509 至 159502 | 2.612 | 1.475 | 1.471 至 1.485 | [159509 公告全文](https://disc.static.szse.cn/disc/disk03/finalpage/2026-08-03/66c89e0f-2f62-4091-9534-b6f4249bbadd.PDF) |

159509 相关的 15 个差异日中，2026 年的 11 日查到停至 10:30 的线索，8 日核到公告全文，另 3 日分列摘录、转载、报道。后者不升级为一手证据。2025 年 4 日对 159509 的具体开盘时刻未核实。2025-04-09 的公告只覆盖买方 159529。某一侧有公告不代表另一侧也延后。公告计划、实际首笔和本人能成交的时点要分开。

- [深交所交易规则第 4.2.1、4.2.2 条](https://docs.static.szse.cn/www/lawrules/rule/stock/trade/W020230217564423808793.pdf)按当日首笔确定开盘价。[证券经纪业务管理办法](https://www.csrc.gov.cn/shanghai/c105565/c7282812/7282812/files/%E9%99%84%E4%BB%B61%EF%BC%9A%E3%80%8A%E8%AF%81%E5%88%B8%E7%BB%8F%E7%BA%AA%E4%B8%9A%E5%8A%A1%E7%AE%A1%E7%90%86%E5%8A%9E%E6%B3%95%E3%80%8B.pdf)要求核查资金与证券是否充足。规则不能代替具体券商的可用时间记录。
- 原开盘双边估价如预有足额现金，或卖款在买方竞价可用，保留开盘成交可能。否则要在卖款可用后重新取价。同一场竞价不预支本次卖款。无卖出成交则保留原仓，部分成交按实际份额记，卖出已成而买入未成则记可用或待到账现金。缺记录标未知，不擅自记成持有、空仓或成交。
- 2026-01-26，513290 的日低和日高相对开盘仅提供 −117.26 到 +19.54 基点的全天边界。它们可能早于卖出，不能取中点或极值代替买价。2026-04-23，两条路径都拟买 159518，卖出标的不同，资金到位先后可能改变实得份额。
- [核过的公开分钟资料覆盖表](https://huggingface.co/datasets/neigezhu/china-etf-1min-ohlcv/blob/main/metadata/coverage_by_instrument.csv)不含所需的 159509、159529、513100。[其他历史数据服务](https://docs.zhundata.cn/hist-data-cloud.html)未取得相应数据。没有可匹配的成交回报与资金可用记录。分钟线最多可近似时段，不能还原排队与本人实际成交。D40 与 D58 继续分列，不新增黑名单。

下列开盘价仅用于核验交易顺序和旧估价边界。现行规划采用下一交易日实际开盘卖，尾盘按资金安排买。14:56 只用于合成示例，真实制度按[第 5 轮附件](./2026-12-17-v7-round5-budget.md)分开。

### 2025 年标普消费的 4 次买入和 4 次卖出

按原 R 目标，先假设前一动作已完成。17 个相关日期中，4 次拟转入、9 次拟续持、4 次拟转出。对 159529，17 日的原始和后复权日线都有正开盘价和成交量。14 日已核公告原文，另 3 日有新摘录，仍标明核验层级。

| 执行日和公告 | 当日安排 | 如何记账 |
| --- | --- | --- |
| [04-01](https://epaper.stcn.com/att/202504/01/ZQ01B085-HF_eBook.pdf)、[04-09](https://epaper.stcn.com/pic/202504/09/896d49c4c2a71921747ba949fc3e9366.pdf#page=6)、[05-27](https://static.cninfo.com.cn/finalpage/2025-05-27/1223681690.PDF)、[06-17](https://epaper.stcn.com/att/202506/17/ZQ17B060-QX_eBook.pdf) | 159529 均公告开市停牌至 10:30 | 第一笔拟卖 159509，后三笔拟卖 513850。若卖出先完成且款项及时可用，可参加 159529 的复牌竞价。保留 4 次目标，不假定卖方均早开或买单必成 |
| [05-06](https://epaper.stcn.com/pic/202505/06/4d5d41ba2ea324fcfb3cb390e24ec2c2.pdf)、[05-13](https://epaper.stcn.com/att/202505/13/ZQ13B124-GW_eBook.pdf)、[06-10](https://epaper.stcn.com/att/202506/10/ZQ10B067-MM_eBook.pdf)、[06-24](https://www.igwfmc.com/upload/20250624/20250624083926918.pdf)、[07-01](https://epaper.stcn.com/pic/202507/01/8a2c6e550e728c0e0423f32b6ef48af3.pdf)、[07-08](https://epaper.stcn.com/att/202507/08/ZQ08B084-MM_eBook.pdf) | 6 日均公告停至 10:30 | 已持有且份额不变就无新订单。未买到的分仓按当时库存另算 |
| [06-03](https://static.cninfo.com.cn/finalpage/2025-06-03/1223732573.PDF)、[07-15](https://static.cninfo.com.cn/finalpage/2025-07-15/1224162091.PDF)、[07-22](https://static.cninfo.com.cn/finalpage/2025-07-22/1224235810.PDF) | 12 月 17 日研究记录引三份公告第 1 页，均写停至 10:30。本轮尚未独立调回这三份原文 | 同属续持。公告生成时间不作公众可见时间，公告计划不代替逐笔成交 |
| [08-01](https://static.cninfo.com.cn/finalpage/2025-08-01/1224352970.PDF)、[08-08](https://epaper.stcn.com/att/202508/08/ZQ08B087-HF_eBook.pdf)、[08-15](https://epaper.stcn.com/att/202508/15/ZQ15B011-HJ_eBook.pdf)、[08-22](https://epaper.stcn.com/att/202508/22/ZQ22B218-BB_eBook.pdf) | 159529 均公告停至 10:30 | 首次拟换 513100，后三次拟换 159509。若靠卖款买入，不能直接套用目标基金更早或同场的开盘价 |

**8 月 22 日是同场竞价的例子。** 纳指科技在 [8 日](https://pdf.dfcfw.com/pdf/H2_AN202508071723176264_1.pdf?1754644900000.pdf=)与 [15 日](https://www.igwfmc.com/upload/20250815/20250815084301206.pdf)的公告只提示溢价风险，保留临停可能。[22 日](https://epaper.cs.com.cn/zgzqb/images/2025-08/22/B028/zqB02822.pdf)与标普消费均公告停至 10:30。若两只同场撮合，已备好现金才可能同时参与两只基金的开盘竞价。仅依靠这次卖款时，买入需另取稍后报价。即使普通交易日也按相同原则核实，不能默认无现金账户两边都拿到开盘价。

以 08-22 为例，159529 原始开盘 1.485 元，159509 开盘 1.850 元，后者全天价格区间为 1.830 至 1.864 元。若当天确有买入，成交价相对开盘的算术范围为 −108.11 至 +75.68 个基点。上下界可能发生在可下单之前，严禁选作成交价。其余交易时刻仍缺证据，不能把全天区间当滑点估计。


## 六、从空目录复算

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3。下方为规划附件中的自核代码，未注册策略。保留断言运行。将本文原始 Markdown 保存为 `evidence.md`。以下命令只提取三个固定名称的代码块，执行前可逐段审阅。

```python
from pathlib import Path
import re
md = Path('evidence.md').read_text(encoding='utf-8')
for tag in ('external.py', 'check_external.py', 'domestic.py'):
    part = md.split('<!-- source '+tag+' -->\n', 1)[1]
    fence = chr(96)*3
    code = re.match(fence+r'python\n(.*?)'+fence, part, flags=re.S).group(1)
    Path(tag).write_bytes(code.encode('utf-8'))
```

- 从 [12 行业 ZIP](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp/12_Industry_Portfolios_CSV.zip) 与 [三因子 ZIP](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip) 取原名文件。比对[更正记录](./2026-12-17-v7-round4-industry-correction.md)中的 ZIP 哈希。两表分别只取首个月表至 200512，字段去空格、逗号拼接、每行 LF。代码核对此段 SHA256。原件在线更新后，若 ZIP 不同但前缀相同，只可称样本内容相符。前缀改变则停止精确复现，另列版本差异。未把原始数据放入仓库。
- 将 [Git LFS 行情库](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/data/market.sqlite)真文件放为 `market.sqlite`，349163520 字节。[消费指数原始归档](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/incoming/grok-d37-index-20261116/d37-longhist-20261118/theme-SP5CSSUP-ft-usd-pr-daily-20221125-20261116.csv)存为 `sp5.csv`。哈希写在代码里。信号读至 2026-09-30，只核拟执行日原始开高低和成交字段，不结算持仓收益。

- 从 [FRED 对应序列](https://fred.stlouisfed.org/data/NASDAQNDXTMC)或[CSV 导出](https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQNDXTMC)取得 `NASDAQNDXTMC.csv`，表头为 `observation_date,NASDAQNDXTMC` 或 `DATE,NASDAQNDXTMC`。保留 2022-03-21 至 2026-09-30 的全部观察，节假日空或点号跳过。脚本核对 198 行前缀的规范化哈希、939 个重叠日和误差，禁止回填指数发布日前的回算值。
- 依次执行 `python external.py`、`python check_external.py` 和 `python domestic.py`。第二套算法用滚动对数与历年出现次数，第一套用连乘与实际抽样拼接。146 条月份及行业、438 个配对值和 60 个汇总值均吻合至 CSV 舍入误差，汇总最大绝对差低于 0.0000005。两套算法共享数据与问题定义，无法排除共同误解。

新加的扣费表核对 127 次切换、固定权重漂移和费前恒等式。独立算法复核只覆盖原 A、B 费前分解和 A 三档成本。未把新表称为外部复审通过。复算附件只供审阅，建议使用 LF 换行，不能关闭断言。输出为带 BOM 的 UTF-8 CSV，记录以 CRLF 结束。

| 文件 | 记录数 | SHA-256 |
| --- | ---: | --- |
| fix-amount.csv | 47 | `f2d97aa564f8a26cf7bbe312dc60198bed22d29ddc1983edab6624f0408fbd86` |
| fix-conflict.csv | 5 | `fb9938669f486cdf6e8f052ea77f5558ea59247798573219859229cf74851b4e` |
| fix-delay.csv | 9 | `ebf4726665ab70d003df1a97d0e23f03b2aaa7117aa03519b3e4ebe0ee28e004` |
| fix-french.csv | 12 | `af07cd500bfbbc18780787de88ec4d2f1398dd7a43a59078d45ff61347e063f7` |
| fix-noquote.csv | 9 | `86aabebd07e34d21fdd8d306eea267477460d340f28b4d07665a4b14ed296d01` |
| fix-scope.csv | 3 | `bc701a78ec4421d23bdcccfe7f068690af5b8b126fa7d39b2c967e951f31adbc` |
| fix-steps.csv | 515 | `c54b4553610c6991b5b4906525a4768a6d707b9d5dbaf3c47cfa3e1e3bc9b23f` |
| fix-usa50.csv | 48 | `ed41d12aa500c07bf9741dbe0072df213d72d4117227ed58cc2d36cce47ebecc` |
| r4-domestic.csv | 19 | `7fe37667c3072e6748bf78e99a1b380c76070cd4490a227e3405739555e3bdfa` |
| r4-episodes.csv | 14 | `1f7e2d1f0a1941b7e84dec3af54720a698257a72823c595ac4a84ae56511b6ca` |
| r4-estimates.csv | 12 | `eab9174bf39c524db1a336c75ae744afad703ea537c2d852d14863d5d9a05071` |
| r4-events.csv | 146 | `b440a31eea9627dd35c564c853a18712775c5a92016a88a115a5f48bc7d2d232` |
| r4-legs.csv | 626 | `f0bf42c6dec13d215a850dbed42ff4c00ba00cf22938055c421b4aadedcea70d` |
| r4-orders.csv | 16 | `3911e487d59649d17d775f2cf6eafb9736642179ba0e5e766bc6ef6cc6ce31bc` |
| r4-quotes.csv | 18 | `1747bbb4acf48f343e948c988b0b338aa2325cc743a565c8c744de58804c9b82` |
| r4-sensitivity.csv | 6 | `5b643987b07de904dfedb9508e98c95170e1f2e5a1db6c69f98555f041922a04` |

## 七、复算源码

### 12 行业与成本

<!-- source external.py -->
```python
"""Python 3.12 + numpy 2.3.5. No account performance, no post-2005 inputs."""
import csv, io, zipfile, hashlib, math
from pathlib import Path
import numpy as np
def table(label,cols):
    fn=Path(label+'_CSV.zip')
    rows=[]
    with zipfile.ZipFile(fn) as z:
        assert len(z.namelist())==1
        with z.open(z.namelist()[0]) as raw:
            src=csv.reader(io.TextIOWrapper(raw,encoding='latin1'))
            for r in src:
                if [x.strip() for x in r]==['']+cols: break
            else: raise ValueError('missing header')
            for r in src:
                ym=int(r[0])
                assert ym==(1926+(6+len(rows))//12)*100+(6+len(rows))%12+1
                assert len(r)==len(cols)+1
                rows.append([ym]+[v.strip() for v in r[1:]])
                if ym==200512: break
    assert len(rows)==954
    key=''.join(','.join(map(str,x))+'\n' for x in rows)
    print(label,'prefix_sha256',hashlib.sha256(key.encode()).hexdigest())
    assert hashlib.sha256(key.encode()).hexdigest()=={
        '12_Industry_Portfolios':'6acff6893cffca6bb973da5205992cfd0de727061bf476ee80640df7335a94c8',
        'F-F_Research_Data_Factors':'63157db9c01ff87eda85450594bd0f04e7d7e645ef67b7d7af01ece486b60310'}[label], 'different data vintage or formatting'
    a=np.array([r[1:] for r in rows],float)
    a[np.isin(a,[-99.99,-999])]=np.nan
    print('missing cells',np.isnan(a).sum())
    return a/100,np.array([r[0] for r in rows])
names='NoDur Durbl Manuf Enrgy Chems BusEq Telcm Utils Shops Hlth Money Other'.split()
r,allmonths=table('12_Industry_Portfolios',names)
f,m2=table('F-F_Research_Data_Factors',['Mkt-RF','SMB','HML','RF'])
assert (allmonths==m2).all()
def scores(a,t):
    hist=a[t-12:t-1]
    assert len(hist)==11
    return np.prod(1+hist,axis=0)-1
def rank(t):return np.argsort(-scores(r,t),kind='stable')
mo=allmonths[18:]
assert len(mo)==936 and mo[0]==192801 and mo[-1]==200512
net=np.zeros((936,3));event=np.zeros(936,bool);other=event.copy();entries=[]
ex=np.full((936,2),np.nan);weight=np.full(936,np.nan);badA=[];badB=[];ties=[0,0]
pair=np.column_stack((f[:,0]+f[:,3],r[:,5]))
for j,t in enumerate(range(18,len(r))):
    if np.isfinite(r[t-13:t+1]).all():
        old=rank(t-1)[0];new,second=rank(t)[:2]
        if len(set(scores(r,t)))<12:ties[0]+=1
        if old==second:
            event[j]=True;other[j]=5 not in (old,new)
            for k,c in enumerate((0,.0005,.002)):
                net[j,k]=(1-c)**2/(1+c)*(1+r[t,new])-(1-c)*(1+r[t,old])
            entries.append([mo[j],names[old],names[new],*(round(v*1e4,6)for v in net[j])])
    else:badA.append(mo[j])
    if np.isfinite(pair[t-12:t+1]).all() and np.isfinite(f[t,3]):
        s,h=scores(pair,t);weight[j]=1 if h>s else 0 if h<s else .5
        ties[1]+=int(h==s)
        ex[j]=pair[t]-f[t,3]
    else:badB.append(mo[j])
print('missing',badA,badB,'ties',ties)
assert not badA and not badB
def save(name,header,body):
    with open(name,'w',encoding='utf-8-sig',newline='') as o:
        w=csv.writer(o);w.writerow(header.split());w.writerows(body)
save('r4-events.csv','评价月 上期第一_现第二 现第一 换减留_零费bp 换减留_单边5bp 换减留_单边20bp',entries)
def stats(ids):
    w=weight[ids];u=ex[ids,0];v=ex[ids,1]
    d=v-u
    avg=lambda x:x.mean(axis=-1)
    fixed=(avg(w)-.5)*avg(d);timing=avg(w*d)-avg(w)*avg(d)
    # All four columns in monthly excess-return units
    z=[u+w*d,u+.5*d,u+.75*d,v]
    vol=np.stack([a.std(axis=-1,ddof=1)for a in z])
    scale=vol.min(axis=0)/vol
    matched=np.stack([avg(a)for a in z])*scale
    out=[avg(w)*100,fixed*1e4,timing*1e4]
    out+=[avg(z[0]-a)*1e4 for a in z[1:]]
    out+=[(matched[0]-m)*1e4 for m in matched[1:]]
    assert np.allclose(out[1]+out[2],out[3],atol=1e-9)
    return out
def sample(ids):
    return [net[ids,i].sum(axis=-1)*1e4/event[ids].sum(axis=-1) for i in range(3)]+stats(ids)
labels='A0 A5 A20 B_w_pct B_fixed B_time B_half B_75 B_100 B_eq_half B_eq_75 B_eq_100'.split()
a=np.arange(936);values=[]
for ix in [a,a[:468],a[468:]]:
    v=sample(ix);values.append(v)
    e=net[ix][event[ix]]*1e4;q=net[ix][other[ix]]*1e4
    print(mo[ix[0]],mo[ix[-1]],len(e),'median',np.round(np.median(e,axis=0),3),'exBusEq',len(q),np.round(q.mean(axis=0),3))
    print(dict(zip(labels,[round(float(u),3) for u in v])))
y=net[event,2]*1e4
print('positive',sum(y>0),'distinct years',len(set(mo[event]//100)))
print('extremes',sorted(entries,key=lambda z:z[-1])[:3],sorted(entries,key=lambda z:z[-1])[-3:])
for k in (1,2,3):print('trim',k,'no best',np.sort(y)[:-k].mean(),'no worst',np.sort(y)[k:].mean(),'both',np.sort(y)[k:-k].mean())
rng=np.random.default_rng(408)
draw=rng.integers(0,76,size=(10000,26))
rep=np.vstack([np.stack(sample((12*b[:,:,None]+np.arange(36)).reshape(len(b),936)),axis=1) for b in np.array_split(draw,100)])
lo,hi=np.quantile(rep,[.025,.975],axis=0,method='linear')
print('intervals',np.round(np.stack([lo,hi],axis=1),3))
save('r4-estimates.csv','量_月均bp或权重pct 全段 前39年 后39年 区间低 区间高',[[key]+[round(float(x),6)for x in vs] for key,*vs in zip(labels,*values,lo,hi)])

# Post-review cost reconciliation on the same fixed 936 months. Keep the
# original gross intervals intact. First allocation and final liquidation excluded.
switches=int(np.abs(np.diff(weight)).sum())
assert switches==127
audit=[]
for t,k in [('half',.5),('75',.75),('100',1.),('mean',float(weight.mean()))]:
    gap=pair[18:,1]-pair[18:,0]
    gross=float(np.mean((weight-k)*gap)*10000)
    assert abs(gross-values[0][labels.index('B_'+t if t!='mean' else 'B_time')])<1e-8
    # Fixed weight restored monthly. Two-way drift turnover, no transaction if k=1.
    before=k*(1+pair[18:-1,1])/(1+pair[18:-1,0]*(1-k)+pair[18:-1,1]*k)
    for bp in [0,5,20]:
        drag=2*bp*switches/len(weight)
        passive=2*bp*sum(abs(before-k))/len(weight)
        audit.append([t,bp,*[round(float(v),6) for v in (gross,drag,passive,gross-drag,gross-drag+passive)]])
save('fix-french.csv','静态对照 单边bp 费前差 动态费 对照再平衡费 仅扣动态费 双方扣费差',audit)
```

### 事件与区间交叉核对

<!-- source check_external.py -->
```python
"""Separate parser + calendar-indexed rolling logs + yearly weighted resampling, for verification."""
import pandas as pd, numpy as np
from zipfile import ZipFile
from io import StringIO
def parse(fn,field):
    with ZipFile(fn+'_CSV.zip') as z:
        lines=[]
        for row in z.open(z.namelist()[0]):
            if field.encode() in row or lines:lines.append(row.decode())
            if row.strip().startswith(b'200512,'):break
    df=pd.read_csv(StringIO(''.join(lines)),index_col=0,skipinitialspace=True)
    df.columns=df.columns.str.strip()
    df.index=pd.PeriodIndex(df.index.astype(str),freq='M')
    assert df.index.equals(pd.period_range('1926-07','2005-12',freq='M'))
    return df*0.01
u=parse('12_Industry_Portfolios','NoDur');f=parse('F-F_Research_Data_Factors','Mkt-RF')
us=lambda x: np.log1p(x).rolling(11).sum().shift(2).loc['1928':]
rank=us(u).rank(axis=1,ascending=False,method='first')
prior=np.log1p(u).rolling(11).sum().shift(3).loc['1928':].idxmax(axis=1)
leader=rank.idxmin(axis=1)
ix=rank.where(rank.eq(2)).idxmin(axis=1)==prior
a=pd.read_csv('r4-events.csv')
assert list(prior.index[ix].strftime('%Y%m'))==list(a.iloc[:,0].astype(str))
assert list(leader[ix])==list(a.iloc[:,2]) and list(prior[ix])==list(a.iloc[:,1])
get=lambda series: pd.Series([u.at[t,k]for t,k in series.items()],index=series.index)
R=pd.DataFrame(index=rank.index)
for j,c in enumerate([0,5,20]):
    cost=c/10000
    shares=(1-cost)/(1+cost)
    delta=(shares*(1+get(leader))-(1+get(prior)))*(1-cost)*10000
    assert np.max(abs(delta[ix].values-a.iloc[:,3+j].values))<.0000006
    R['A'+str(c)]=delta.where(ix)
m=f['Mkt-RF']+f.RF
w=(us(u.BusEq)>us(m)).astype(float)
d=(u.BusEq-m).loc['1928':]
R['w']=w;R['d']=d
for name,x in [('W',w),('half',.5),('75',.75),('100',1)]:R[name]=f['Mkt-RF']+x*d
x=R.fillna(0).values.reshape(78,12,-1)
# same seed, year counts rather than resampled observations
rng=np.random.default_rng(408)
counts=np.array([np.bincount((rng.choice(76,26)[:,None]+np.arange(3)).flatten(),minlength=78)for i in range(10000)])
C=np.vstack((np.ones(78),np.arange(78)<39,np.arange(78)>=39,counts))
means=C@x.sum(axis=1)/(C.sum(axis=1)[:,None]*12)
ne=C@ix.groupby(ix.index.year).sum().values
out=np.empty((len(C),12));out[:,:3]=(C@x[:,:,:3].sum(1))/ne[:,None]
out[:,3]=means[:,3]*100;out[:,4]=(means[:,3]-.5)*means[:,4]*10000
out[:,5]=(C@((x[:,:,3]-.5)*x[:,:,4]).sum(1)/(C.sum(1)*12))*10000-out[:,4]
p=means[:,5:]
v=np.sqrt((C@(x[:,:,5:]**2).sum(1))/(C.sum(1)[:,None]*12)-p**2)
out[:,6:9]=(p[:,:1]-p[:,1:])*1e4
out[:,9:]=(p[:,:1]/v[:,:1]-p[:,1:]/v[:,1:])*v.min(1)[:,None]*1e4
z=np.vstack((out[:3],np.percentile(out[3:],[2.5,97.5],axis=0))).T
diff=np.max(abs(z-pd.read_csv('r4-estimates.csv').values[:,1:].astype(float)))
assert diff<.0000006
print('Independent arithmetic, dates, labels, intervals OK',z.shape,diff)
v=pd.read_csv('fix-french.csv')
assert (v.iloc[:,-1]-v.iloc[:,2]+v.iloc[:,3]-v.iloc[:,4]).abs().max()<2e-6
assert abs(v.iloc[5,-2]-1.311432)<1e-6 and abs(v.iloc[8,2]-2.536325)<1e-6
```

### 境内目标、流动性和时钟

<!-- source domestic.py -->
```python
"""Regenerate target paths only. Never compute a forward return on project data."""
import csv,sqlite3,hashlib,math,itertools,statistics
from collections import Counter,defaultdict
from pathlib import Path
from bisect import bisect_right
def read(f):
    with open(f+'.csv',encoding='utf-8-sig') as fh:return list(csv.DictReader(fh))
def put(f,cols,rows):
    with open(f+'.csv','w',encoding='utf-8-sig',newline='')as fh:
        w=csv.writer(fh);w.writerow(cols.split());w.writerows(rows)
def check(f,h):
    with open(f,'rb')as fh:assert hashlib.file_digest(fh,'sha256').hexdigest()==h
check('market.sqlite','0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8')
check('sp5.csv','e3761c88aee8b7f70c57784bd75f764d7fc26fd90e9787c3a5588046e5f56f0b')
db=sqlite3.connect('file:market.sqlite?mode=ro&immutable=1',uri=True)
assert db.execute('pragma quick_check').fetchone()==('ok',)
end='2026-09-30'
cal=[r[0]for r in db.execute('select date from calendar where date<=? order by date',(end,))]
start=cal.index('2015-12-31')
def col(code,table='bars',name='close',cond="adj='raw'"):
    return dict(db.execute(f'select date,{name} from {table} where {cond} and code=? and {name}>0 and date<=? order by date',(code,end)))
def ffill(s,grid,ttl=None):
    keys=sorted(s);out={};prev=None
    for d in sorted(set(keys)|set(grid)):
        if d in s:prev=s[d];n=0
        elif prev is not None:n+=1
        if prev is not None and (ttl is None or n<=ttl):out[d]=prev
    return out
codes={'SPX':['513500'],'NDX':['513100'],'DJIA':['513400'],'NBI':['513290'],'SP5CSSUP':['159529'],'NDXTMC':['159509'],'MSCIUSA50':['513850','159577'],'SPSIBI':['159502'],'SPSIOP':['159518','513350']}
S,N='513500','513100'
nav={'SPSIBI':'161127','SPSIOP':'162411','MSCIUSA50':'513850'}
# All series are bounded at the project cutoff. Normalise only the 198
# missing observations, leaving the original source untouched.
from decimal import Decimal
with open('NASDAQNDXTMC.csv',encoding='utf-8-sig') as fd:
    a=list(csv.reader(fd))
    assert a[0][0] in ('DATE','observation_date') and a[0][1]=='NASDAQNDXTMC'
    obs={}
    for d,x in a[1:]:
        if d>end or x in ('','.'):continue
        assert d not in obs
        obs[d]=Decimal(x)
prefix=''.join(f'{d},{obs[d]:.2f}'+chr(10) for d in sorted(obs) if d<'2023-01-01')
assert hashlib.sha256(prefix.encode()).hexdigest()=='8d4fc4ed8cb8704445038dd9e46002aef5e5e731f6c543e758ffcc098dc1638e'
idx0=col('NDXTMC')
overlap=sorted(set(obs)&set(idx0))
assert min(idx0)=='2023-01-03' and len(overlap)==len(idx0)==939 and len(obs)==1137
assert max(abs(float(obs[d])-idx0[d]) for d in overlap)<.005001
listed={k:min(col(k)) for k in set(itertools.chain(*codes.values()))|set(nav.values())}
removed={}
def getnav(f):
    raw=col(f,'fund_nav','unit_nav','1')
    a={d:x for d,x in raw.items() if d>=listed[f]}
    removed[f]=len(raw)-len(a)
    values=list(a.values())
    assert all(.7<b/a<1.4 for a,b in zip(values,values[1:])) # stop for corporate action review
    return a
def level(k):
    if k in nav:
        # Do not manufacture an index-to-prelisting NAV link. All ranked
        # dates for these carriers have endpoints in the post-listing NAV segment.
        return ffill(getnav(nav[k]),cal,10)
    idx=col(k)
    if k=='NDXTMC':
        idx.update({d:float(v)for d,v in obs.items() if d<'2023-01-01'})
    if k=='SP5CSSUP':
        with open('sp5.csv')as fh:
            hist={r['date']:float(r['close']) for r in csv.DictReader(fh) if r['date']<=end}
        assert len(idx)==294 and all(hist[t]==p for t,p in idx.items())
        idx=hist
    fx=col('USDCNY') if k=='NDXTMC' else col('USDCNY','v4_series','close',"kind='fx'")
    fx=ffill(fx,idx)
    return ffill({t:p*fx[t]for t,p in idx.items() if t in fx},cal,10)
levels={k:level(k) for k in codes}
assert removed=={'161127':8,'162411':158,'513850':6},removed
print('excluded prelisting',removed)
liq={};supp=[];noquote=[];unknown=[];mismatch=[]
for f in itertools.chain(*codes.values()):
    raw=list(db.execute("""select a.date,a.volume,a.low,a.high,a.amount,b.volume,b.amount,b.source
        from bars a left join bars b on a.code=b.code and a.date=b.date and b.adj='hfq'
        where a.adj='raw' and a.code=? and a.close>0 and a.volume>0
        and a.date between '2015-11-01' and ? order by a.date""",(f,end)))
    seq=[];liq[f]={}
    for d,v,lo,hi,x,q,y,origin in raw:
        if x and y and abs(y/x-1)>.001:
            mismatch.append((f,d,x,y,int((x>=2e6)!=(y>=2e6))))
        if x is None and y and origin=='eastmoney_etf_hfq' and abs(v-q)<=1 and lo*100*v<=y<=hi*100*v:
            # Cross-source amount field only; volume units are a diagnostic, never impute amount from price.
            supp.append((f,d,origin,y,round(abs(v-q),4),round(y/v/100,6),lo,hi))
            x=y
        seq=(seq+[x])[-5:]
        low=statistics.median([0 if t is None else t for t in seq])
        high=statistics.median([float('inf') if t is None else t for t in seq])
        if low<2e6<=high:unknown.append((f,d))
        elif low>=2e6:liq[f][d]=low
    days={r[0]for r in raw}
    noquote.extend((f,d)for d in cal[start:-1] if d>=listed[f] and d not in days)
assert len(supp)==47 and not unknown and not any(x[-1]for x in mismatch)
assert not any(d in liq[f] for f,d in noquote)
put('fix-amount','代码 日期 旁证来源 成交额 两源量差 量价比值 原低 原高',supp)
put('fix-noquote','代码 无当日有效报价',noquote)
put('fix-conflict','代码 日期 原额 后复权表额 是否跨线',mismatch)
print('amount/noquote',len(supp),len(noquote),len(mismatch))
held={k:None for k in codes};picks={};eligible={}
for i,d in enumerate(cal):
    scores={};universe={}
    for k,fs in codes.items():
        ok=[u for u in fs if liq[u].get(d,0)>=2e6]
        if held[k]not in ok:held[k]=max(ok,key=lambda f:liq[f][d]) if ok else None
        if i<start:continue
        lag=2 if k in nav else 1
        a=levels[k].get(cal[i-250-lag]);b=levels[k].get(cal[i-20-lag])
        if a and b:
            scores[k]=math.log(b/a)
            if held[k]:universe[k]=held[k]
    if i<start or d==end:continue
    eligible[d]=held.copy()
    cut=(scores['SPX']+scores['NDX'])/2
    q=[universe[k] for k in sorted(universe,key=lambda k:-scores[k]) if scores[k]>cut]
    picks[d]=(q,scores,universe)
print('calendar',len(picks))
calendar=defaultdict(list)
for i,d in enumerate(cal[:-1]):
    if d>='2016-01-01' and cal[i-1][:7]!=d[:7]:
        for n in (5,10,15):
            if i+n-1<len(cal)-1 and cal[i+n-1][:7]==d[:7]:calendar[cal[i+n-1]].append('第%d日'%n)
    if i>=start and cal[i+1][:7]!=d[:7]:calendar[d].append('月末')
print('dates',len(calendar),Counter(itertools.chain(*calendar.values())))
extra=lambda k:k not in ('P',S,N)
def chosen(raw):
    a=[];seen=set()
    for f in raw:
        key='health' if f in ('159502','513290')else f
        if key not in seen:a.append(f);seen.add(key)
    return a
paths={};prev={};switch=Counter();div=[];episodes=[];alt={};clocks=[];rdays=Counter()
for d in sorted(calendar):
    i=cal.index(d);raw,_,_=picks[d];q=chosen(raw)
    w=next((f for f in q if f in (N,S)),'P');r=q[0]if q else 'P'
    for ph in sorted(calendar[d]):
        pw,pr,phold,pc=prev.get(ph,('P',)*4)
        hold=phold if phold in q[:2]else r
        control=pc if extra(pc)and pc in q[:2]else r
        paths[d,ph]=(w,pr,r,hold,control,'|'.join(q),'|'.join(raw))
        assert extra(control)==extra(r) and extra(pc)==extra(pr)
        if extra(pr)!=extra(r):assert (pr,r)==(pc,control)
        for k,old,new in zip('WRHC',(pw,pr,phold,pc),(w,r,hold,control)):
            if old==new:continue
            what='半份' if 'P'in(old,new)else '池内' if extra(old)and extra(new)else '转出宽基' if extra(new)else '退回宽基' if extra(old)else '宽基互换'
            switch[k,what]+=1
            # Check only T+1 raw/hfq open+volume, not subsequent portfolio changes.
            for side,code in [('卖',old),('买',new)]:
                if code=='P':code=N if S in (old,new)else S
                rows=db.execute("select adj,open>0,volume>0,amount>0 from bars where code=? and date=?",(code,cal[i+1])).fetchall()
                assert len(rows)==2 and all(o==v==1 for _,o,v,_ in rows)
                miss=int(dict((a,t)for a,_,_,t in rows)['raw']!=1)
                clocks.append([k,d,cal[i+1],ph,what,side,code,miss])
        if extra(pr)and pr!=r and pr in q[:2]:episodes.append([d,ph,pr,r,raw.index(pr)+1,int(control!=r)])
        if r!=control:
            typ='同仓首处分歧' if pr==pc else '前期分歧延续'
            div.append([d,ph,pr,pc,r,control,typ,raw.index(control)+1,i])
        prev[ph]=w,r,hold,control
print('orders',Counter(x[0] for x in clocks),Counter(x[0]for x in clocks if x[-1]))
print('episodes/active',len(episodes),Counter((x[-2],x[-1])for x in episodes))
print('differences',len(div),Counter((x[-3],x[-2])for x in div))
dates={p:[day for day,phase in paths if phase==p]for p in prev}
def nexti(d,p):
    dd=dates[p];j=bisect_right(dd,d)
    return cal.index(dd[j])if j<len(dd)else len(cal)-1
cl=[];last_stop=-1;diffset=set();inter=[];days=Counter()
for t in div:
    d,p,pr,pc,r,h,typ,rawrank,i=t
    stop=nexti(d,p)
    if i>last_stop:cl.append([d,cal[stop],0,0,0])
    cl[-1][2]+=int(r!=h);cl[-1][3]+=int(pr==pc);cl[-1][4]+=int(pr==pc and rawrank==2)
    last_stop=max(stop,last_stop);cl[-1][1]=cal[last_stop]
    diffset.update(range(i,stop));days[typ]+=stop-i
    inter.append(t[:-1]+[cal[stop],stop-i,len(cl),int(pr==pc and rawrank==2)])
print('merged',cl,len(diffset),days)
print('R discretionary',len(episodes),len(div))
put('r4-domestic','信号日 分仓 R前 C前 R目标 C目标 来源 C当前去重前排名 右端不含 分仓日 合并段号 同仓且原始第二',inter)
put('r4-episodes','信号日 分仓 R前 R现 原仓原始名次 当期两路径是否不同',episodes)
# Look at old R ranking separately. Same-product test, not the cross-path count.
rawexit=[(d,p,old,new) for (d,p),(w,old,new,h,c,q,raw) in paths.items()if extra(old)and old!=new and raw.split('|')[1:2]==[old]]
print('R raw second',len(rawexit))
paired=Counter();checks=Counter()
for (d,p),(w,old,new,h,c,q,raw) in paths.items():
    pr,pc=alt.get(p,('P','P'));alt[p]=new,c
    assert old==pr
    paired[pr==pc,new==c,pr!=new,pc!=c]+=1
    if pr!=new and new in ('159509','159529'):checks[new]+=1
print('sync',paired,checks)
# Evidence for announced schedules only, limited scope. Absence is unknown.
sources=[["2026-01-19","公告全文","https://www.igwfmc.com/upload/20260119/20260119083751678.pdf"],["2026-01-26","公告全文","https://www.igwfmc.com/upload/20260126/20260126083631408.pdf"],["2026-02-02","报载摘录","https://epaper.cs.com.cn/zgzqb/html/2026-02/02/nw.D110000zgzqb_20260202_4-A12.htm"],["2026-02-09","公告全文","https://pdf.dfcfw.com/pdf/H2_AN202602081819825036_1.pdf"],["2026-04-01","公告全文","https://pdf.dfcfw.com/pdf/H2_AN202603311820916888_1.pdf"],["2026-04-09","公告全文","https://disc.static.szse.cn/download/disc/disk03/finalpage/2026-04-09/b29fb68d-2334-4e5d-966e-ec69747cdeea.PDF"],["2026-04-23","公告全文","https://static.cninfo.com.cn/finalpage/2026-04-23/1225144167.PDF"],["2026-06-23","公告全文","https://disc.static.szse.cn/disc/disk03/finalpage/2026-06-23/5215765b-4156-4d81-a03d-c75e37a53964.PDF"],["2026-07-01","转载","https://www.sohu.com/a/1043990126_120988533"],["2026-07-22","报道","https://www.nbd.com.cn/articles/2026-07-21/4490433.html"],["2026-08-03","公告全文","https://disc.static.szse.cn/disc/disk03/finalpage/2026-08-03/66c89e0f-2f62-4091-9534-b6f4249bbadd.PDF"]]
info={(dt,'159509'):(kind,url) for dt,kind,url in sources}
info['2025-08-22','159509']=('公告全文','https://epaper.cs.com.cn/zgzqb/images/2025-08/22/B028/zqB02822.pdf')
for dt in '04-01 04-09 05-27 06-17 08-01 08-08 08-15 08-22'.split():
    info['2025-'+dt,'159529']=('公告存档见原规划第四节','')
def detail(dt,code):
    return info.get((dt,code),('待核',''))
for basis in ('W','R','C','H'):
    rows=[x for x in clocks if x[0]==basis];tot=Counter()
    for a,b in zip(rows[0::2],rows[1::2]):
        assert a[:5]==b[:5] and a[5]=='卖' and b[5]=='买'
        flags=tuple((row[2],row[6]) in info for row in (a,b))
        typ={(0,0):'双方时间待核',(1,0):'卖方延后线索',(0,1):'买方延后线索',(1,1):'双方延后线索'}[flags]
        tot[typ]+=1
        for row in (a,b):row.extend([typ,*detail(row[2],row[6])])
    print('time',basis,tot)
put('r4-legs','路径 信号日 执行日 分仓 类型 方向 代码 原始额缺失或非正 延后线索非成交认定 该腿停至1030依据 159509公告或报道',clocks)
# Exposure: daily per-sleeve targets, not portfolio performance.
datepos={}
for d,p in paths:datepos[d,p]=paths[d,p][0]
wgt=[];inv=dict.fromkeys(prev,'P')
for d in cal[start:-1]:
    for p in inv:inv[p]=datepos.get((d,p),inv[p])
    wgt.append(sum({S:0,N:1,'P':.5}[v]for v in inv.values())/4)
print('W weight',statistics.mean(wgt),Counter(wgt),'late',statistics.mean(wgt[-991:]),Counter(wgt[-991:]))
# Inventory-trace recheck of the 17 dated rows, including 4 outgoing purchase price envelopes.
orders=defaultdict(dict)
for a,b in zip(clocks[::2],clocks[1::2]):
    if a[0] not in ('R','C'):continue
    k=a[2],a[3]
    assert a[0]not in orders[k]
    orders[k][a[0]]=(a[6],b[6])
same=[];unequal=[]
for (dt,p),o in orders.items():
    if o.get('R')==o.get('C'):
        same.append(dt);continue
    pair=[dt,p]
    for who in ('R','C'):pair+=list(o.get(who,('','')))
    unequal.append(pair)
print('equal',len(same),'different',len(unequal),'overlap with Aug',set(same)&{'2025-08-'+v for v in ('01','08','15','22')})
print('different orders',unequal)
put('r4-orders','拟执行日 分仓 R卖 R买 C卖 C买',unequal)

assert len(same)==74
quotes=[]
for dt,p,*row in unequal:
    for who,(x,y) in orders[dt,p].items():
        def rawbar(code):
            rec=db.execute("select open,low,high from bars where code=? and date=? and adj='raw'",(code,dt)).fetchone()
            op,lo,hi=rec
            assert 0<lo<=op<=hi
            return rec
        sell=rawbar(x)[0];buy,lo,hi=rawbar(y)
        quotes.append([dt,p,who,x,y,*[detail(dt,c)[0]for c in (x,y)],sell,buy,lo,hi,round((lo/buy-1)*10000,2),round((hi/buy-1)*10000,2),'未知','未知',detail(dt,'159509')[1]])
put('r4-quotes','拟执行日 分仓 路径 卖 买 卖方停至1030依据 买方停至1030依据 卖开 买开 买日低 买日高 买低比开bp 买高比开bp 卖款可用时间 随后首个可买价 当日159509来源',quotes)
# canonical fingerprints for independent reproduction without prior comparison files
for name,seq in [('daily',([d,q,[(k,u[k],format(sc[k],'.9f')) for k in codes if k in u]] for d,(q,sc,u) in picks.items())),
                 ('paths',([d,p,*v] for (d,p),v in paths.items()))]:
    print(name,hashlib.sha256((''.join(repr(x)+chr(10) for x in seq)).encode()).hexdigest())
for basis in ('W','R','C','H'):
    full=sum((.5 if x[4]=='半份' else 1)for x in clocks if x[0]==basis and x[5]=='卖')
    print(basis,full,sum(x[7] for x in clocks if x[0]==basis))
print('annual account saving in percentage points',[12*.9*2*c/(4*4.09)*100 for c in (.0005,.002)])
# Isolate effects of letting an existing broad holding wait. Compare target spells.
traces=defaultdict(list);delays=[];counts=Counter()
for (d,p),(w,old,r,h,c,top,raw) in paths.items():
    n=nexti(d,p)-cal.index(d)
    if extra(r):counts['off']+=n
    if h!=r:
        if extra(h):
            assert c==h
            counts['both']+=1
        else:
            assert c==r and extra(r)
            counts['wait']+=1;counts['wait_days']+=n
    traces[p].append((d,old,r,h,c,n))
for p,rows in traces.items():
    for i,(d,old,r,h,c,n) in enumerate(rows):
        if extra(r) and not extra(old):
            j=next(t for t in range(i,len(rows))if extra(rows[t][3]))
            assert j>i and rows[j][3]==r and all(extra(x[2]) for x in rows[i:j])
            delays.append([p,old,r,d,rows[j][0],j-i,sum(x[-1]for x in rows[i:j])])
delays.sort(key=lambda x:x[3])
print(counts,delays)
put('fix-delay','分仓 原宽基 转向目标 R首次信号日 前二路径首次信号日 推迟期数 推迟分仓日',delays)
# Supplement after inspecting the original 20 periods: propagate the prior plan's two ETF-NAV substitutions.
solo={}
for k,code in [('SPSIBI','159502'),('SPSIOP','159518')]:
    a=getnav(code)
    solo[k]=ffill(a,cal,10)
newprev={};sub=[];diff=[];newcases=set()
for (d,p),(w,old,r,h,c,top,raw) in paths.items():
    orig,sc,u=picks[d]
    i=cal.index(d);z=sc.copy();members=u.copy()
    for k,x in solo.items():
        v=x.get(cal[i-252]);v2=x.get(cal[i-22])
        if v and v2:
            z[k]=math.log(v2/v)
            if eligible[d][k]:members[k]=eligible[d][k]
        else:members.pop(k,None)
    pool=[members[k]for k in sorted((t for t in codes if t in members),key=lambda k:-z[k]) if z[k]>(z['SPX']+z['NDX'])/2]
    rr=pool[0] if pool else 'P'
    a,b=newprev.get(p,('P','P'))
    cc=b if extra(b) and b in chosen(pool)[:2]else rr
    newprev[p]=rr,cc
    if r!=rr:diff.append((d,p,r,rr))
    if rr!=cc:
        sub.append((d,p,a==b,pool.index(cc)+1))
        if a==b and pool.index(cc)==1:newcases.add((d,p,a,rr))
origcases={(row[0],row[1],row[2],row[4]) for row in inter if row[-1]}
print('sensitivity',diff,len(sub),sum(v[2] for v in sub),len(newcases))
print('unchanged',sorted(origcases&newcases),'lost',sorted(origcases-newcases),'added',sorted(newcases-origcases))
put('r4-sensitivity','信号日 分仓 原仓 换入 原口径可比 替代口径可比', [list(v)+[int(v in origcases),int(v in newcases)]for v in sorted(origcases|newcases)])

# Evidence checks for the corrected instrument universe. Missing does not mean "passed".
assert len(picks)==2611 and len(paths)==515 and len(calendar)==511
assert ('2026-03-02','第15日') not in paths
assert sum(n=='第15日' for d,n in paths)==128
assert [len(div),len(episodes),len(rawexit),len(diffset),len(cl)]==[19,14,10,202,2]
assert sum(v[-1]for v in inter)==5 and sum(v[-3] for v in inter)==385
assert len(same)==74 and len(unequal)==16 and len(quotes)==18
assert counts==dict(off=3539,both=19,wait=66,wait_days=1327)
assert len(delays)==9 and len(diff)==6 and len(sub)==20 and sum(v[2] for v in sub)==6
assert len(newcases)==3 and len(origcases&newcases)==2
for k,target in zip('WRCH',(62,81,69,69)):
    assert sum(.5 if x[4]=='半份' else 1 for x in clocks if x[0]==k and x[5]=='卖')==target
    assert sum(x[7]for x in clocks if x[0]==k)==2
assert len(noquote)==9 and all(f not in picks[d][2].values() for f,d in noquote)
def mscigap(d):
    k='MSCIUSA50'
    return bool(eligible[d][k]) and k not in picks[d][2]
def approx(d,t):
    a=cal.index(d)
    return (cal[a-251],cal[a-21]) if t=='index' else (cal[a-252],cal[a-22])
missing=[]; ledger=[];funds=Counter();offdays=Counter();flags=Counter()
for (d,p),(w,old,r,h,c,q,rank) in paths.items():
    sc,u=picks[d][1:]
    kind=('转入' if r!=old else '续持') if r!=w else '同宽基'
    n=nexti(d,p)-cal.index(d)
    if mscigap(d):missing.append((d,p,*approx(d,'index'),*approx(d,'nav'),r))
    # A broad fallback represents the research benchmark only, never a simulated trade.
    ledger.append((d,cal[cal.index(d)+1],p,old,r,w,h,c,kind,n,rank,q,len(u),
                   '缺美国50指数历史' if mscigap(d) else '',
                   '仅基准占位' if 'P' in (w,r) else '未模拟执行'))
    flags[kind]+=1
    if r!=w:
        funds[r]+=1;offdays[kind]+=n
put('fix-steps','信号日 拟执行日 分仓 R前 R W H C 改投分类 分仓日 过线 去重后 可排名数 美国50状态 订单状态',ledger)
put('fix-usa50','信号日 分仓 指数左端 指数右端 净值左端 净值右端 有资料标的第一',missing)
print('decisions',funds,flags,offdays)
print('MSCI gaps',len(missing),missing[0],missing[-1],len(set(x[0] for x in missing)))
print('MSCI first',min(t for t in picks if 'MSCIUSA50' in picks[t][2]))
print('fallback',Counter(d[:4]for (d,p),v in paths.items()if v[0]=='P'))
print('W and R counts',Counter(v[0] for v in paths.values()),Counter(v[2] for v in paths.values()))
assert (sum(funds.values()),funds['159509'])==(176,102)
assert [d for d,p in paths if d<'2024-01-15' and paths[d,p][2]=='159509'][0]=='2023-08-14'
assert len([1 for key,v in paths.items() if key[0]<'2024-01-15' and v[2]=='159509'])==20
assert all(c not in picks[d][2] or approx(d,'nav')[0]>=listed[nav[c]] for c in nav for d in picks)
assert len(missing)==48 and len(set(x[0]for x in missing))==47
assert flags=={'同宽基':339,'续持':140,'转入':36} and offdays=={'续持':2787,'转入':752}
assert sum(v[0]=='P' for v in paths.values())==33
print('tracked gaps',sum(x[9] for x in ledger if x[-2]),'days',sum(x[9] for x in ledger if x[-2] and x[4]=='159509'))
print('top',Counter(x[4]for x in ledger if x[-2]))
print('entry points',Counter(x[4] for x in ledger if x[8]=='转入'))
print('count original R in first',sum(extra(v[2]) and not extra(v[1]) for v in paths.values()))
print('matrix',Counter((x[4],x[5])for x in ledger if x[4]!=x[5]))
print('counts by signal',Counter(k[:4]for k in cal[start:-1]if mscigap(k)))
assert sum(x[9] for x in ledger if x[-2])==966
assert sum(x[9] for x in ledger if x[-2] and x[5]=='513100')==902
assert sorted((d,w)for (d,p),(w,*q) in paths.items() if d in ('2019-01-08','2019-01-15','2019-06-24','2019-06-28'))==[(d,'513100' if d!='2019-06-28' else '513500')for d in ('2019-01-08','2019-01-15','2019-06-24','2019-06-28')]
assert not any('P' in row[3:8] for row in ledger if row[0]>='2022-08-29')
# Scope checks on decisions only. Exclusions do not simulate an actual portfolio.
assert sum(d<'2022-08-29' for d,p in paths)==320
assert all(w==r for (d,p),(w,o,r,*rest) in paths.items() if d<'2022-08-29')
assert sum(x[0]=='W' and x[4]=='宽基互换' and x[5]=='卖' for x in clocks)==54
assert sum(x[0]=='R' and x[4]!='半份' and x[5]=='卖' for x in clocks)==73
assert set(x[2] for x in clocks if x[7])=={'2019-07-01'}
assert (len(missing),len(set(x[0] for x in missing)))==(48,47)
assert min(d for d in picks if 'MSCIUSA50' in picks[d][2])=='2024-12-03'
assert sum(w==1 for w in wgt)==1741 and sum(w==0 for w in wgt)==313
scope=[]
for tag,exc in [('全池',set()),('去纳指科技',{'159509'}),('再去美国50和道指',{'159509','513850','159577','513400'})]:
    cnt=Counter();months=set()
    for (d,p),(w,old,r,h,c,q,rank) in paths.items():
        if w==r:continue
        leaders=[f for f in q.split('|') if f not in exc]
        if leaders[0]!=w:
            cnt[leaders.index(w)]+=1;months.add(d[:7])
    scope.append([tag,sum(cnt.values()),len(months),cnt[1],sum(cnt.values())-cnt[1]])
assert [row[1:]for row in scope]==[[176,46,100,76],[109,33,69,40],[99,30,86,13]]
put('fix-scope','范围 改投决策 信号月 一个领先 多个领先',scope)
```
