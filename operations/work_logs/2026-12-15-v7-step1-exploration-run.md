# v7 第 1 步探矿与第 2A 步压测运行记录

## Metadata

- **Project**: `ETF_Rotation_Quant`
- **Task**: `v7-step1-exploration-run`
- **Date**: `2026-12-15`
- **Owner**: `L. Loric`
- **Route**: `direct-execute`
- **Source of truth**: `AGENTS.md`

---

## 1. Goal

复现并固化 v7 第 1 步四引擎“0 信息价值探矿”（`probe1`–`probe3`）及第 2A 步精准杠杆与跨资产压测（`probe4`）到仓库可追溯目录（`scripts/v7_preflight/`、`results/v7-step1-exploration/`），留存准确命令行、输入依赖、关键核验锚点与完整 SHA256 指纹，供外部 Agent 复算审计（`R1`）。

---

## 2. Scope / Changes

- 迁移并通用化路径参数（支持 `--out`、`--research-dir` 与环境变量 `V7_RESEARCH_DIR`，纯 Python 3.12 标准库执行）：
  - `scripts/v7_preflight/probe1_levered_core.py`
  - `scripts/v7_preflight/probe2_nonlinear_factors.py`
  - `scripts/v7_preflight/probe3_micro_and_panic.py`
- 新增并完成第 2A 步红队压测脚本：
  - `scripts/v7_preflight/probe4_targeted_margin_and_mix.py`
- 生成并校验结果与独立浏览报告：
  - `results/v7-step1-exploration/probe1.json`
  - `results/v7-step1-exploration/probe2.json`
  - `results/v7-step1-exploration/probe3.json`
  - `results/v7-step1-exploration/probe4.json`
  - `results/v7-step1-exploration/report.html`
- 配套规划与派发文档：
  - `operations/planning/2026-12-15-grok-tasks-v7-step2-crossasset-data.md`
  - `operations/planning/2026-12-15-v7-step1-exploration-and-step2-plan.md`

---

## 3. 输入数据与外部依赖说明

1. 仓库内已签收输入：
   - `results/v6/oneshot/returns-daily.csv`（SHA256: `d8cb25d7f014409124bf7db61013b119884bf3a39cd6ce91e623cdcbfcfcfbce`）
   - `results/v6/oneshot/manifest.json`（SHA256: `b1f98f8fcaab15aa307af18a63575c7581cdf14cfcc9552eb043df7abc532aa1`）
2. 外部研究数据集依赖（本分支不直接打包二进制大文件）：
   - `probe1`–`probe4` 依赖未合并分支 **PR #406**（`cursor/v7-research-data-812e`）提供的长历史/申万/French 49/海外 ETF 研究数据集。复现时需通过 `--research-dir <path>` 或环境变量 `V7_RESEARCH_DIR` 指向 PR #406 的研究数据目录；缺失目录时脚本已内置明确提示。

---

## 4. 复现命令与关键核验锚点

### 4.1 第 1 步探矿（`probe1`–`probe3`）

```bash
V7_RESEARCH_DIR=<path-to-pr406-research-data> python3 scripts/v7_preflight/probe1_levered_core.py --out results/v7-step1-exploration/probe1.json
V7_RESEARCH_DIR=<path-to-pr406-research-data> python3 scripts/v7_preflight/probe2_nonlinear_factors.py --out results/v7-step1-exploration/probe2.json
V7_RESEARCH_DIR=<path-to-pr406-research-data> python3 scripts/v7_preflight/probe3_micro_and_panic.py --out results/v7-step1-exploration/probe3.json
```

