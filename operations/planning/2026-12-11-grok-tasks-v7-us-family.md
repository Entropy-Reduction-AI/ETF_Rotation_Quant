# 给 Grok 群的任务：v7 第 6 次尝试要补的数据（美股族场内基金和它们的指数）（2026-12-11）

## Metadata

- Project: ETF_Rotation_Quant
- Document type: planning（任务派发）
- Status: draft（Owner 还没有看过；本地提交，未推送）
- Owner: L. Loric
- Maintainer: Orchestrator（Fable）
- Date: 2026-12-11（Asia/Taipei）
- 依据：Owner 2026-12-11 17:30（“如果需要补数据的，你给我命令，我让 grok group 先去把数据补完”）；D36-4（新上市 ETF 上市前接跟踪指数历史）；D36-5（流动性）；D54、D55 运行记录；`docs/manual/data-principles.md`
- 现状：库 `data/market.sqlite` 行情到 2026-09-30，净值到 2026-10-22。标普500、纳指100 的 18 只场内基金行情和净值是齐的。缺口在下面第 1 部分逐条列出

## 为什么只补这些

D55 量到：在美股内部按强弱挑行业是真的来源，候选分得越细越大（10 个行业每年多 2.9 点，49 个行业多 4.8 点）；每次换仓多付半个点，来源就没了。所以第 6 次尝试需要三样东西：**场内能买到的美股行业和聚焦基金一只不漏（含已经退市的）、每只的溢价算得出来、新基金上市前的指数历史接得上**。

两个外部项目的结论：

- `zzquant/zzshare`：个股接口（日线、分钟、涨停、龙虎榜、财务），没有基金净值、基金名单和指数历史。本项目只做场内基金，**用不上，不接入**。
- `simonlin1212/a-stock-data`：是一份接口说明，不是数据。能用的三处见 G2；它没有基金历史净值、申购状态、基金跟踪哪个指数、美股指数历史，这些仍按本项目已登记的来源取。

下面整段可以直接复制给 Grok 群（Manager / Dev / Reviewer）。

---

