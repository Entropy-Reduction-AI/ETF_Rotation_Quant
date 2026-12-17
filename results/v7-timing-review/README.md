# V7 择时评审材料

**先读[第二次独立评审委托](../../operations/planning/2026-12-17-v7-timing-review.md)。** 这里保存的是已交付的研究快照。评审中新发现的错误请单独记录，保留待审样本。历史文稿中的“下一步”和“主检验”代表当时的意见。

## 两次探索分别回答了什么

| 材料 | 范围 | 证据地位 |
| --- | --- | --- |
| [早期纳指方案](earlier/initial-proposal.md)及[集中型基金试算](earlier/V7_集中型基金择时试算.md) | 十个月均线单用，或加失业率、穆迪利差。普通纳指与两只新品、持有与分批交易 | 有境内已见历史的探索。未冻结，选中两只新品存在事后选择 |
| [本轮约定](verification/00_试算前约定.md)和[后加的第二项](verification/01_第二篇对照约定.md) | Harris 高收益债利差单独触发，Saha 与 Xu 单独复核，另有 200 日线公开交易对照 | 美元代理试算，境内只数机会。首发时点与原论文完整数据未核齐 |
| [本轮判断](verification/V7_择时验证记录.md) | 六类方法筛选，成交时钟、各半组合、最佳交易与危机分组、现金与中债的归因 | 可复算的研究判断，等候外部独立评审 |

## 怎么核账

**第一层，离线检查。** 在仓库根目录用 Python 3.11 以上运行。两条命令只读已导出的账。请勿用 `-O` 关闭断言。

```sh
python3 results/v7-timing-review/verification/verify.py
python3 results/v7-timing-review/earlier/核对关键数字.py
```

第一条检查[本轮清单](verification/manifest.json)与算术。第二条复查早期分批年化、三个区间的八种取舍及溢价分解。通过不证明交易可成交、数据当时已发布或策略能持续赚钱。

**第二层，原始输入与独立计算。** [本轮复算说明](verification/README.md)列出固定的来源提交、只读行情库摘要、命令与缺件影响。请在一次性副本中按原样复算，输出放到另一个目录。原始库及第三方行情不随本 PR 分发。原始文件缺失时，照实记录哪一步未验证。两套算法由同一研究负责人执行过，独立评审尚未完成。

**早期账本。** 为缩短 PR 的文本差异，[四份较大的派生表](earlier/ledgers.zip)单独压缩，仅含 `out/fills.csv`、`out/orders.csv`、`out/paths_capacity.csv`、`out/results.csv`。其余派生表可直接浏览。在仓库的临时副本中执行以下命令可以离线核对分批资金和份额，第三行不需要行情库。没有原始库时，早期脚本明确跳过源级部分。

```sh
cd results/v7-timing-review/earlier
python3 -m zipfile -e ledgers.zip .
python3 verify.py
```

[早期原包说明](earlier/复算说明.md)用于解释复权、量额、时钟和各列单位。该文档描述旧包的目录结构，读本 PR 时先按上文解开四份表。[原包哈希列表](earlier/original-checksums.txt)保留了两份当时的终端日志条目，PR 省去日志。所有原包脚本、方案、说明、派生状态及 CSV 均按原字节保留。额外的 `initial-proposal.md` 是更早的讨论稿。压缩包 SHA-256 为 `3fbbc4635d2633ebc1a1b97e3145df501fc0554269128a2cc4a21d2209226153`。

## 复核时请标明

- 读到哪一层。导出账核对、原始输入重建和自行独立实现分开报告。
- 本轮大盘代理按月末归因，QQQ 账户按次月第 2 个美国交易日开盘估价，境内观察日另推。不能混作同一成交时刻。
- 项目既有[独立复审](../../operations/planning/2026-12-17-v7-independent-review.md)针对此前五轮轮动研究。本轮另行评审，不能沿用上次的批准或否决。
