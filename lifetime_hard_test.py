"""THE LIFETIME LAW on the problems one big jar could not settle (predictions: PREDICTIONS_lifetime_hard.md).
   BODY=4 python3 lifetime_hard_test.py
The user: "now try them with lifetime law". Each problem streams in 10 batches through the lifetime jar (lifetime_test.run,
body v4: K = 6 slots, structure law v3 in every jar, 300 rounds after every batch, then up to 30 more checkpoints, or 10 for
mod 9,973): a jar is born on the first batch and ADOPTS new symbols as they arrive (structure can grow from a core); a jar
that stops improving and is not used DISSOLVES and its facts are reborn in a fresh jar (a restart); a settled jar RETIRES.
  parity 14 / 20 bits (50 n strings; flat jar v3: 0% on every seed)   seeds 80-82
  a + b mod 997 (30 facts per symbol; flat v3: 100%)                   seed 80 (sanity)
  a + b mod 9,973 (30 facts per symbol; flat v3: 0% on every seed)     seed 80 (time)
Held-out: up to 20,000 unseen facts each. Writes lifetime_hard_results.json.
"""
import json
import time

import numpy as np

import lifetime_test as lt


def parity_skill(n, seed):
    rng = np.random.default_rng(seed)
    n_tr = 50 * n
    n_te = min(20000, 2 ** n - n_tr)
    codes = rng.choice(2 ** n, n_tr + n_te, replace=False) if n <= 16 else \\
        rng.permutation(np.unique(rng.integers(0, 2 ** n, 3 * (n_tr + n_te))))[: n_tr + n_te]
    X = ((codes[:, None] >> np.arange(n)) & 1)
    return [{"p": f"parity{n}", "noise": False, "off": 0, "P": 2 * np.arange(n)[None, :] + X, "W": 2 * n + X.sum(1) % 2,
             "n_tr": n_tr}], 2 * n + 2


def mod_skill(p, seed):
    rng = np.random.default_rng(seed)
    n_tr, n_te = 30 * p, min(20000, p * p - 30 * p)
    codes = rng.choice(p * p, n_tr + n_te, replace=False)
    a, b = codes // p, codes % p
    return [{"p": p, "noise": False, "off": 0, "P": np.stack([a, b], 1), "W": (a + b) % p, "n_tr": n_tr}], p


if __name__ == "__main__":
    t_all = time.time()
    res = []
    plan = [("parity14", s) for s in (80, 81, 82)] + [("parity20", s) for s in (80, 81, 82)] + [("mod997", 80), ("mod9973", 80)]
    for name, seed in plan:
        sk = parity_skill(int(name[6:]), seed) if name.startswith("parity") else mod_skill(int(name[3:]), seed)
        n_tr = sk[0][0]["n_tr"]
        r = lt.run(seed, True, sk_override=sk, batch=max(1, n_tr // 10), rounds=300, extra=10 if name == "mod9973" else 30)
        f = r["final"][0]
        res.append({"problem": name, "seed": seed, **{k: v for k, v in r.items() if k != "log"},
                    "residual_trace": [c["right"][0] for c in r["log"]]})
        json.dump(res, open("lifetime_hard_results.json", "w"), indent=1)
        print(f"{name:9s} seed {seed}: right {100 * f['right']:5.1f}% wrong {100 * f['wrong']:4.1f}% abstain {100 * f['abstained']:5.1f}% | "
              f"checkpoints {r['checkpoints']} acts FOLLOW/KEEP/RETIRE/DISSOLVE/SPAWN {r['acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN']} "
              f"retired {r['retired']} | {r['seconds']:.0f}s", flush=True)
    print(f"total {time.time() - t_all:.0f}s")
