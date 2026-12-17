# V7 第 4 轮｜为换第一付的成本，有证据能赚回来吗？

2026-12-17 · Asia/Taipei · ETF_Rotation_Quant · v7-action-value-plan · 规划附件 · 研究负责人自核，待独立复核

**目前没有足够证据。** 保留“每次选第一”作原对照，暂不把“留第二”写进规则。费用确实少了，境内只找到高度重叠、对信号来源敏感的事例。美国行业的换位结果也不足以证明境内策略能赚到差额。独立复审准备完成 4/5。等 Owner 查看，第 5 轮未开始。

[主规划](./2026-12-15-v7-action-value-plan.md) · [第 3 轮结束时的版本](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/operations/planning/2026-12-15-v7-action-value-plan.md) · [检验约定提交](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/commit/5eac4b6f8efa7e2a01c3f5058e1819292999bcfe) · [计算前更正提交](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/commit/685a326a792e0c196a6827d140b5f58d02620d66)

## 一、逐步复核顺序

请每位评审各自从第 1 轮重做。先记录独立结果，再对照本表。若不一致，请给出最早差异的日期、输入列、期望与实得、连带影响。后续结论只能在其所依赖的步骤成立时保留。下列是自核范围，不代表另有评审人确认。

| 步骤 | 复算入口和检查 | 对不上时先撤回什么 |
| --- | --- | --- |
| 1 对照 | 主规划第三节。P 为各半，W 只切换宽基，R 可选合格扩展 ETF，四份资金各自从 P 开始。重核 512 个信号日、516 条决策、4 个重合日，检查核心九成与全账户的分母 | 不能比较 R−W 或相对全额 P 的贡献。两种比较也不能直接相加 |
| 2 载体 | 主规划第二、四、五节及末尾来源。按当时已上市且流动性过线的载体重建 2,611 天，核对代码、动量、每日 W 和 R。LOF 可作已登记的信号接续，不进入 ETF 订单。对照消费指数、主题回填与净值滞后 | 对应日期的排名和后续路径。不得以事后更有利的净值替换 |
| 3 目标和费用 | 主规划第一、六节。先放宽全部留仓，再固定进出宽基日。分别核对 9 次推迟、917 个分仓日、27 与 15 次内部换仓及 20 期分歧。核查初始半份和费用分母 | 暂停“节约”的主张，先分开晚进与少换 |
| 4 外部和成交 | 以下各表、三段代码。重建每月可见窗口和配对，先查数据与更正顺序，再查零费、两半段、删极值、固定仓及同风险反例。最后逐笔检查同一份资金的可用顺序 | 任何一步不支持，都不能将外部数字当作境内可兑现增量。缺报价只判未知 |

**研究边界。** 外部检验按此前写入的约定。原约定把 10 行业列名 HiTec 写进 12 行业表。下载核对表头与 SIC 后、计算前已另行更正为 BusEq，未改样本。首条约定和更正均保留。归并分歧、筛出 5 次及替代净值传导是看过境内目标后的补充诊断，未事先锁定这些细分。没有读取 20 个分歧期的后续表现来判断输赢，没有调整业务代码、改变溢价规则或生成境内收益曲线。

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

收费从零提高到单边 20 基点，差额均值再少约 40.21 基点。**只有最高费用档的区间全为负。** 零费和低费下仍允许换仓有益，不能宣称第二名有稳定预测力。不能把 84.41 基点当作少换一次必赚的收益，也不能乘境内的 12 次或 20 期。

## 三、长期偏重一个行业，能解释多少？

B 只用 BusEq 商业设备组合与 Mkt−RF 加 RF 的美国全市场。行业包括计算机、电子和软件等，全市场本身也含该行业。两者均非纳指或标普替身。动态组合把仓位放在动量更高的一边。w 为行业权重，d 为行业减市场的当月收益。比较每月恢复同一权重的静态配置。上表的 100% 指全仓 BusEq。

- 相对各半，月均 10.941 基点分解为平均倾斜 −0.144 加切换时点 11.085。即 (E[w]−0.5)E[d] 加 E[(w−E[w])d]。样本中的正差不能全部归给静态倾斜。这里 w 均值仅 49.15%，和境内 W 的 78.83% 纳指目标明显不同。
- 75% 参照已看过的境内暴露取整，属于解释性对照。相对它只剩 6.74 基点，区间过零。相对全仓行业，前后段从 −2.96 转到 +8.03。不能认定动态方案稳定占优。
- 反过来，按各段实际月超额波动率把四组都降到最小值，余款放 RF，相对 75% 和 100% 的区间都在零以上。相对各半的区间又跨零。这个结果支持继续区分风险和时点，不能充当事前交易方案。这里的事后风险比例、均值和美元收益均不得进入境内目标。

