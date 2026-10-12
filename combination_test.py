"""THE COMBINATION LAW tested (prompt: prompts/combination_law_prompt.md; predictions: PREDICTIONS_combination.md).
   python3 combination_test.py
The user: "here is the law, now with all laws, with lifetime law, do test". FRESH seeds 100-102.
PART 1 (the prompt's X1-X7): the combining jar (combination_jar.RelJar: structure law v3 over relations + derivation rounds
every 25 rounds under the combination law), at most 3,000 rounds or 10 minutes per run.
  X1 parity 14 / 20 / 30 bits from 50 n strings          X2 parity 20 bits from 40 strings
  X3 digit sum mod 10 of 8-digit numbers from 2,000         X4 parity 14 with RANDOM labels
  X5 mod 97, mod 997 (30 facts per symbol), parity 10       X6 derived facts, time, memory
  X7 mod 97 learned and protected (routing law), then parity 10 on new symbols in the same jar: mod 97 bit for bit?
  control: the same jar without derivation rounds (= the flat jar v3) on parity 14 / 20 / 30 and digits, seed 100
PART 2 (with the lifetime law): ENGINE=rel, the lifetime jar's small jars are combining jars (body v4):
  the 12-skill + noise stream (seed 100); parity 14, parity 20 and the digit sum streamed through it (seed 100)
Writes combination_results.json after every run."""
import json, os, resource, time
import numpy as np
os.environ["ENGINE"] = "rel"; os.environ["BODY"] = "4"
from combination_jar import RelJar
from routed import routing_act
import lifetime_test as lt

SEEDS = (100, 101, 102)
CAP = 600

def parity(n, n_tr, seed, random_labels=False):
    rng = np.random.default_rng(seed)
    n_te = min(20000, 2 ** n - n_tr)
    if n <= 16:
        codes = rng.choice(2 ** n, n_tr + n_te, replace=False)
    else:
        codes = rng.permutation(np.unique(rng.integers(0, 2 ** n, 3 * (n_tr + n_te))))[: n_tr + n_te]
    X = ((codes[:, None] >> np.arange(n)) & 1)
    P = 2 * np.arange(n)[None, :] + X
    W = 2 * n + X.sum(1) % 2
    if random_labels:
        W = 2 * n + rng.integers(0, 2, len(W))
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:], 2 * n + 2, np.array([2 * n, 2 * n + 1])

def digits(seed, n_tr=2000):
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 10, (n_tr + 20000, 8))
    P = 10 * np.arange(8)[None, :] + X
    W = 80 + X.sum(1) % 10
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:], 90, np.arange(80, 90)

def modp(p, seed):
    rng = np.random.default_rng(seed)
    n_tr, n_te = 30 * p, min(20000, p * p - 30 * p)
    codes = rng.choice(p * p, n_tr + n_te, replace=False)
    a, b = codes // p, codes % p
    P = np.stack([a, b], 1); W = (a + b) % p
    return P[:n_tr], W[:n_tr], P[n_tr:], W[n_tr:], p, np.arange(p)

def run(data, seed, comb=True):
    P, W, Pq, Wq, S, wholes = data
    t0 = time.time()
    J = RelJar(S, 16, seed, use_combination=comb)
    rounds = J.consolidate(P, W, max_rounds=3000, max_seconds=CAP)
    pred = J.answer(Pq, wholes)
    lens = [len(r) for r in J.derived]
    return {"right": float((pred == Wq).mean()), "wrong": float(((pred >= 0) & (pred != Wq)).mean()),
            "abstained": float((pred < 0).mean()), "rounds": rounds, "seconds": time.time() - t0, "locked": int(J.locked.sum()),
            "derived": len(J.derived), "originals": len(W), "shortest_derived": min(lens) if lens else None,
            "flagged": len(J.flagged), "comb_acts_FOLLOW_HOLD_DERIVE_FLAG": J.comb_acts.tolist(), "reseeds": int(J.reseeds.sum())}

def line(tag, r):
    return (f"{tag}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:4.1f}% abstain {100 * r['abstained']:5.1f}% | "
            f"{r['rounds']} rounds {r['seconds']:5.1f}s locked {r['locked']} derived {r['derived']} (shortest {r['shortest_derived']}) "
            f"flagged {r['flagged']}")

