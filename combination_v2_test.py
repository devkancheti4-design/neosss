"""THE COMBINATION LAW v2 tested (prompt: prompts/combination_law_v2_prompt.md; predictions: PREDICTIONS_combination2.md).
   python3 combination_v2_test.py
The combining jar with law v2 and its body (combination_jar.RelJar(law_version=2)): partner = the closest fact giving the
shortest new combination; REPLACE when full; only derived facts shorter than half the shortest original feed the cells; facts
weighted by precision 1 / (n - 1) (the last two found on development seed 119, stated before this run). THE TWIN GUARD: every
problem is learned by two twins (independent random starts); a question is answered only when both answer the same.
At most 3,000 rounds or 10 minutes per twin. FRESH seeds 120-122.
  Y1 parity 20 / 30 from 50 n strings     Y2 parity 20 from 40 strings     Y3 digit sum mod 10, 8 digits, 2,000 numbers
  Y4 no harm: parity 14, parity 10, mod 97, mod 997     Y5 random labels (14 bits)     Y7 a protected skill
Writes combination_v2_results.json."""
import json, os, resource, time
import numpy as np
from combination_jar import RelJar
from routed import routing_act
import combination_test as ct

SEEDS = tuple(int(x) for x in os.environ.get("SEEDS", "120,121,122").split(","))
PART = os.environ.get("PART", "all")      # all | core (the per-seed tests) | extra (Y4 parity 10 / mod 97 / mod 997, Y7)
OUT = os.environ.get("OUT", "combination_v2_results.json")

def twins(data, seed):
    P, W, Pq, Wq, S, wholes = data
    t0 = time.time()
    Js = [RelJar(S, 16, seed, law_version=2), RelJar(S, 16, seed + 7919, law_version=2)]
    rounds = [J.consolidate(P, W, max_rounds=3000, max_seconds=600) for J in Js]
    preds = [J.answer(Pq, wholes) for J in Js]
    pred = np.where(preds[0] == preds[1], preds[0], -1)
    one = preds[0]
    return {"right": float((pred == Wq).mean()), "wrong": float(((pred >= 0) & (pred != Wq)).mean()),
            "abstained": float((pred < 0).mean()), "single_twin_wrong": float(((one >= 0) & (one != Wq)).mean()),
            "rounds": rounds, "seconds": time.time() - t0, "derived": [len(J.derived) for J in Js],
            "originals": len(W), "locked": [int(J.locked.sum()) for J in Js], "flagged": [len(J.flagged) for J in Js],
            "comb_acts_FOLLOW_HOLD_DERIVE_FLAG_REPLACE": [J.comb_acts.tolist() for J in Js]}

def line(tag, r):
    return (f"{tag}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:4.1f}% abstain {100 * r['abstained']:5.1f}% "
            f"(one twin alone: wrong {100 * r['single_twin_wrong']:.1f}%) | rounds {r['rounds']} {r['seconds']:5.0f}s "
            f"derived {r['derived']} locked {r['locked']}")

if __name__ == "__main__":
    t_all = time.time()
    res = []
    save = lambda: json.dump(res, open(OUT, "w"), indent=1)
    tests = [("Y1 parity 20", lambda s: ct.parity(20, 1000, s)), ("Y1 parity 30", lambda s: ct.parity(30, 1500, s)),
             ("Y2 parity 20 from 40", lambda s: ct.parity(20, 40, s)), ("Y3 digit sum 8", lambda s: ct.digits(s)),
             ("Y5 random labels 14", lambda s: ct.parity(14, 700, s, True)), ("Y4 parity 14", lambda s: ct.parity(14, 700, s))]
    for name, mk in (tests if PART in ("all", "core") else []):
        for seed in SEEDS:
            r = twins(mk(seed), seed)
            res.append({"test": name, "seed": seed, **r}); save()
            print(line(f"{name:22s} seed {seed}", r), flush=True)
    if PART == "core":
        raise SystemExit(print(f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.0f} MB, total {time.time() - t_all:.0f}s"))
    for name, mk in (("Y4 parity 10", lambda s: ct.parity(10, 500, s)), ("Y4 mod 97", lambda s: ct.modp(97, s)), ("Y4 mod 997", lambda s: ct.modp(997, s))):
        r = twins(mk(120), 120)
        res.append({"test": name, "seed": 120, **r}); save()
        print(line(f"{name:22s} seed 120", r), flush=True)
    # Y7: mod 97 protected, then parity 10 on new symbols in the same jar
    P1, W1, Pq1, Wq1, _, _ = ct.modp(97, 120)
    P2, W2, Pq2, Wq2, _, _ = ct.parity(10, 500, 120)
    J = RelJar(97 + 22, 16, 120, law_version=2)
    J.consolidate(P1, W1, max_rounds=3000)
    before = float((J.answer(Pq1, np.arange(97)) == Wq1).mean())
    for c in range(97):
        bits = int(J.protected[c]) | (int(J.locked[c]) << 1) | (1 << 2) | (1 << 4) | (int(J.protected[c]) << 7)
        if routing_act(bits) == 2:
            J.protected[c] = True
    snap = J.theta[:97].copy()
    origs = J.originals(P1, W1) + J.originals(P2 + 97, W2 + 97)
    hist = np.full((J.S, 201), np.nan, np.float32); ghist = []
    for rnd in range(3000):
        added = J.derive(origs, set(range(97)) | {117, 118}) if rnd % 25 == 0 else 0
        lim = 0.5 * min(len(r) for r in origs)
        facts = origs + [r for r in J.derived if len(r) < lim]
        changed = J.round(J.grouped(facts), np.zeros(J.S, bool), hist, ghist, rnd)
        if not changed and not added and rnd > 50:
            break
    after = float((J.answer(Pq1, np.arange(97)) == Wq1).mean())
    par = float((J.answer(Pq2 + 97, np.array([117, 118])) == Wq2 + 97).mean())
    y7 = {"test": "Y7", "mod97_before": before, "mod97_after": after, "bit_for_bit": bool(np.array_equal(snap, J.theta[:97])),
          "parity10_alongside": par}
    res.append(y7); save()
    print(f"Y7: mod 97 {100 * before:.1f}% -> {100 * after:.1f}%, bit for bit {y7['bit_for_bit']}, parity 10 alongside {100 * par:.1f}%", flush=True)
    print(f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.0f} MB, total {time.time() - t_all:.0f}s")
