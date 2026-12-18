"""Classify the 191 formulas in the Guotai Junan 2017 report (table 6, pp. 11-17).
usage: python3 -I classify_gtja191.py <pdftotext -raw -f 11 -l 17 output>  ->  CSV on stdout, totals on stderr.
RANK( is cross-sectional (report appendix 2); TSRANK( is time-series. Window = largest integer argument (approximate)."""
import re, sys, csv
lines = open(sys.argv[1], encoding="utf-8").read().replace("\f", "\n").splitlines()
noise = re.compile(r"请务必阅读|数量化专题报告|of 32|^表 ?6|^因子顺序|因子构建方式|^\s*$")
alphas, cur = {}, None
for line in lines:
    if noise.search(line): continue
    m = re.match(r"^Alpha(\d+)\s*(.*)$", line.strip())
    if m and 1 <= int(m.group(1)) <= 191 and int(m.group(1)) not in alphas:
        cur = int(m.group(1)); alphas[cur] = m.group(2).strip(); continue
    if cur is not None: alphas[cur] += line.strip()
assert sorted(alphas) == list(range(1, 192)), set(range(1, 192)) - set(alphas)
alphas = {k: re.split(r"数据来源", v)[0] for k, v in alphas.items()}     # the table ends at the source note after #191
assert not any(re.search(r"[\u4e00-\u9fff]", v.replace("？", "?").replace("：", ":")) for v in alphas.values())
w = csv.writer(sys.stdout)
w.writerow(["alpha", "cross_sectional_RANK", "VWAP", "VOLUME_or_AMOUNT", "OPEN_HIGH_LOW", "benchmark_index", "factor_regression", "up_day_count", "max_window_days", "formula"])
tot = [0] * 7; family = []; long_close = []
for k in range(1, 192):
    f = alphas[k].replace("，", ","); g = f.replace("TSRANK", "TSR")
    flags = [bool(re.search(r"(?<![A-Z])RANK\(", g)), "VWAP" in f, bool(re.search(r"VOLUME|AMOUNT", f)),
             bool(re.search(r"OPEN|HIGH|LOW", f)), "BANCHMARK" in f or "BENCHMARK" in f,
             bool(re.search(r"REGBETA|REGRESI|SMB|HML|MKT", f)),
             bool(re.search(r"COUNT\(CLOSE>DELAY\(CLOSE,1\)", f.replace(" ", "")))]
    nums = [int(x) for x in re.findall(r",\s*(\d+)(?=\s*[,)])", f.replace(" ", ""))]
    mw = max(nums or [1])
    for i, x in enumerate(flags): tot[i] += x
    if flags[6]: family.append(k)
    if not any(flags[:6]) and mw >= 60: long_close.append(k)
    w.writerow([k] + [int(x) for x in flags] + [mw, f])
# Cross-check against the field list in DolphinDB's gtja191Alpha appendix 1 (oss.dolphindb.cn, read 2026-12-18).
DOLPHIN = {"open,close": [15,37,54,184,185], "open,vol,vwap": [119], "high,low,vol": [9,68,123], "open,close,high,low": [55,107,137,171],
 "close": [10,14,18,19,20,21,22,23,24,27,31,34,46,53,58,63,65,66,67,71,79,86,88,89,98,106,112,116,122,127,129,135,143,146,147,151,152,153,157,160,162,165,166,167,169,173,174,183,189,190],
 "high,low,vol,vwap": [77,130], "open,close,high,low,vol": [140], "close,high,low": [2,3,28,47,57,59,72,78,82,96,110,126,158,159,161,164,172,175,186],
 "high,low,vwap": [8,13], "open,close,vol": [1,136], "close,high,low,vol": [11,52,60,111,115,117,128,150,176,191], "high,vol": [5,32,42,62,83,141],
 "open,close,vol,vwap": [39,45], "close,high,low,vol,vwap": [114], "high,vol,vwap": [108], "open,close,vwap": [12], "close,high,vol": [104], "low": [103],
 "open,high": [6,187], "close,high,vol,vwap": [101,163,170], "low,vol,vwap": [44,61,74,138,179], "open,high,low": [118], "close,low,vol": [33,91],
 "vol": [80,81,97,100,102,145,155,168], "open,high,low,vol": [56,69], "close,vol": [4,25,29,40,43,48,76,84,85,94,99,113,134,142,178,180],
 "vol,vwap": [16,36,70,90,95,121,132,154], "open,high,low,vwap": [87], "close,vol,vwap": [7,64,73,92,125,131,144], "vwap": [41], "open,low": [93],
 "close,vwap": [17,26,120,124], "close,index_close": [30,149,181], "open,low,vwap": [156], "high": [38,177], "close,open,index_close,index_open": [75,182],
 "open,vol": [35,105,139,148], "high,low": [49,50,51,109,133,188]}
dol = {k: set(f.split(",")) for f, ks in DOLPHIN.items() for k in ks}
assert sorted(dol) == list(range(1, 192))
mism = []
for k in range(1, 192):
    f = alphas[k].replace("BANCHMARKINDEXCLOSE", "IDXC").replace("BANCHMARKINDEXOPEN", "IDXO")
    # derived variables defined in the report appendix (p. 30-31) and DolphinDB conventions
    f = re.sub(r"\bDTM\b|\bDBM\b", "(OPEN HIGH LOW)", f); f = re.sub(r"\bTR\b|\bHD\b|\bLD\b", "(HIGH LOW CLOSE)", f)
    f = f.replace("AMOUNT", "VOLUME VWAP").replace("MKT", "IDXC")       # DolphinDB: amount = vol*vwap, MKT = index close
    typo = []
    if re.search(r"\bVOL\b", f): f = re.sub(r"\bVOL\b", "VOLUME", f); typo.append("VOL")
    if "HGIH" in f: f = f.replace("HGIH", "HIGH"); typo.append("HGIH")
    if re.search(r"-L\)", f): f = re.sub(r"-L\)", "-LOW)", f); typo.append("L")
    mine = {n for n, pat in (("open", r"OPEN"), ("close", r"CLOSE|RET"), ("high", r"HIGH"), ("low", r"LOW"),
            ("vol", r"VOLUME|AMOUNT"), ("vwap", r"VWAP"), ("index_close", r"IDXC"), ("index_open", r"IDXO")) if re.search(pat, f)}
    if typo: print(f"report typo in #{k}: {typo}", file=sys.stderr)
    if mine != dol[k]: mism.append((k, sorted(mine - dol[k]), sorted(dol[k] - mine)))
print("field mismatches vs DolphinDB (alpha, only-in-report, only-in-DolphinDB):", mism, file=sys.stderr)
names = ["RANK", "VWAP", "VOLUME/AMOUNT", "OPEN/HIGH/LOW", "benchmark", "MKT/SMB/HML regression", "up-day count"]
print("totals of 191:", dict(zip(names, tot)), file=sys.stderr)
print("up-day count family:", family, file=sys.stderr)
print("close-only (no RANK/VWAP/VOLUME/OHL/benchmark/regression) and window >= 60:", long_close, file=sys.stderr)
