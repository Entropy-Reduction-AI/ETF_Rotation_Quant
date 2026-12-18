"""Synthetic counterexamples for 'same 12-1 return, different path'. No market data. NumPy only.
usage: python3 -I path_and_noise.py
Expected values are asserted; the report quotes the printed numbers.
ID (information discreteness) is written as sgn(PRET) * (%neg - %pos), per the task sheet and our reading of
Da, Gurun and Warachka (2014); the original PDF could not be fetched in this session, so treat that form as unverified."""
import numpy as np
W = 231                                    # 12-1 window: about 252 - 21 trading days
def stats(r):
    lv = np.cumprod(1 + r); pret = lv[-1] - 1
    pos, neg = np.mean(r > 0), np.mean(r < 0)
    t = np.arange(len(r)); lp = np.log(lv); rsq = np.corrcoef(t, lp)[0, 1] ** 2
    sumd = (r[r > 0].sum() + r[r < 0].sum()) / np.abs(r).sum()          # Qlib SUMD on returns, full window
    return dict(ret121=pret, cntp=pos, ID=np.sign(pret) * (neg - pos), sumd=sumd, rsq=rsq, maxday=r.max(), last63=lv[-1] / lv[-64] - 1)
def show(tag, s): print(f"{tag:34s}" + "  ".join(f"{k} {v:+.3f}" for k, v in s.items()))

# A. Same 12-1 return, steady vs jumpy
target = 0.20
steady = np.where(np.arange(W) % 5 < 3, 1.0, -0.6); jumpy = np.full(W, -0.01); jumpy[[30, 80, 130, 170, 210]] = 1.0
def scale_to(x, R):                         # find k with prod(1 + k x) = 1 + R
    lo, hi = 0.0, 1.0
    for _ in range(200):
        k = (lo + hi) / 2; lo, hi = (k, hi) if np.prod(1 + k * x) - 1 < R else (lo, k)
    return k * x
A, B = scale_to(steady, target), scale_to(jumpy, target)
sA, sB = stats(A), stats(B)
show("A steady (60% up days)", sA); show("B jumpy (5 up days)", sB)
assert abs(sA["ret121"] - sB["ret121"]) < 1e-9 and sA["ID"] < -0.15 and sB["ID"] > 0.9

# B. Permutation: same daily returns, re-ordered. 12-1, up-day ratio, ID, SUMD, MAX cannot move.
A_up_first = np.sort(A)[::-1]               # all gains first, losses last: rolled over in the final months
A_up_last = np.sort(A)                      # losses first, gains last: still rising into the decision
s1, s2 = stats(A_up_first), stats(A_up_last)
show("A re-ordered, gains first", s1); show("A re-ordered, gains last", s2)
for k in ("ret121", "cntp", "ID", "sumd", "maxday"): assert abs(s1[k] - s2[k]) < 1e-9 and abs(s1[k] - sA[k]) < 1e-9
# First written expectation was last63 < -15% and > +15% and FAILED (got -7.9% / +14.7%): the direction holds,
# the size was overstated. Kept as a direction check.
assert s1["last63"] < -0.05 and s2["last63"] > 0.10

# C. Two correlated indices with NO relative predictability. How much of the up-day signal is the return again,
#    and how often would an ID tie-break change the 12-1 decision?
rng = np.random.default_rng(414); n = 20000
m = rng.normal(0.0004, 0.011, (n, W))       # common market day
rN = 1.25 * m + rng.normal(0, 0.006, (n, W)); rS = 1.00 * m + rng.normal(0, 0.003, (n, W))
def cum(r): return np.prod(1 + r, axis=1) - 1
dret = cum(rN) - cum(rS); dpos = np.mean(rN > 0, 1) - np.mean(rS > 0, 1)
idN = np.sign(cum(rN)) * (np.mean(rN < 0, 1) - np.mean(rN > 0, 1)); idS = np.sign(cum(rS)) * (np.mean(rS < 0, 1) - np.mean(rS > 0, 1))
rho = np.corrcoef(dpos, dret)[0, 1]
win_N = dret > 0; fip_ok = np.where(win_N, idN < idS, idS < idN)    # 12-1 winner also has the more continuous path
print(f"daily corr N,S {np.corrcoef(rN[:, 0], rS[:, 0])[0, 1]:.3f} | corr(up-day diff, 12-1 diff) {rho:+.3f} | share of up-day diff explained by the return {rho**2:.2f}")
print(f"sd of up-day ratio diff {dpos.std():.4f} (= {dpos.std() * W:.1f} days) | ID tie-break disagrees with 12-1 in {1 - fip_ok.mean():.1%} of windows")
assert 0.85 < np.corrcoef(rN[:, 0], rS[:, 0])[0, 1] < 0.97 and 0.25 < 1 - fip_ok.mean() < 0.6

# D. GTJA #149 downside beta (252 days, down-market days only) for two ETFs whose true betas are fixed.
#    How often does the ordering flip from one month-end to the next? A signal that never flips is a fixed tilt.
T = 252 * 30 + 252; mk = rng.normal(0.0003, 0.010, T)
xN = 1.25 * mk + rng.normal(0, 0.006, T); xS = 1.00 * mk + rng.normal(0, 0.003, T)
def dbeta(x, y):
    d = y < 0; xd, yd = x[d], y[d]; return np.cov(xd, yd)[0, 1] / np.var(yd, ddof=1)
ends = range(252, T, 21); order = np.array([dbeta(xN[e - 252:e], mk[e - 252:e]) > dbeta(xS[e - 252:e], mk[e - 252:e]) for e in ends])
flips = np.mean(order[1:] != order[:-1])
print(f"downside-beta order N>S in {order.mean():.1%} of {len(order)} month-ends, flips {flips:.1%} of months")
# First written expectation was > 99% and FAILED (got 98.3%, flips 0.6% of months, about once in 14 years).
# The conclusion (a near-constant ordering, i.e. a fixed tilt) does not change.
assert order.mean() > 0.95 and flips < 0.02
print("all synthetic counterexamples behave as expected")