## 四、回到境内，哪些决定真的可比？

H 为原仓仍在去重后前二就留，C 仅对扩展池原仓允许这样做。两者都只用于归因。原榜先筛合格，NBI 与 SPSIBI 同属生科只留更高一只。以下“原始第二”指过线后、行业去重前。各期按信号日至同分仓下一信号日前，最后截到 2026-09-30 之前。

1. W、R、H、C 各有 152、190、166、166 条目标交易腿，初始调整等半份换出按半计，折整份单向换出为 64、83、71、71。每组均有 6 条原始成交额缺失或非正，不能据两套日线正开盘和成交量认定成交。W 在 2,611 天的日均纳指目标为 78.825%，末 991 天为 76.211%。
2. H 推迟了全部 9 次进入，46 期共 917 个分仓日。C 与 R 的 9 次进入和 5 次退出日期、方向及代码完全相同，均偏离宽基 3,129 个分仓日。R 池内换 27 次，C 换 15 次。按 4.09 年、核心九成、四份等本金、单边 5 至 20 基点，名义节约每年约 0.066–0.264 个账户百分点。未计净额撮合、仓位漂移和成交失败。
3. R 和 C 有 20 个分仓期的目标不同，385 个分仓日，重叠或相接合并后 202 个交易日。仅两段，分别为 [2025-03-07, 2025-04-22) 与 [2026-01-16, 2026-09-30)。各有 2 期和 18 期，后一段在样本末截断。两段也不假定相互独立。
4. 20 期中 12 期从不同原仓出发，8 期从同仓分开。后者有 3 次是两只生科排在前面，原仓经去重才从第三变为第二。剩下 5 次更像外部事件，全部涉及 159509。20 期里常见的“留 159509、R 选 159502”有 15 期，恰为上述 12 加 3，严格可比的 5 次中没有这个方向。反向有 2 次。
5. 单看 R 自己，卖出时原仓仍属去重后前二有 14 次。若直接按原始第二算则有 11 次，原 14 次扣去 4 次原始第三，再补上 2026-03-02 同属生科的 513290 换 159502。这个问题不要求 C 从同一原仓出发，不能拿 14 或 11 代替前述 8 或 5。

**追加反证。** 沿用上一版已列的生科、油气替代信号，改用 159502、159518 自身净值，沿用两日滞后、相同载体资格和缺数处理。直接换了 6 条 R 目标，均转向 159502，分别是 2026-01-09、01-23、03-31、04-08、06-22、06-30。重新递推 C 后，20、8、5 变成 21、6、3。按信号日、分仓、原仓、拟换入代码同时匹配，交集只有 2 次。只验证信号敏感性，不选看起来表现好的数据源。

| 信号日 | 分仓 | 原仓 | 换入 | 原口径可比 | 替代口径可比 |
| --- | --- | --- | --- | --- | --- |
| 2025-03-07 | 第5日 | 159509 | 513850 | 1 | 1 |
| 2025-03-21 | 第15日 | 159509 | 513850 | 1 | 1 |
| 2026-01-09 | 第5日 | 159509 | 159502 | 0 | 1 |
| 2026-01-23 | 第15日 | 159509 | 513290 | 1 | 0 |
| 2026-06-22 | 第15日 | 159502 | 159509 | 1 | 0 |
| 2026-06-30 | 月末 | 159502 | 159509 | 1 | 0 |

1 表示该口径下满足同仓分开且去重前原仓恰是第二。保留的两次都是 2025 年 3 月纳指科技换美国 50。**要证明普遍的换位优势，至少要有不依赖 159509、不同阶段并且可执行的其他例子。现有样本做不到。**

## 五、把目标翻译成订单后，哪里可能出错？

