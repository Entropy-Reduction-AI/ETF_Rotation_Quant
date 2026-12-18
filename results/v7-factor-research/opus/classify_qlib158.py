"""Map Qlib Alpha158 by static reading of loader.py @ 8a165037 (no code from it is executed).
usage: python3 -I classify_qlib158.py <loader.py>  ->  CSV on stdout (one row per operator), totals on stderr."""
import re, sys, csv
src = open(sys.argv[1], encoding="utf-8").read()
a158 = src[src.index("class Alpha158DL"):]
kbar_names = re.findall(r'"(K[A-Z]+2?)"', a158[:a158.index('if "price" in config')])
kbar_exprs = re.findall(r'^\s+"(\([^"]+)",$', a158[a158.index('if "kbar" in config'):a158.index("names += [")], re.M)
price_feats = re.search(r'"price": \{\s*"windows": \[0\],\s*"feature": \[([^\]]+)\]', a158).group(1)
price_feats = re.findall(r'"(\w+)"', price_feats)
windows = [int(x) for x in re.search(r'windows", \[([\d, ]+)\]\)', a158).group(1).split(",")]
ops = re.findall(r'if use\("(\w+)"\):(.*?)(?=if use\(|return fields, names)', a158, re.S)
assert len(kbar_names) == len(kbar_exprs) == 9 and len(price_feats) == 4 and len(ops) == 29 and windows == [5, 10, 20, 30, 60]
assert len(kbar_names) + len(price_feats) + len(ops) * len(windows) == 158
fam = {"CNTP": "up-day count", "CNTN": "up-day count", "CNTD": "up-day count", "SUMP": "gain/total move", "SUMN": "gain/total move",
       "SUMD": "gain/total move", "RSQR": "trend fit", "BETA": "trend fit", "RESI": "trend fit", "ROC": "return", "MA": "level vs mean",
       "STD": "volatility", "MAX": "range position", "LOW": "range position", "QTLU": "range position", "QTLD": "range position",
       "RANK": "range position", "RSV": "range position", "IMAX": "timing of extreme", "IMIN": "timing of extreme", "IMXD": "timing of extreme"}
w = csv.writer(sys.stdout); w.writerow(["item", "count", "windows_days", "volume", "vwap", "open_high_low", "family", "expression"])
tot = {"volume": 0, "vwap": 0, "ohl": 0}
def row(item, n, win, e, family):
    flags = ["$volume" in e, "$vwap" in e, bool(re.search(r"\$open|\$high|\$low", e))]
    for k, f in zip(tot, flags): tot[k] += n * f
    w.writerow([item, n, win] + [int(x) for x in flags] + [family, e])
for n, e in zip(kbar_names, kbar_exprs): row(n, 1, "1", e, "candle (one day)")
for f in price_feats: row(f + "0", 1, "1", f"${f.lower()}/$close", "price ratio (one day)")
for op, body in ops:
    e = re.findall(r'"([^"]*\$[^"]*)"', body)
    row(op, len(windows), "5/10/20/30/60", " ".join(e), fam.get(op, "volume"))
print("items 158:", len(kbar_names), "candle +", len(price_feats), "price +", len(ops), "rolling ops x", len(windows), "| uses", tot, file=sys.stderr)
