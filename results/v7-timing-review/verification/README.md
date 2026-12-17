# V7 可复算核验包

先读 V7_择时验证记录.md。00 和 01 是两次计算前各自写下的探索约定。01 写于第一项之后。本文档、脚本和里程碑没有替代项目的正式登记。研究由同一负责人完成，第二套算法是自查，尚无外部独立评审。

## 无需联网的算术检查

解压后进入本目录，以 Python 3.11 或以上运行 `python verify.py`。仅使用标准库，无需安装包或下载行情。Windows 也可以用 `py -3.11 verify.py`。不要启用 -O，校验用到了 assert。核验会从 357 个月收益重算归因，检查公开对照的 6 个价格、两项终值、9 个方案的回补倍数、各期年化、移除危机、循环移位名次、第二篇年度合计及空仓代价。正常看到 PASS 01 到 04。

**刻意区分可验证的范围。** 这一步能查出表格和逐笔账算错，不能证明原始信号真实可见。线上源、商业数据使用权限和私人仓库访问权不随包分发。没有放入原始信用序列、完整基金日线或 349MB 项目数据库。

## 从原始输入重跑

按 feeds.json 的 repository_full_name、ref、path 提取对应 GitHub 提交的文件，各自用键名作为文件名放入 raw 目录。如 h3.csv、hg.csv、QQQ.csv、SPY.csv。h0、h8 和 hg 是长档旁证，ht2 是短档旁证。允许输入带截止日以后的行，脚本只解析 2026-09-30 及以前的有效行。inputs.sha.json 记录标准化有效行的摘要，错版终止。包含点号及空白的缺值按原档处理。在原始版本有访问权的前提下，可以用清单中的链接获取。保留本地文件，不要向公共仓库转传原始数据。

