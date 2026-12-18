"""Synthetic stress test of the PR #412 step 4-5 scorer. No market data.
Scorer A = PR: p0 from cell S, p1 from cell (S,G), Laplace (w+1)/(n+2), empty (S,G) -> p1=p0,
          labels usable only if settled (lag 2 months), score log2(q1/q0),
          pass = 2.5% quantile of 12-month block bootstrap mean > 0 (PR's verify.py scheme).
Scorer B = one shared parameter: p1 = logistic(logit p0 + b*g), b = prequential ridge MLE (fewer cells to learn).
Scorer C = money timing term vs 50/50: (w-0.5)Y = (E w-0.5)E Y + Cov(w,Y); score the Cov part, mean((w-wbar)(Y-ybar))*N/(N-1),
          bootstrap the same way; this is Cov(w,d) of the French decomposition."""
import numpy as np, sys
LOG2 = np.log(2)
def boot_idx(n, rng, draws=2000, width=12):
    k = -(-n // width)
    st = rng.integers(0, n - width + 1, size=(draws, k))
    return (st[:, :, None] + np.arange(width)).reshape(draws, -1)[:, :n]
def scoreA(S, G, D, lag=2):
    n = len(D); out = np.zeros(n)
    w0 = np.zeros(4); c0 = np.zeros(4); w1 = np.zeros((4, 2)); c1 = np.zeros((4, 2))
    for t in range(n):
        j = t - lag
        if j >= 0:
            w0[S[j]] += D[j]; c0[S[j]] += 1; w1[S[j], G[j]] += D[j]; c1[S[j], G[j]] += 1
        s, g = S[t], G[t]
        p0 = (w0[s] + 1) / (c0[s] + 2) if c0[s] else .5
        p1 = (w1[s, g] + 1) / (c1[s, g] + 2) if c1[s, g] else p0
        q0 = p0 if D[t] else 1 - p0; q1 = p1 if D[t] else 1 - p1
        out[t] = np.log(q1 / q0) / LOG2
    return out
def scoreB(S, G, D, lag=2, ridge=2.0):
    n = len(D); out = np.zeros(n); w0 = np.zeros(4); c0 = np.zeros(4); b = 0.0
    sg = 2 * G - 1
    for t in range(n):
        j = t - lag
        if j >= 0:
            w0[S[j]] += D[j]; c0[S[j]] += 1
            # refit b on settled history by a few Newton steps (offset = logit of cell rate at that time ~ use current cell rates)
            idx = np.arange(j + 1)
            p_base = (w0[S[idx]] + 1) / (c0[S[idx]] + 2)
            off = np.log(p_base / (1 - p_base)); x = sg[idx]; d = D[idx]
            for _ in range(4):
                p = 1 / (1 + np.exp(-(off + b * x)))
                grad = np.sum((d - p) * x) - ridge * b; hess = np.sum(p * (1 - p)) + ridge
                b += grad / hess
        s = S[t]
        p0 = (w0[s] + 1) / (c0[s] + 2) if c0[s] else .5
        p1 = 1 / (1 + np.exp(-(np.log(p0 / (1 - p0)) + b * sg[t])))
        q0 = p0 if D[t] else 1 - p0; q1 = p1 if D[t] else 1 - p1
        out[t] = np.log(q1 / q0) / LOG2
    return out
def scoreC(G, Y):
    w = G - G.mean(); return w * (Y - Y.mean()) * len(Y) / (len(Y) - 1)  # mean = Cov(w,Y), w = NDX weight in {0,1}
def markov(n, rng, stay, k=2, p=None):
    x = np.empty(n, int); x[0] = rng.integers(k)
    for t in range(1, n): x[t] = x[t-1] if rng.random() < stay else rng.integers(k)
    return x
SP = np.array([24, 17, 23, 43]) / 107
def gen(kind, n, rng):
    S = rng.choice(4, n, p=SP)
    if kind == "null_iid":
        G = markov(n, rng, .9); D = rng.random(n) < .5; Y = np.where(D, 1, -1) * rng.exponential(.024, n)
    elif kind == "null_persist":     # independent but both slow: regime base rate in D, slow G
        G = markov(n, rng, .97); reg = markov(n, rng, .98); D = rng.random(n) < np.where(reg, .65, .35)
        Y = np.where(D, 1, -1) * rng.exponential(.024, n)
    elif kind.startswith("hit"):     # direction info, symmetric
        h = float(kind[3:]); G = markov(n, rng, .9); D = np.where(rng.random(n) < h, G == 1, G == 0)
        Y = np.where(D, 1, -1) * rng.exponential(.024, n)
    elif kind == "magnitude":        # P(D|G)=.5 but E[Y|G] = +-1%/month
        G = markov(n, rng, .9); D = rng.random(n) < .5
        big = np.where(G == 1, .04, .02); small = np.where(G == 1, .02, .04)
        Y = np.where(D, big, -small)
    elif kind == "state_only":       # hit .65 only in state ++ (S==3), else none
        G = markov(n, rng, .9); h = np.where(S == 3, .65, .5)
        D = np.where(rng.random(n) < h, G == 1, G == 0); Y = np.where(D, 1, -1) * rng.exponential(.024, n)
    return S, G.astype(int), D.astype(int), Y
if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = np.random.default_rng(20261218)
    grid = [(107, k) for k in ["null_iid", "null_persist", "hit0.55", "hit0.60", "hit0.65", "hit0.70", "hit0.75", "magnitude", "state_only"]]
    grid += [(n, k) for n in (240, 480) for k in ["null_iid", "null_persist", "hit0.55", "hit0.60", "hit0.65", "magnitude", "state_only"]]
    grid += [(960, k) for k in ["hit0.55", "hit0.60"]]
    print("kind n | A pass%  A mean(bits) | B pass%  B mean | C pass%  C mean(%/mo)")
    bis = {}
    for n, kind in grid:
        bi = bis.setdefault(n, boot_idx(n, rng))
        ra = []; rb = []; rc = []
        for _ in range(reps):
            S, G, D, Y = gen(kind, n, rng)
            for arr, r in ((scoreA(S, G, D), ra), (scoreB(S, G, D), rb), (scoreC(G, Y), rc)):
                m = arr[bi].mean(1); r.append((np.quantile(m, .025) > 0, arr.mean()))
        f = lambda r: (100 * np.mean([a for a, _ in r]), np.mean([b for _, b in r]))
        a, b, c = f(ra), f(rb), f(rc)
        print(f"{kind:12s} {n:3d} | {a[0]:5.1f} {a[1]:+.4f} | {b[0]:5.1f} {b[1]:+.4f} | {c[0]:5.1f} {100*c[1]:+.3f}", flush=True)
