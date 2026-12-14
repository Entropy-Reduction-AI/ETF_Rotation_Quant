# French 数据库的美国行业月收益（v7 预演用）

## Metadata

- Project: ETF_Rotation_Quant
- Document type: reference（数据来源说明）
- Status: 预演用，没有进 `data/market.sqlite`，没有经过 Reviewer 签收
- Date: 2026-12-11（Asia/Taipei）
- 用在哪：`operations/planning/2026-12-11-d55-us-industry-selection-long-history.md`、`2026-12-14-d60-v7-factor-cards-registration.md`

## 来源

Kenneth R. French Data Library，`https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/<文件名>`，2026-12-11 17:42（Asia/Taipei）由云端 agent 用 `curl` 下载。文件头注明“created using the 202610 CRSP database”。收益单位是百分比，缺失值是 −99.99 或 −999。

| 文件 | SHA256 |
| --- | --- |
| `10_Industry_Portfolios_CSV.zip` | `33f09b685ca024356d8240c4e9c7be3d4c445687a275714b9b94d64aefbb1ad1` |
| `49_Industry_Portfolios_CSV.zip` | `13935b0f6e099f8c37561e111a9c4c4e8658b9be53e52db540f96ff3c8c1522e` |
| `F-F_Research_Data_Factors_CSV.zip` | `f1a8f8fbe751f733e5d4382744cbf0732160a288f10af8aba400867d8fa029ba` |
| `49_Industry_Portfolios_daily_CSV.zip`（2026-12-14 16:34 下载，D60 用） | `40f34cf571d1f6ae4aed9474ef4445adfdd06a34f6bd826b5830853d50d68353` |
| `Siccodes49.zip`（2026-12-14 18:40 下载，D62 用：49 个行业各自包含哪些 SIC 代码） | `36761b4009107e11cd15cff0eb75f8837ef49f024524b7378634629bf90905d5` |

## 限制

- 美元、含分红的总收益，不是可以直接买到的基金。只用来量“在美股内部按强弱挑行业”这个来源的大小。
- 正式使用前由 Grok 按 `docs/manual/data-principles.md` 重新下载、核对哈希、登记来源。