两条路径共有 80 笔相同名义换仓。有差异的 16 个拟执行日中，13 日只有 R 换，1 日只有 C 换，2 日都换但卖出的基金不同。下表列 18 笔，每一行都假定此前动作已完成。若上次未成交，需按真实库存递推，后来的相同订单也不能直接对消。2025 年 8 月标普消费的四次拟卖出都在相同订单中，详见主规划第四节。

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
| 2026-03-03 | 第15日 R | 513290 至 159502 | 1.517 | 1.287 | 1.273 至 1.287 | 待核 |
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
- 预有足额现金，或卖款在买方竞价可用，保留开盘成交可能。否则要在卖款可用后重新取价。同一场竞价不预支本次卖款。无卖出成交则保留原仓，部分成交按实际份额记，卖出已成而买入未成则记可用或待到账现金。缺记录标未知，不擅自记成持有、空仓或成交。
- 2026-01-26，513290 的日低和日高相对开盘仅提供 −117.26 到 +19.54 基点的全天边界。它们可能早于卖出，不能取中点或极值代替买价。2026-04-23，两条路径都拟买 159518，卖出标的不同，资金到位先后可能改变实得份额。
- [核过的公开分钟资料覆盖表](https://huggingface.co/datasets/neigezhu/china-etf-1min-ohlcv/blob/main/metadata/coverage_by_instrument.csv)不含所需的 159509、159529、513100。[其他历史数据服务](https://docs.zhundata.cn/hist-data-cloud.html)未取得相应数据。没有可匹配的成交回报与资金可用记录。分钟线最多可近似时段，不能还原排队与本人实际成交。D40 与 D58 继续分列，不新增黑名单。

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
    Path(tag).write_text(code, encoding='utf-8')
```

- 从 [12 行业 ZIP](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp/12_Industry_Portfolios_CSV.zip) 与 [三因子 ZIP](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip) 取原名文件。比对[更正记录](./2026-12-17-v7-round4-industry-correction.md)中的 ZIP 哈希。两表分别只取首个月表至 200512，字段去空格、逗号拼接、每行 LF。代码核对此段 SHA256。原件在线更新后，若 ZIP 不同但前缀相同，只可称样本内容相符。前缀改变则停止精确复现，另列版本差异。未把原始数据放入仓库。
- 将 [Git LFS 行情库](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/data/market.sqlite)真文件放为 `market.sqlite`，349163520 字节。[消费指数原始归档](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/incoming/grok-d37-index-20261116/d37-longhist-20261118/theme-SP5CSSUP-ft-usd-pr-daily-20221125-20261116.csv)存为 `sp5.csv`。哈希写在代码里。信号读至 2026-09-30，只核拟执行日原始开高低和成交字段，不结算持仓收益。
- 依次执行 `python external.py`、`python check_external.py` 和 `python domestic.py`。第二套算法用滚动对数与历年出现次数，第一套用连乘与实际抽样拼接。146 条月份及行业、438 个配对值和 60 个汇总值均吻合至 CSV 舍入误差，汇总最大绝对差低于 0.0000005。两套算法共享数据与问题定义，无法排除共同误解。
- 可选的五张 v7 表仅作上轮输出对照。缺表时打印跳过，原始重建仍运行。每日和分仓的规范摘要应分别为 `3d6a94c5015ae9566f01f5986033f8d80c7d5e024742c37dd38c987f91d51168`、`1efc6dc2da0e257a01d1782d4cf5e45adb2eaa6fd4f985df1bd21af502d3369b`。复算时应另核历史披露时点、主题指数回填、指数与 ETF 跟踪差异、腾讯减法复权和份额折算假跳空。数值复现不解决这些问题。

| 输出或可选对照 | SHA256 |
| --- | --- |
| r4-domestic.csv | `6dda4544336cf8c8b8715dbffa5827c5a4cc115711f4e01308b53c391a385ed4` |
| r4-episodes.csv | `1f7e2d1f0a1941b7e84dec3af54720a698257a72823c595ac4a84ae56511b6ca` |
| r4-estimates.csv | `eab9174bf39c524db1a336c75ae744afad703ea537c2d852d14863d5d9a05071` |
| r4-events.csv | `b440a31eea9627dd35c564c853a18712775c5a92016a88a115a5f48bc7d2d232` |
| r4-legs.csv | `5191d9f8dc6bc15ab3c713d118aafb1a351e9329c5724273e52cc9a676ae8837` |
| r4-orders.csv | `1e377c7c7c6ad755f31b20077e727c66114238a92d8f9bd4dae657c86715b61a` |
| r4-quotes.csv | `79c8886f9fac2660503ba438894c2236bc334515468562fecc2c18348ca80da0` |
| r4-sensitivity.csv | `5b643987b07de904dfedb9508e98c95170e1f2e5a1db6c69f98555f041922a04` |
| v7-candidates.csv | `b2bc31015935eec6ba2dad041240e6f1b2e1faf0ab618581182b14f223dadb77` |
| v7-clock.csv | `aa47ab8fe47b9a74af636a737315b4ba059b662c4adbad025fc2b76f015e076c` |
| v7-decisions.csv | `4dd328a3d3f665da3856f31f0ce4666bbc78628320c335a589eb35f579e7158f` |
| v7-entry.csv | `1a150084342b5e3809a11e18c93e52a1634563e6f511693174c01838f2c6e1a1` |
| v7-targets.csv | `e12332fe4c41bab109f4ee234457a46e6a3f555b98a35f59f1520b609b77e6b0` |

<details>
<summary>external.py</summary>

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
```

</details>

<details>
<summary>check_external.py</summary>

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
```

</details>

<details>
<summary>domestic.py</summary>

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
def level(k):
    idx=col(k) if k!='MSCIUSA50' else {}
    extra=k in nav or k=='NDXTMC'
    if k=='SP5CSSUP':
        hist={}
        with open('sp5.csv')as fh:
            for row in csv.DictReader(fh):
                if row['date']>end:break
                hist[row['date']]=float(row['close'])
        assert len(idx)==294 and all(hist[t]==p for t,p in idx.items())
        idx=hist
    fx=col('USDCNY') if extra else col('USDCNY','v4_series','close',"kind='fx'")
    fx=ffill(fx,idx)
    z={t:p*fx[t]for t,p in idx.items()if t in fx}
    if k in nav:
        a=col(nav[k],'fund_nav','unit_nav','1')
        adj=1;last=None
        for d,p in a.items():
            if last and p/last<.7:adj*=round(last/p)
            a[d]=p*adj;last=p
        if not z:z=a
        else:
            tail=max(z);ratio=z[tail]/a[max(d for d in a if d<=tail)]
            z.update({d:p*ratio for d,p in a.items() if d>tail})
    return ffill(z,cal,10 if extra else None)
levels={k:level(k)for k in codes}
# rolling medians computed on the carrier's own days, missing amounts count as zero
liq={}
for f in itertools.chain(*codes.values()):
    days=[r[0] for r in db.execute("select date from v4_series where kind='backward' and close is not null and code=? and date<=? order by date",(f,end))]
    amounts=col(f,name='amount')
    seq=[amounts.get(d,0)for d in days]
    liq[f]=ffill({d:statistics.median(seq[max(i-4,0):i+1])for i,d in enumerate(days)},cal)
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
if Path('v7-candidates.csv').is_file():
    for r in read('v7-candidates'):
        q,sc,u=picks[r['date']]
        assert u.get(r['R'],r['R'])==(q[0] if q else 'P')
        assert u.get(r['W'],r['W'])==next((t for t in q if t in (S,N)),'P')
        for k in codes:
            assert r[k]==u.get(k,''),(r['date'],k,r[k],u.get(k))
            if r[k]:assert abs(sc[k]-float(r[k+'_12-1_log']))<=5.01e-10
    assert len(read('v7-candidates'))==len(picks)==2611
    assert set(picks)=={r['date']for r in read('v7-candidates')}
    print('daily candidates OK')
else:print('Not supplied, skipped comparison with v7-candidates.csv')
calendar=defaultdict(list)
for i,d in enumerate(cal[:-1]):
    if d>='2016-01-01' and cal[i-1][:7]!=d[:7]:
        for n in (5,10,15):
            if i+n-1<len(cal)-1:calendar[cal[i+n-1]].append('第%d日'%n)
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
if Path('v7-decisions.csv').is_file():
    a=read('v7-decisions')
    assert len(a)==len(paths)==len({(t['信号日'],t['分仓'])for t in a})==516
    for t in a:
        k=t['信号日'],t['分仓']
        x=tuple(t[key] for key in ['本期W','原R','本期R','前二路径新目标','固定入场只在扩展池内留前二_归因目标','同行业去重后过线排名','过线原始排名'])
        assert paths[k]==x,(k,paths[k],x)
    print('516 paths OK',switch)
else:print('Not supplied, skipped comparison with v7-decisions.csv')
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
print('R discretionary',episodes)
put('r4-domestic','信号日 分仓 R前 C前 R目标 C目标 来源 C当前去重前排名 右端不含 分仓日 合并段号 同仓且原始第二',inter)
put('r4-episodes','信号日 分仓 R前 R现 原仓原始名次 当期两路径是否不同',episodes)
# Look at old R ranking separately. Same-product test, not the cross-path count.
rawexit=[(d,p,old,new) for (d,p),(w,old,new,h,c,q,raw) in paths.items()if extra(old)and old!=new and raw.split('|')[1:2]==[old]]
print('R raw directly 2nd',len(rawexit),'missing from 14', [v for v in rawexit if v[0]not in [t[0]for t in episodes]])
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
    info['2025-'+dt,'159529']=('公告全文见规划第四节','')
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
if Path('v7-clock.csv').is_file():
    book=read('v7-clock')
    cross=[(d,p,old,new) for (d,p),(w,old,new,h,c,q,raw) in paths.items() if '159529' in (old,new)]
    assert len(book)==len(cross)==17
    for (d,p,x,y),t in zip(cross,book):
        dt=cal[cal.index(d)+1]
        assert (d,p,dt,x,y)==tuple(t[k]for k in ['信号日','分仓','次交易日','原目标代码','新目标代码'])
        def price(c):
            return db.execute("select open,low,high from bars where code=? and date=? and adj='raw'",(c,dt)).fetchone()
        assert (price(x)[0],*price(y))==tuple(float(t[k])for k in ['原目标原始开盘','新目标原始开盘','新目标全天低','新目标全天高'])
else:print('Not supplied, skipped comparison with v7-clock.csv')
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
assert len({t[0] for t in unequal})==16

assert len(picks)==2611 and len(paths)==516 and len(calendar)==512
assert [len(div),len(episodes),len(rawexit),len(diffset),len(cl)]==[20,14,11,202,2]
assert sum(v[-1]for v in inter)==5 and all('159509' in v[4:6] for v in inter if v[-1])
assert sum(v[4:6]==['159502','159509']for v in div)==15
assert sum(v[-3] for v in inter)==385
assert len(same)==80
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
assert len(quotes)==18
put('r4-quotes','拟执行日 分仓 路径 卖 买 卖方停至1030依据 买方停至1030依据 卖开 买开 买日低 买日高 买低比开bp 买高比开bp 卖款可用时间 随后首个可买价 当日159509来源',quotes)
# canonical fingerprints for independent reproduction without prior comparison files
for name,seq in [('daily',([d,q,[(k,u[k],format(sc[k],'.9f')) for k in codes if k in u]] for d,(q,sc,u) in picks.items())),
                 ('paths',([d,p,*v] for (d,p),v in paths.items()))]:
    print(name,hashlib.sha256((''.join(repr(x)+chr(10) for x in seq)).encode()).hexdigest())
for basis in ('W','R','C','H'):
    full=sum((.5 if x[4]=='半份' else 1)for x in clocks if x[0]==basis and x[5]=='卖')
    print(basis,full)
    assert full==dict(W=64,R=83,C=71,H=71)[basis]
    assert sum(x[7]for x in clocks if x[0]==basis)==6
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
assert counts==dict(off=3129,both=20,wait=46,wait_days=917)
assert len(delays)==9 and statistics.median(x[5] for x in delays)==5
if Path('v7-entry.csv').is_file():
    assert [[str(v) for v in t]for t in delays]==[list(t.values())for t in read('v7-entry')]
else:print('Not supplied, skipped comparison with v7-entry.csv')
# Supplement after inspecting the 20 periods: propagate the prior plan's two ETF-NAV substitutions.
solo={}
for k,code in [('SPSIBI','159502'),('SPSIOP','159518')]:
    a=col(code,'fund_nav','unit_nav','1');adj=1;last=None
    for d,v in a.items():
        if last and v/last<.7:adj*=round(last/v)
        a[d]=v*adj;last=v
    solo[k]=ffill(a,cal,10)
if Path('v7-targets.csv').is_file():
    oldsolo={(z['信号日'],z['分仓']):z['生科油气改用ETF净值']for z in read('v7-targets')}
    assert set(oldsolo)==set(paths)
else:
    oldsolo=None;print('Not supplied, skipped comparison with v7-targets.csv')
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
    if oldsolo is not None:
        assert rr==oldsolo[d,p],(d,p,oldsolo[d,p],rr)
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
assert len(diff)==6 and len(sub)==21 and sum(v[2] for v in sub)==6
assert len(newcases)==3 and len(origcases&newcases)==2
put('r4-sensitivity','信号日 分仓 原仓 换入 原口径可比 替代口径可比', [list(v)+[int(v in origcases),int(v in newcases)]for v in sorted(origcases|newcases)])
```

</details>

