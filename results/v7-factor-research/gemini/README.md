# V7 并行研究｜Gemini 独立首稿可复算底稿

## Metadata

- Project: ETF_Rotation_Quant
- Task: v7-factor-gemini
- Date: 2026-12-18（Asia/Taipei）
- Starting Commit: `a9702a80e90fecc258f51021d86de95fd98c41f3`（`cursor/v7-factor-parallel-research`）
- Report: [2026-12-18-v7-factor-gemini.md](../../../operations/reviews/2026-12-18-v7-factor-gemini.md)

## 文件清单与口径说明

| 文件 | 用途 | 关键边界与说明 |
| --- | --- | --- |
| [reproduce.py](./reproduce.py) | 零第三方依赖生成与双层核验脚本 | 仅用 Python 3.11+ 标准库；`--db` 强制校验 SHA-256 并以 `mode=ro&immutable=1` + `query_only=ON` 只读打开 |
| [sources.csv](./sources.csv) | 原件索引与检索缺口登记（16 条） | 标注原件版本、页码、证据属性（实盘/指数记录/论文/营销/监管公告）与可复现缺口 |
| [synthetic_paths.csv](./synthetic_paths.csv) | 成对合成反例路径（`P1_whipsaw` vs `P2_trend`） | 预先给定 $t=0$ 同态，零真实行情介入；含 4 个月度持有期价格与领先幅度 |
| [switch_vs_hold_ledger.csv](./switch_vs_hold_ledger.csv) | 逐腿自融资换仓与持仓账本（72 行） | 6 组策略 × 3 档单边费率（`0 / 5 / 20` bps），含漂移后权重、卖额、买额、卖费、买费、末期份额 |
| [pair34_attribution.csv](./pair34_attribution.csv) | [pair.csv](../../v7-signal-evaluation/pair.csv) 34 期归因底稿 | 逐行标清场价/汇率/美股/净值可见边界，并做 `33` 完整区间 vs `34` 含末段乘法分解 |
| [usability_2014_2026.csv](./usability_2014_2026.csv) | `2014-01..2026-09` 纯可用性审计（153 行） | **严禁含任何收益列**；独立报告分母 `153 / 152 / 151` 与停牌、拆分、涨跌停、长假、缺额落位 |

## 输入版本钉死

- **起点提交**：`a9702a80e90fecc258f51021d86de95fd98c41f3`
- **34 期场内基准表**：[results/v7-signal-evaluation/pair.csv](../../v7-signal-evaluation/pair.csv)（34 行，`2023-12-01..2026-09-30`）
- **行情数据库**：`data/market.sqlite`（Git LFS `sha256:0245876256527dda58145c770d75f342e7514b74a8c2cf1213fecfb713bf72f8`，所有查询硬性限制 `date <= '2026-09-30'`）

## 复算命令与预期输出

```bash
# 1. 离线全量重算（仅需 Python 3.11+ 标准库，无第三方包与数据库依赖）
python3 results/v7-factor-research/gemini/reproduce.py

# 2. 源级只读数据库核验（需传入已拉取的 Git LFS market.sqlite 路径）
python3 results/v7-factor-research/gemini/reproduce.py --db data/market.sqlite
```

两条命令均应以退出码 `0` 结束并输出：

- `Synthetic paths & double-leg trade ledger verified`：确认 `P1_whipsaw` 下 `Full_Immediate` 四笔费率为 `20.08 bps`（单边 `5 bps`）/ `80.08 bps`（单边 `20 bps`），`Half_Immediate_TradeOnFlip` 四笔费率为 `10.03 / 40.07 bps`；`P2_trend` 下 `Full_Hysteresis_2pct` 净亏 `-3.275% / -3.265%`、`Full_Lock_100pctA` 净亏 `-10.495% / -10.155%`。
- `Attribution 33_complete`：`ETF-NAV = +5.9492 pp`（`PurePrem = +5.2348 pp`, `Offset = +0.7144 pp`, `Track = -0.6292 pp`），相对因果美股指数 `9/33` 次胜负翻转。
- `Attribution 34_all_with_partial`：`ETF-NAV = +11.0067 pp`（`PurePrem = +12.1818 pp`, `Offset = -1.1751 pp`, `Track = -0.9282 pp`），相对因果美股指数 `9/34` 次胜负翻转。
- `Usability 2014-01..2026-09 (ZERO returns)`：三套分母 `T=153 / T+1=152 / CompleteHold=151`；长假（≥2 / ≥4 美股日）`37 / 25` 次落在 `T→T+1`；拆分停牌 `0` 次落在 `T+1`、`2` 次在持有段内；收盘涨跌停 `0` 次在 `T+1`，盘中触及 `±9.5%` 有 `1` 次落在 `T+1`（`2026-06-01` `513100`）。
- 末尾打印 `ALL_CHECKS_PASSED`。
