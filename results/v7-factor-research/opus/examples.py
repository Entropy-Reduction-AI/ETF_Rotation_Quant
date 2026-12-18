"""Hand examples from the Opus task sheet. Expected values are written before running; any mismatch raises.
No market data. Pure Python 3.10+.

Formulas (as published):
  GTJA #58   COUNT(CLOSE>DELAY(CLOSE,1),20)/20*100
  Qlib CNTP  Mean($close>Ref($close, 1), d)            loader.py@8a16503 L229-232
  Qlib CNTD  Mean(up, d) - Mean(down, d)                L237-240
  WQ #101    ((close - open) / ((high - low) + .001))   arXiv:1601.00991
  Qlib KMID2 ($close-$open)/($high-$low+1e-12)          L108, L119
"""

def ups(c):    return [b > a for a, b in zip(c, c[1:])]
def downs(c):  return [b < a for a, b in zip(c, c[1:])]
def gtja58(c): u = ups(c)[-20:]; return sum(u) / 20 * 100
def cntp(c, d=20): u = ups(c)[-d:]; return sum(u) / d
def cntd(c, d=20): return cntp(c, d) - sum(downs(c)[-d:]) / d
def wq101(o, h, l, c): return (c - o) / ((h - l) + .001)
def kmid2(o, h, l, c): return (c - o) / (h - l + 1e-12)

def check(name, got, want, tol=5e-4):
    ok = abs(got - want) <= tol
    print(f"{'OK ' if ok else 'BAD'} {name:44s} got {got:+.4f} want {want:+.4f}")
    if not ok: raise SystemExit(1)

# ---- Example 1: 21 closes, 20 changes = 12 up, 6 down, 2 flat
moves = [+1]*12 + [-1]*6 + [0]*2
seq = [moves[i] for i in (0,12,1,2,18,3,13,4,5,14,6,19,7,15,8,9,16,10,17,11)]   # fixed interleave
closes = [100.0]
for m in seq: closes.append(round(closes[-1] * (1 + .01*m), 6))
assert len(closes) == 21 and sum(ups(closes)) == 12 and sum(downs(closes)) == 6
check("GTJA #58", gtja58(closes), 60.0)
check("Qlib CNTP20", cntp(closes), 0.60)
check("Qlib CNTD20 (up minus down)", cntd(closes), 0.30)
check("#58 / 100 - CNTP20 (same signal, x100)", gtja58(closes)/100 - cntp(closes), 0.0)

# 1a. Drop one row (a missing quote). A row-based window now reaches one change further back.
#     Prepend an older close so the longer reach is visible; the older change is a down day.
older = [closes[0] / 0.99] + closes                       # older -> closes[0] is -1%
drop = older[:6] + older[7:]                              # drop row 6: two changes merge into one
check("CNTP20 with full history", cntp(older), 0.60)      # last 20 changes unchanged
# First written expectation was 0.55 and FAILED (see report): row 6 sits between a flat and an up move,
# the merged move is still up, so CNTP stays 0.60. What changes silently is the down count and the span.
check("CNTP20 after dropping row 6 (flat+up merge)", cntp(drop), 0.60)
check("CNTD20 after dropping row 6 (older down enters)", cntd(drop), 0.25)
drop2 = older[:3] + older[4:]                             # row 3 sits between +1% and -1%: merged -0.01% = down
check("CNTP20 after dropping row 3 (up+down merge)", cntp(drop2), 0.55)
check("CNTD20 after dropping row 3", cntd(drop2), 0.20)
# 1b. A 2-for-1 split on raw prices turns an up day (+1%) into -49.5%.
# First written expectation put the split at row 10 and FAILED: that move was already down, so the count
# could not see the split. A split is only visible to an up-day count when it lands on an up day.
split_dn = closes[:10] + [x / 2 for x in closes[10:]]     # move 9 is -1%: stays down
check("GTJA #58, split on a down day (raw prices)", gtja58(split_dn), 60.0)
split = closes[:3] + [x / 2 for x in closes[3:]]          # move 2 is +1%: becomes -49.5%
check("GTJA #58, split on an up day (raw prices)", gtja58(split), 55.0)
check("GTJA #58 on adjusted prices", gtja58(closes), 60.0)

# ---- Example 2: candle body over range
A = (1, 1.001, 1, 1.001); B = (1, 1.010, 1, 1.007)
check("WQ #101  A", wq101(*A), 0.500); check("WQ #101  B", wq101(*B), 0.636)
check("KMID2    A", kmid2(*A), 1.000); check("KMID2    B", kmid2(*B), 0.700)
A10 = tuple(10*x for x in A); B10 = tuple(10*x for x in B)
check("WQ #101  A x10", wq101(*A10), 0.909); check("WQ #101  B x10", wq101(*B10), 0.693)
check("KMID2    A x10", kmid2(*A10), 1.000); check("KMID2    B x10", kmid2(*B10), 0.700)
print("WQ #101 order A<B at price 1:", wq101(*A) < wq101(*B), "| at price 10:", wq101(*A10) < wq101(*B10))
# Same day, two price bases: 513100 hfq = 5 x raw in the pinned DB (see path_and_noise.py header)
raw = (1.500, 1.512, 1.497, 1.509); hfq = tuple(5*x for x in raw)
check("WQ #101 raw-price quote (tick 0.001)", wq101(*raw), 0.5625)
# First written expectation 0.6716 was a mental-arithmetic error: 0.045 / (0.075 + 0.001) = 0.5921.
check("WQ #101 same day on hfq (x5)", wq101(*hfq), 0.5921)
check("KMID2 raw = hfq", kmid2(*raw) - kmid2(*hfq), 0.0)
# zero range: open=high=low=close
check("WQ #101 zero range", wq101(1, 1, 1, 1), 0.0); check("KMID2 zero range", kmid2(1, 1, 1, 1), 0.0)
print("all hand examples match")
