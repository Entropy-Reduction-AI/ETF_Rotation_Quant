# 美国上市公司季报、年报里的净利润和净资产（v7 因子卡用）

## Metadata

- Project: ETF_Rotation_Quant
- Document type: reference（数据来源说明）
- Status: 预演用，没有进 `data/market.sqlite`，没有经过 Reviewer 签收
- Date: 2026-12-14（Asia/Taipei）
- 用在哪：`operations/planning/2026-12-14-d62-v7-factor-card-us-earnings-registration.md`

## 来源

美国证监会（SEC）的 Financial Statement Data Sets，`https://www.sec.gov/files/dera/data/financial-statement-data-sets/<年>q<季>.zip`，2009q1 → 2026q3 共 71 个压缩包（约 5.4 GB，没有进仓库），2026-12-14 18:20 前后（Asia/Taipei）下载。公开数据，按原样申报。

`filings.csv.gz`（SHA256 `70910ae22e6ecd15d45b7851f1cdf9f0fdb9d8c719fb61c9db69ed78180ef73a`）由 `scripts/preflight_v7/fetch_sec.py` 抽出，一行一份 10-K 或 10-Q，389,020 行，其中三个数都齐的 347,301 份、13,696 家公司：

| 列 | 含义 |
| --- | --- |
| `adsh`、`cik`、`sic`、`form`、`fp` | 报告编号、公司编号、SEC 登记的行业代码、报告类型、财期（Q1、Q2、Q3、FY） |
| `period`、`filed` | 报告期末日、申报日 |
| `quarters` | 年初至今是几个季度（1 到 4） |
| `income`、`income_last_year` | 年初至今的净利润，和同一份报告里列出的去年同期数（美元） |
| `equity` | 期末净资产（美元） |

行业划分用 French 的 `Siccodes49.zip`（存在 `data/research/french-industry/`），和行业收益是同一套。

## 要知道的

- **只有 2009 年以后**：大公司 2009 年起、全部公司 2011 年起用结构化格式申报。有读数的行业 2010 年至少 29 个，2011 年至少 40 个，2012 年起 48 到 49 个。
- **公司范围比 French 的行业组合宽**：包括不在三大交易所上市的小公司。行业读数按金额加总，小公司影响很小。
- **SEC 登记的 SIC 代码是现在的**，不是当时的。公司换过主业的会被归到现在的行业。
- **去年同期的数是报告里的对比数**，可能是重述过的。它在这份报告申报时已经公开，没有未来信息。
- 净利润优先取归属母公司的（`NetIncomeLoss`），没有再取含少数股东的（`ProfitLoss`）。
