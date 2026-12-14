# 在美国上市的 iShares 单一国家或地区股票 ETF 日线（v7 预演用）

## Metadata

- Project: ETF_Rotation_Quant
- Document type: reference（数据来源说明）
- Status: 预演用，没有进 `data/market.sqlite`，没有经过 Reviewer 签收
- Date: 2026-12-14（Asia/Taipei）
- 用在哪：`operations/planning/2026-12-14-d64-three-tranches-registration.md` 第 5 节

## 来源

Yahoo Finance 的 chart 接口（`https://query1.finance.yahoo.com/v8/finance/chart/<代码>`，日线，带分红和拆分事件），2026-12-14 22:44（Asia/Taipei）由云端 agent 用 `scripts/preflight_v7/fetch_country.py` 下载。

- 每只一个 `<代码>.csv`：`date, open, high, low, close, adjclose, volume`。开高低收是原始报价；`adjclose` 是 Yahoo 按分红和拆分调整过的收盘价；日期是纽约当地的交易日。
- `manifest.csv`：每只的市场、第一根 K 线、最后一根 K 线、行数、是否入选和原因、文件的 SHA256。

## 名单怎么定的

规则在取数之前写在登记文件里：iShares 单一国家或地区的股票 ETF，第一根 K 线在 2011-12-31 以前，Yahoo 上现在还查得到；同一个市场有几只的，留最早上市的一只。底座用的 SPY、QQQ 一并取。

- 入选 33 个市场，加 SPY、QQQ。
- 没入选的 16 只和原因都在 `manifest.csv` 里：9 只上市晚于 2011 年，4 只是同一个市场的第二只，3 只 Yahoo 上查不到（ICOL、EWGS、ERUS，都已经退市）。

## 限制

- **只有活下来的**：已经退市的（俄罗斯、哥伦比亚等）不在里面，偏向活下来的市场。
- 美元计价、含分红再投的复权价。和人民币账户能买到的东西不是一回事，只用来数“比美股强一大截的行情多久来一次”。
- 候选名单（脚本里的 `KNOWN`）是凭已知的产品线写的，可能漏掉个别产品。
- Yahoo 的历史数据会被回溯修订，同一只再取一次，哈希可能不同。
- 正式使用前由 Grok 按 `docs/manual/data-principles.md` 重新下载、核对哈希、登记来源。
