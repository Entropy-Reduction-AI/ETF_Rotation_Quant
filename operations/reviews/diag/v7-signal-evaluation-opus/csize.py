"""Size and power of money test C at stricter bootstrap quantiles."""
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); import sim
rng = np.random.default_rng(5); reps = int(sys.argv[2]); qs = (.025, .01, .005)
print("kind n | pass% at lower quantile", qs)
for n in (107, 240):
    bi = sim.boot_idx(n, rng)
    for kind in ("null_iid", "null_persist", "hit0.60", "hit0.65", "magnitude"):
        c = np.zeros(3)
        for _ in range(reps):
            S, G, D, Y = sim.gen(kind, n, rng); m = sim.scoreC(G, Y)[bi].mean(1)
            c += np.quantile(m, qs) > 0
        print(f"{kind:12s} {n:3d} | " + "  ".join(f"{100*v/reps:5.1f}" for v in c), flush=True)