关键核验锚点（均已与原始运行输出做 bit-for-bit 比对一致）：
- `probe1.json`：`ndx_reconstruct_max_abs_diff = 6.452425399539052e-13`；`RMB US50/50 (2006–2026)` `13.24% / Sh 0.59 / MDD -57.63%`；`70%K2A+30%A2` `12.13% / Sh 0.86 / EqV 19.67% / MDD -28.43%`。
- `probe2.json`：French 49 `1927–2015` `MOM 1m IC = 0.074 (t=8.67)`、`LOWVOL MI = 10.65 mbit`；申万数据清洗中正常跳过空行（CSI empty row skip）。
- `probe3.json`：D54 剥离 `501312` 后显著坍塌（`+2.64% → +0.84%`，纯 ETF `+0.15%`，2016 后去极端 `-0.28%`）。

### 4.2 第 2A 步精准杠杆与 7 世界压测（`probe4`）

```bash
V7_RESEARCH_DIR=<path-to-pr406-research-data> python3 scripts/v7_preflight/probe4_targeted_margin_and_mix.py --out results/v7-step1-exploration/probe4.json
```

运行事实与审计要点：
- 运行耗时：`2m11.078s`（已将滚动方差改写为 `O(1)` 滑动递推并展开内层循环），正常退出码 `0`。
- 关键逻辑修复记录：运行前排查并修复了 `VM_SYMMETRIC` 在降仓区间（`L < 1.0x`）缺少显式 `cash` 余额记账的问题，确保去杠杆时的闲置现金权重准确计入总净值。
- 数值健康检查：`results/v7-step1-exploration/probe4.json`（`134,825` 字节）通过 `NaN/Inf audit: PASS (0 non-finite values)`。
- 报告脚本语法检查：`results/v7-step1-exploration/report.html` 已注入独立 `:root` 与 `@media (prefers-color-scheme: dark)` CSS 变量回退，内嵌 JS 通过 `node --check`（`rc=0`）。

---

## 5. 交付文件 SHA256 清单

| 文件路径 | SHA256 |
| :--- | :--- |
| `scripts/v7_preflight/probe1_levered_core.py` | `003e2e15f6dc301dda12f5d5e09601acd99c70b82b4b53e826177fb39f2b704d` |
| `scripts/v7_preflight/probe2_nonlinear_factors.py` | `c96c87fd82d59c12ebe6eb5cbfc224dc9218ce239ee5deec9815cdd955d08617` |
| `scripts/v7_preflight/probe3_micro_and_panic.py` | `7b6f7ffdf9aeaa2d1923c684225b72a31c0302c177e49462676c6313eaafc9bc` |
| `scripts/v7_preflight/probe4_targeted_margin_and_mix.py` | `3aa301c5cd502a863c59e52c2d7fb87bacc3d24afc9b0be36db7c3ee77c81930` |
| `results/v7-step1-exploration/probe1.json` | `e5f59e9a768f2a382aa5b2682a20233a5fc4c2d398aa3d78bf4f2e63d04355c7` |
| `results/v7-step1-exploration/probe2.json` | `f6ffd744f4a0f733ec32e1cd7581e40be989649f3ec9795f5919cd16e6f112d9` |
| `results/v7-step1-exploration/probe3.json` | `27952712313256987184b349c6d7a47922c4c7ca4275d9f49c6ea8ba0468751e` |
| `results/v7-step1-exploration/probe4.json` | `982dd1996669be2bdaee37c25ee75d773cc08c459c6bbf1fdbf46eec841fe4b0` |
| `results/v7-step1-exploration/report.html` | `026d77d2166140885a41fb25d320f5b6bf5b0393d39ca8e8f401aebc8a6bca25` |
| `operations/planning/2026-12-15-grok-tasks-v7-step2-crossasset-data.md` | `81ffa252df86c34a5b77f264e98b196919dfae200cd3819f24c2eccf426b961c` |
| `operations/planning/2026-12-15-v7-step1-exploration-and-step2-plan.md` | `6a495d74b87d4d7c92d278967c1ae36d4d3092ae0ec7985292e2ff0ca98b012e` |

---

## 6. Decision / Next Steps

本阶段成果经分支 `cursor/v7-step1-exploration-and-plan` 以 Draft PR 形式推送至远端，转入跨 Agent `R1–R6` 红队初期评审，并同步等待 Grok `G1–G3` 数据补齐。
