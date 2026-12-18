"""Classify the 101 formulas in arXiv:1601.00991 (Appendix A) by what they need.
usage: python3 -I classify_wq101.py <pdftotext -layout output of the arXiv PDF>  ->  CSV on stdout, totals on stderr.
Flags are judged from formula text only. 'rank(' and 'scale(' are cross-sectional per Appendix A; 'Ts_Rank' is time-series."""
import re, sys, csv
text = open(sys.argv[1], encoding="utf-8").read()
pages = text.split("\f")
body = []
for p, pg in enumerate(pages, 1):
    for line in pg.splitlines(): body.append((p, line))
alphas, cur = {}, None
for p, line in body:
    m = re.match(r"\s*Alpha#(\d+):\s*(.*)", line)
    if m:
        cur = int(m.group(1)); alphas[cur] = [p, m.group(2).strip()]
    elif cur is not None and cur <= 101 and line.strip() and not re.match(r"\s*(\d+\s*$|[A-Z][a-z]+ [A-Z]|Appendix|References|\[)", line):
        if cur == 101 and alphas[cur][1].endswith(".001))"): cur = None; continue
        alphas[cur][1] += " " + line.strip()
assert sorted(alphas) == list(range(1, 102)), sorted(set(range(1, 102)) - set(alphas))
def num_max(f):
    nums = [float(x) for x in re.findall(r"(?<![\w.])(\d+\.?\d*)(?![\w.])", f)]
    adv = [float(x) for x in re.findall(r"adv(\d+)", f)]
    wins = [x for x in nums if x >= 2] + adv
    return max(wins) if wins else 0
w = csv.writer(sys.stdout)
w.writerow(["alpha", "page", "cross_sectional_rank_or_scale", "industry_neutralize", "vwap", "volume_or_adv", "open_high_low", "cap", "max_window_days", "formula"])
tot = [0] * 6; tsonly = 0; ok_monthly = []
for k in range(1, 102):
    p, f = alphas[k]; g = f.replace("Ts_Rank", "TSRANK").replace("ts_rank", "TSRANK")
    flags = [bool(re.search(r"(?<![A-Za-z_])(rank|scale)\(", g)), bool(re.search(r"(?i)indneutralize", f)),
             "vwap" in f, bool(re.search(r"volume|adv\d", f)), bool(re.search(r"\b(open|high|low)\b", f)), bool(re.search(r"\bcap\b", f))]
    mw = num_max(f)
    for i, x in enumerate(flags): tot[i] += x
    if not flags[0] and not flags[1]: tsonly += 1
    if not any(flags[:4]) and mw >= 60: ok_monthly.append(k)
    w.writerow([k, p] + [int(x) for x in flags] + [round(mw, 2), f])
names = ["cross-sectional rank/scale", "IndNeutralize", "vwap", "volume/adv", "open/high/low", "cap"]
print("totals of 101:", dict(zip(names, tot)), file=sys.stderr)
print("no cross-sectional op and no IndNeutralize:", tsonly, file=sys.stderr)
print("no rank/scale/indneutralize/vwap/volume AND window >= 60 days:", ok_monthly, file=sys.stderr)
