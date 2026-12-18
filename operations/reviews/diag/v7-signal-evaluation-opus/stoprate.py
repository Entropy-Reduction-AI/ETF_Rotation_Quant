"""How often does the PR's stop rule (97.5% bootstrap quantile of mean log2 score <= 0) fire on signals that DO carry information?"""
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); import sim
rng = np.random.default_rng(17); reps = int(sys.argv[2])
print("kind n | A stop%  B stop%  C stop%   (stop = upper 97.5% <= 0)")
for n in (107, 240):
    bi = sim.boot_idx(n, rng)
    for kind in ("null_iid", "hit0.55", "hit0.60", "hit0.65", "magnitude"):
        st = np.zeros(3)
        for _ in range(reps):
            S, G, D, Y = sim.gen(kind, n, rng)
            for i, arr in enumerate((sim.scoreA(S, G, D), sim.scoreB(S, G, D), sim.scoreC(G, Y))):
                st[i] += np.quantile(arr[bi].mean(1), .975) <= 0
        print(f"{kind:10s} {n:3d} | " + "  ".join(f"{100*v/reps:5.1f}" for v in st), flush=True)