- other_feeds.json 中的 market 对应原项目 Git LFS 正文，另存 raw/market.sqlite。SHA256 为 0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8。只读，不写入。没有该文件时第一步只跳过境内日历，第二篇需此库的美股标普全收益指数。
- 第二篇把 other_feeds.json 中的 gw 存 raw/gw.csv。处理时用 yyyymm 与 CRSP_SPvw 列，原始 CSV 的 SHA256 为 74406a7ecca2897c89855d266dca34674e9cb7c96e7a2028d5a20609d7992798。TB3MS 用 FRED 月度表存成日期、百分数两列的 raw/tb.csv，日期为 YYYY-MM-01，首行为表头，取 1934-01 至 2020-03 的 1,035 行。2020 年 3 月以后的利率不参与。利率是近似，变动成本按持仓转换乘以 1 减单边费率。恒定费用版按同样方法。
- 原 FRED [表](https://fred.stlouisfed.org/data/BAMLH0A0HYM2)的 2024-08-13 至 2026-09-30 共 553 个非缺值已另行交叉核对。它是网络检索时的抄录校验，未打包，日常表的滚动保留范围会变化。两个 GitHub 档案的比对可用程序复算。

```sh
python replay.py raw rerun
python from_raw.py raw rerun
python saha.py raw rerun
python verify.py rerun
```

分别重建主账、以第二套代码和替代信用档重算 357 个信号及 9 × 4 个账户的逐日收益与回撤、重建第二篇、检查算术。源文件已核对的版本及路径见下面。脚本不访问网络。若数据不全请区别报告哪些步骤跳过，不能标记源级通过。

## 读表和限制

- checks/paper_months.csv 为论文代理的每月收益账，防御贡献在持股月记零。paper_summary 的 monthly_mdd 用月末净值。别和日收盘回撤混用。
- us_runs 中的 base、old、recent、from07、from13 对应主期、早段、近段及两个变更起点。d3、fee20、lag、stress 为延迟一天、20 基点、数据晚一月、三者合并。lag 只使用每个月固定滞后的数据，即使后来真实月份出现反转也不跳过旧指令。mix 的各半按成交后市值恢复，月初买卖共计费率乘开盘市值差的绝对值。利息、税、滑点不另加。美元复权价格是收益代理。
- us_roundtrips 记录信号观测日、卖出日、回补日、持有时这段能赚多少，以及实际增减份额。us_month_end 为月末资产净值。leaveout 只将指定组的相对贡献归零，账本不删除日期。rotation 为移位安慰剂。全年年数用实际日数除以 365.2425，美股日收盘含首笔费用，最终不强行清仓。年化差按未经舍入的值计算。
- 测试后增加了只留盈利交易的事后上限。verify.py 按固定完整往返遍历所有保留组合，脚本不会生成可供执行的最优规则。cn_calendar 和 cn_clock 只有境内观察机会。shift 的定义是按自然月推移。
- secondary_paper 和 secondary_annual 用年化对数收益和分年对数收益和。与项目 ^SP500TR 重叠 242 个月，CRSP_SPvw 代理与其月简单收益绝对差平均约 5.19 个基点、最大 39.68 个基点。secondary_spy、secondary_events、secondary_5y 是近段现金对照。2020 年 4 月起一段的首月就在场外，因此该段首月没有卖出费。原文抄录和逐笔计算分开。
- 口径与故障记录。首版自检假定回补数据观察日必在卖出之后，遇到延迟整月的单月空仓场景报错。修正为逐条核相应交易日和观察月的间隔、前后次序，另做原始行情独立重算。没有改变策略、时钟或收益。后加的 hg 仅核对长档，原有输入哈希未变。

## 固定来源

- [h3](https://github.com/maaurocp/Trading_Protocol/blob/bf64e83fa4c2a6e72c37d3883476dc81bd9d2e31/data/raw/fred_BAMLH0A0HYM2.csv)
- [h8](https://github.com/virajparmaj/Macroeconomic-Regime-Analysis-Credit-Risk-Forecasting/blob/a65852929fe58000adccd337a57e010de5998337/data/original/ICE%20BofA%20US%20High%20Yield%20Index%20Option-Adjusted%20Spread_BAMLH0A0HYM2.csv)
- [h0](https://github.com/csaladenes/eco-archive/blob/3e2674491969a6e14f7e0a707f8e23861724e033/BAMLH0A0HYM2.csv)
- [ht](https://github.com/jacobazu/market-hub/blob/df7ad829df97a1a4226a38e858311240b926e84f/fred/BAMLH0A0HYM2.csv)
- [ht2](https://github.com/salmonmisosoup/leverage-dashboard/blob/ead082117aa9ad0a8872d7c9841e9a73282708d0/data/fred_BAMLH0A0HYM2.csv)
- [vfitx](https://github.com/jason4835/Market-Prediction-Bot/blob/c8342caf78d9d9e524f9e7755b4bed23b5cd0713/data/prices/VFITX.csv)
- [ief2](https://github.com/jason4835/Market-Prediction-Bot/blob/c8342caf78d9d9e524f9e7755b4bed23b5cd0713/data/prices/IEF.csv)
- [SPY](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/17303ce3c21fefd361d250c38fbeb8359fc31d6e/data/research/country-etf/SPY.csv)
- [QQQ](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/17303ce3c21fefd361d250c38fbeb8359fc31d6e/data/research/country-etf/QQQ.csv)
- [hg](https://github.com/Vishnutejas-2005/DA_Project/blob/6cf5b8b14fa6fd3b125110beab5b40433222c09f/BAMLH0A0HYM2.csv)
- [gw](https://github.com/nkonts/replication-the-virtue-of-complexity-in-return-prediction/blob/40ab1c8b91a3053c25528f1326701fa38fd1b6a6/data/PredictorData2021%20-%20Monthly.csv)
- [tb](https://fred.stlouisfed.org/data/TB3MS)
- [market](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/blob/a2fa724609c0dfa81b1460cc9731513f5d9c5081/data/market.sqlite)