if __name__ == "__main__":
    t_all = time.time()
    res = {"part1": [], "control": [], "x7": [], "part2": []}
    save = lambda: json.dump(res, open("combination_results.json", "w"), indent=1)
    for name, mk in (("X1 parity 14", lambda s: parity(14, 700, s)), ("X1 parity 20", lambda s: parity(20, 1000, s)),
                     ("X1 parity 30", lambda s: parity(30, 1500, s)), ("X2 parity 20 from 40", lambda s: parity(20, 40, s)),
                     ("X3 digit sum", lambda s: digits(s)), ("X4 random labels 14", lambda s: parity(14, 700, s, True))):
        for seed in SEEDS:
            r = run(mk(seed), seed)
            res["part1"].append({"test": name, "seed": seed, **r}); save()
            print(line(f"{name:22s} seed {seed}", r), flush=True)
    for name, mk in (("X5 mod 97", lambda s: modp(97, s)), ("X5 mod 997", lambda s: modp(997, s)), ("X5 parity 10", lambda s: parity(10, 500, s))):
        r = run(mk(100), 100)
        res["part1"].append({"test": name, "seed": 100, **r}); save()
        print(line(f"{name:22s} seed 100", r), flush=True)
    for name, mk in (("control parity 14", lambda s: parity(14, 700, s)), ("control parity 20", lambda s: parity(20, 1000, s)),
                     ("control parity 30", lambda s: parity(30, 1500, s)), ("control digit sum", lambda s: digits(s))):
        r = run(mk(100), 100, comb=False)
        res["control"].append({"test": name, "seed": 100, **r}); save()
        print(line(f"{name:22s} seed 100 (no combination)", r), flush=True)
    # X7: mod 97 protected, then parity 10 on new symbols in the same jar
    P1, W1, Pq1, Wq1, _, _ = modp(97, 100)
    P2, W2, Pq2, Wq2, _, _ = parity(10, 500, 100)
    J = RelJar(97 + 22, 16, 100)
    J.consolidate(P1, W1, max_rounds=3000)
    before = float((J.answer(Pq1, np.arange(97)) == Wq1).mean())
    for c in range(97):
        bits = int(J.protected[c]) | (int(J.locked[c]) << 1) | (1 << 2) | (1 << 4) | (int(J.protected[c]) << 7)
        if routing_act(bits) == 2:
            J.protected[c] = True
    snap = J.theta[:97].copy()
    pad = lambda Pm, w: np.concatenate([Pm, np.full((len(Pm), w - Pm.shape[1]), -1)], 1)
    # the two skills' facts have different sizes: consolidate them as one list of relations
    origs = J.originals(P1, W1) + J.originals(P2 + 97, W2 + 97)
    J2P, J2W = None, None
    t0 = time.time()
    hist = np.full((J.S, 201), np.nan, np.float32); ghist = []
    for rnd in range(3000):
        added = J.derive(origs, set(range(97)) | {117, 118}) if rnd % 25 == 0 else 0
        facts = origs + J.derived
        flagged = np.zeros(J.S, bool)
        changed = J.round(J.grouped(facts), flagged, hist, ghist, rnd)
        if not changed and not added and rnd > 50:
            break
    after = float((J.answer(Pq1, np.arange(97)) == Wq1).mean())
    par = float((J.answer(Pq2 + 97, np.array([117, 118])) == Wq2 + 97).mean())
    x7 = {"mod97_before": before, "mod97_after": after, "bit_for_bit": bool(np.array_equal(snap, J.theta[:97])),
          "protected": int(J.protected.sum()), "parity10_learned": par}
    res["x7"].append(x7); save()
    print(f"X7: mod 97 {100 * before:.1f}% -> {100 * after:.1f}%, bit for bit {x7['bit_for_bit']}, protected {x7['protected']}, parity 10 alongside {100 * par:.1f}%", flush=True)
    # PART 2: with the lifetime law
    r = lt.run(100, True)
    learned = sum(1 for f in r["final"] if not f["noise"] and f["right"] >= 0.9)
    res["part2"].append({"test": "12-skill stream", "learned": learned, "final": r["final"], "acts": r["acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN"]}); save()
    print(f"PART 2 lifetime stream (combining small jars) seed 100: {learned} of 12 skills, wrong max {100 * max(f['wrong'] for f in r['final']):.1f}%, acts {r['acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN']}", flush=True)
    for name, mk in (("parity 14", lambda: parity(14, 700, 100)), ("parity 20", lambda: parity(20, 1000, 100)), ("digit sum", lambda: digits(100))):
        P, W, Pq, Wq, S, wholes = mk()
        sk = ([{"p": name, "noise": False, "off": 0, "P": np.concatenate([P, Pq]), "W": np.concatenate([W, Wq]), "n_tr": len(W)}], S)
        r = lt.run(100, True, sk_override=sk, batch=max(1, len(W) // 10), rounds=300, extra=30)
        f = r["final"][0]
        res["part2"].append({"test": name, **f, "acts": r["acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN"], "retired": r["retired"]}); save()
        print(f"PART 2 lifetime + combination, {name}: right {100 * f['right']:.1f}% wrong {100 * f['wrong']:.1f}% abstain {100 * f['abstained']:.1f}% "
              f"acts {r['acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN']} retired {r['retired']} {r['seconds']:.0f}s", flush=True)
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
    res["wall_seconds"] = time.time() - t_all
    save()
    print(f"peak memory {res['peak_rss_mb']:.0f} MB, total {res['wall_seconds']:.0f}s")