```text
【任务】v7 数据补齐：美股族场内基金名单、行情净值缺口、指数历史（Owner 2026-12-11 授权）

先读：
1. docs/manual/data-principles.md（后复权、来源优先级、接口拿不到就用浏览器）
2. operations/work_logs/2026-12-11-d55-industry-run.md（为什么要这些数据）
3. config/v3/universe.toml 里 asset_class 为“美股宽基”“美股和全球主题”的容器（现有名单）

========== 规则（不变） ==========
- 行情优先东方财富（后复权），净值用天天基金；腾讯、新浪只作核对。LOF 一律取场内交易数据。
- 指数只用指数公司公布的正式发布日（launch date）及之后的点位；发布日从页面上读到并截图，读不到写“未核对”，不能猜。
- 不用付费数据，不绕过登录。只追加，不改库里已有的行。每次入库记录库的 SHA256 前后值。
- 不取个股数据，不接入 zzshare。

========== 第 1 部分：取数（Grok，有电脑的同学） ==========

G1 名单核对（最重要，防止只留下活着的基金）
   范围：沪深交易所上市过的、投资美股或美股行业/主题指数的全部 ETF 和 LOF，含已经终止上市的。截止 2026-12-11。
   来源：
     上交所基金列表  https://www.sse.com.cn/assortment/fund/list/           （跨境 ETF、LOF 两类）
     深交所基金列表  https://www.szse.cn/api/report/ShowReport/data?SHOWTYPE=JSON&CATALOGID=1105&TABKEY=tab1
     终止上市：两所的“终止上市公告”检索 + 天天基金该基金的基本概况页 https://fundf10.eastmoney.com/jbgk_<代码>.html
   交付 funds.csv，一行一只：
     code, name, exchange, type(ETF/LOF), tracked_index_name, tracked_index_code, index_provider,
     inception_date, list_date, delist_date(没有留空), mgmt_fee, custody_fee, source_url, note
   同时交付 diff.md：和 config/v3/universe.toml 现有名单逐只比对，列出“名单里没有的”“名单里有但不跟踪指数的”
   （已知一只：501312 华宝海外科技是主动管理的基金，不跟踪纳指100）“上市日写着取不到的”（已知：160213、160141）。

G2 行情和净值缺口（已知的先补，G1 新发现的照同样方法补）
   a. 159501（嘉实纳指100）：库里只有不复权，没有后复权。
   b. 162415（华宝美国消费 LOF）：不复权从 2016-04-06 起，后复权只有 2023-01-03 起。
   c. 160213、160141：库里没有场内行情。先核实是不是在场内交易；是就补行情，不是就在 diff.md 里写明。
   d. 全部美股族基金 + 513500、513100 + 两只国债基金（511010、511260）：行情和净值延到最新交易日。
      这一段（2026-10-01 以后）是项目第一段没有被任何规则看过的数据，单独打包、单独记哈希，不要和旧数据混在一个文件里。
   取法（能跑代码的同学）：
     pip install akshare
     python - <<'PY'
     import akshare as ak
     for code, kind in [("159501", "etf"), ("162415", "lof")]:
         f = ak.fund_etf_hist_em if kind == "etf" else ak.fund_lof_hist_em
         for adj in ("", "hfq"):
             df = f(symbol=code, period="daily", start_date="20100101", end_date="20261211", adjust=adj)
             df.to_csv(f"{code}_{adj or 'raw'}.csv", index=False)
     PY
     净值和申购状态（天天基金，每页 20 行，翻页取完）：
     curl -s -H "Referer: https://fundf10.eastmoney.com/" \
       "https://api.fund.eastmoney.com/f10/lsjz?fundCode=159501&pageIndex=1&pageSize=20" -o 159501_nav_p1.json
     分红、拆分、折算：https://fundf10.eastmoney.com/fhsp_<代码>.html （保存页面）
   东财取不到后复权时按 data-principles 第 1 节 D21-1：用不复权收盘加分红拆分记录自己还原，来源记为“还原”。
   核对来源（三选一即可，写明用的哪一个）：
     腾讯日线   https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sz159501,day,2023-06-01,2026-12-11,900,hfq
     新浪复权因子（a-stock-data 的 §1.6；基金是“乘数 + 折算”口径）
     天天基金累计净值的增长
   注意：腾讯的前复权是减法口径，不能用来算收益；只用它的后复权或不复权。

G3 指数历史（接在基金上市之前，只用于打分）
   a. NDXTMC（纳斯达克科技市值加权，159509 跟踪）：库里从 2023-01-03 起，这已经是纳斯达克官网导出页的第一个点位
      （D37 第五轮核过，更早的年份导出是空的），159509 上市以来的行情和净值也是齐的。不用再取历史。
      只做一件事：https://indexes.nasdaqomx.com/Index/Overview/NDXTMC 读发布日并截图，补进登记。
   b. MSCI USA 50（513850、159577 跟踪）：库里没有。msci.com 的 End of day index data 页面免费注册后导出，读发布日并截图。
   c. G1 里新发现的基金所跟踪的指数：同样取“发布日 → 首只场内基金上市后 30 个交易日”。
   d. 还没有上市的：查证监会和两所的公示，列出已经申报或获批、跟踪美股行业或聚焦指数、还没有上市的 ETF 和 LOF
      （pending.csv：fund_name, manager, tracked_index_name, tracked_index_code, status, source_url），
      并把这些指数发布日以来的历史一并取回。Owner 的要求是：指数先跟踪着，基金一上市就能参选。
   每条指数两列 date, close（原币种、原始点位、不做任何换算），两条独立日线核对，收盘相对差中位数 ≤ 0.01% 才入库。

G4 French 行业月收益（D55 用的预演数据，转成正式登记）
     for f in 10_Industry_Portfolios_CSV.zip 49_Industry_Portfolios_CSV.zip F-F_Research_Data_Factors_CSV.zip; do
       curl -L -O "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/$f"; done
     sha256sum *.zip
   和 data/research/french-industry/README.md 里的哈希比对。网站每月更新，哈希不同是正常的：
   这时比对 1926-07 到 2026-09 的月收益是否逐格一致，把结果写进 MANIFEST。

交付（不改库、不建分支）：
   incoming/grok-v7-us-family-20261211/
     funds.csv  diff.md  pending.csv
     bars/<代码>_raw.csv  bars/<代码>_hfq.csv      列：date, open, high, low, close, volume, amount
     nav/<代码>.csv                               列：date, unit_nav, accum_nav, subscribe_status, redeem_status
     events/<代码>.html                           分红拆分页原件
     index/<指数代码>.csv                          列：date, close
     fresh-2026q4/                                2026-10-01 以后的行情和净值，目录结构同上
     sources.csv                                  每个文件一行：file, source_url, download_time(Asia/Taipei), note
     screenshots/                                 发布日页面、下载页面
     MANIFEST.md                                  文件清单 + SHA256；取不到的写明到了哪一步、卡在哪

优先级：G1 > G2a、G2b > G3a > G2d > G3b、G3c、G3d > G2c > G4。

完成判据：G1 的 funds.csv 和 diff.md 交齐；G2、G3 每一项要么有文件，要么写明取不到的原因；MANIFEST 哈希可复算。

========== 第 2 部分：入库（Dev） ==========

D1 只追加入库：行情进 bars（raw、hfq 各一条），净值进 fund_nav，指数进 bars(adj='raw')；记录库 SHA256 前后值。
D2 每只新增或补齐的基金抽查一次分红或拆分前后的收益是否连续；溢价序列（收盘 ÷ 单位净值 − 1）在拆分日前后不能出现假跳变。
   已知三处拆分：513100（2022-01-13/14，1 拆 5）、513500（2022-03-29/30，1 拆 2）、159941（2022-07-04/05，1 拆 4），
   净值比价格早一个交易日变。
D3 把 G1 的名单写成 config/v7/us-family.toml（新目录，不改 config/v3）：每只基金的跟踪指数、上市日、退市日。
D4 回归：scripts/preflight_v7/anchor_run.py 和 vehicle.py 在新库上重跑，2026-09-30 以前的结果必须和现在逐位一致。
   改动面：data/market.sqlite 新增行、config/v7/、incoming/；不改 src/ 下已签收的目录，不碰任何 LOCK。

========== 第 3 部分：签收（Reviewer） ==========

R1 名单：对照两所官网抽查至少 10 只（含全部已退市的）的上市日、退市日、跟踪指数。
R2 行情净值：每只补过的基金抽 3 个日期对照第二来源；G3 的每条指数复核发布日和 3 个点位。
R3 fresh-2026q4 的哈希单独登记，写明“2026-10-01 以后，签收前没有被任何规则读过”。
R4 结论：approve / approve_with_follow_up / return_to_planning。

纪律不变：不移动任何 tag；不强推、不改写 main；这一轮只取数和入库，不跑任何策略。
```

---

## 之后

签收后 Orchestrator 登记第 6 次尝试（轮廓见 `operations/work_logs/2026-12-11-d55-industry-run.md` “之后”一节），在可交易池上只跑一次。
