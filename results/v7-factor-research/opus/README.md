# Opus 因子原件与复算：文件与运行说明

起点 `a9702a80e90fecc258f51021d86de95fd98c41f3`。只用手算和合成数据，不读行情库。

| 文件 | 内容 | 运行 |
| --- | --- | --- |
| `00-prejudgment.md` | 查原件前写下的初判（提交 `78b2edb4`） | — |
| `examples.py` | 任务单两个手算例，外加缺行、拆分、复权、零振幅 | `python3 -I examples.py` |
| `path_and_noise.py` | 同起点同终点的合成路径、重排反例、两只相关指数的噪声、下行 β 的翻转率 | `python3 -I path_and_noise.py`，输出见 `path_and_noise.out.txt` |
| `classify_wq101.py` → `wq101-map.csv` | 101 个公式逐条归类 | `python3 -I classify_wq101.py <wq101.txt>` |
| `classify_gtja191.py` → `gtja191-map.csv` | 191 个公式逐条归类，并与 DolphinDB 入参表交叉核对 | `python3 -I classify_gtja191.py <g191raw.txt>` |
| `classify_qlib158.py` → `qlib158-map.csv` | 静态读 Qlib 源码，158 项按算子归类（不执行其代码） | `python3 -I classify_qlib158.py <loader.py>` |
| `family-map.csv` | 三个库按机制合并成 10 族，逐族给结论 | — |
| `recheck_gemini_ledger.py` → `gemini_ledger_recheck.csv`、`gemini_ledger_summary.csv` | 追加：独立复算 Gemini（#415）换仓账 144 行，按 12 条策略路径 × 3 档费率汇总腿数、换手、费用、相对 50/50 和相对立即全换的差 | 见报告第七节；输出见 `recheck_gemini_ledger.out.txt` |

原件不随仓库提交，按下表自行下载，再用 `pdftotext` 转成文本：

| 原件 | 地址 | SHA-256 | 转文本 |
| --- | --- | --- | --- |
| 101 Formulaic Alphas | `https://arxiv.org/pdf/1601.00991` | `1f9c21afe32dcb3ee77b31548acdaea00451fbfa1c0ee10c907867bcc736fce9` | `pdftotext -layout wq101.pdf wq101.txt` |
| 国泰君安 2017 报告公开镜像 | `https://guorn.com/static/upload/file/3/134065454575605.pdf` | `863f62c2e23bd87ddb42b8338c8fe2b0276d94260ac985e1a0edfff318693c6c` | `pdftotext -raw -f 11 -l 17 gtja191.pdf g191raw.txt` |
| DolphinDB 191 说明 | `https://oss.dolphindb.cn/zh/modules/gtja191Alpha/191alpha.html` | `ab55495e9596ba14d6fa20edcdfb011eee1deb06f400225655f5164aff256ea4` | 入参表已抄进 `classify_gtja191.py` |
| Qlib `loader.py` | `https://raw.githubusercontent.com/microsoft/qlib/8a165037314818e6d6b93dc165841e5582063a74/qlib/contrib/data/loader.py` | `814b7f7ab3d418ae3c87ce352220080b239eba2670eac9e38376b794be4075cb` | 直接读 |

预期结果：`examples.py` 末行 `all hand examples match`；`path_and_noise.py` 末行 `all synthetic counterexamples behave as expected`；三个分类脚本的合计见报告第二节。脚本里以 `First written expectation` 开头的注释，是第一次写下的预期没有命中、改正后保留的记录。

**追加复核（独立稿之后）。** Gemini 换仓账逐行复算 144 / 144 一致（单边 5、20 基点，自融资 S(1−c) = B(1+c)）。与其说明不一致的四处：账本是 144 行不是 72 行；P1 迟滞胜出里费用占约 29% 而非 27%；反复概率临界线按整段账为 58.48% / 52.43%（首月公式 57.69% / 51.72%）；相对 50/50 对照时费用的分量应另报。详见[报告第七节](../../../operations/reviews/2026-12-18-v7-factor-opus.md)。
