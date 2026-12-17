# V7 第 4 轮｜计算结果前更正科技行业列

2026-12-17 · Asia/Taipei · ETF_Rotation_Quant · v7-action-value-plan · 规划补记 · 研究负责人 · 待复核

[原约定](./2026-12-17-v7-round4-protocol.md)（[5eac4b6 时点](https://github.com/Entropy-Reduction-AI/ETF_Rotation_Quant/commit/5eac4b6f8efa7e2a01c3f5058e1819292999bcfe)）写了 12 行业表的 HiTec。检查本次下载的 202610 CRSP 版本表头发现该列不存在。只检查了文件、首行和行业定义，未计算事件、组合或差值。保留原文，另记此处的事前偏差。

- 固定原定的[12 行业表](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_12_ind_port.html)，A 的排除项和 B 的集中行业都用第 6 列行业 BusEq。它覆盖 SIC 3570–3579、3660–3692、3694–3699、3810–3829、7370–7379。
- [10 行业表](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/det_10_ind_port.html)第 5 列才叫 HiTec，还包括 3622、3830–3839、7391、8730–8734。两者成分范围有差异，不声称等价，不引入 10 行业收益。B 是更正后的行业集中度例子。外部样本、费用、区间及验收条件不变。
- 补足计算细节。两段只在统计时切开，排名历史不重置。分位线性插值。随机数为 NumPy default_rng(408)，连续三年非环形重叠块，起点 1928 到 2003，每次 26 块。原始事件及收益先按真实时序配好，再按整年抽样，不在抽样拼接处生成信号。
- 输入 SHA256。12 行业 ZIP 为 `3b8d703f4835e549c044dc94e404d1270fcfb712a6cbffef95bd5ae3ca2e2e7c`，因子 ZIP 为 `f1a8f8fbe751f733e5d4382744cbf0732160a288f10af8aba400867d8fa029ba`。[Siccodes12.zip](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp/Siccodes12.zip) 为 `d801141acf039f2e06e6d4d9ba2b3992e9747a1d82fabd53ef21da4a3af79fff`，[Siccodes10.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Siccodes10.zip) 为 `d7022df07d9e9d1f8ceddf5499cdd6aff9dff28e1b3dedf8b4b6d91ef8780429`。
