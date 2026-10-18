"""THE DERIVATION LAW tested (prompt: prompts/derivation_law_prompt.md; predictions: PREDICTIONS_derivation.md).
   python3 derivation_test.py <test> <seed> [twins]
The jar: structure law v3 + combination v2's partner rule + THE DERIVATION LAW (RelJar(law_version=3)) + the twin guard;
at most 3,000 rounds or 10 minutes per twin. Tests:
  mod307_d12 / mod997_d15 / mod307_d3   mod p from random facts at mean degree d (= 3 x facts / p)
  add600                                addition 0..99 from 600 facts (6%)
  par20_40                              20-bit parity from 40 strings (room 4x)
  par14 / par20 / par30 / dig8 / mod97 / mod997   the v2 tests (no harm)
Writes derivation_results_<test>_s<seed>.json."""
import json, sys, time
import numpy as np
import combination_test as ct
from combination_jar import RelJar


def modp_deg(p, d, seed):
    rng = np.random.default_rng(seed); c = rng.permutation(p * p); a, b = c // p, c % p
    N = int(round(d * p / 3)); te = slice(N, N + 2000)
    return np.stack([a[:N], b[:N]], 1), (a[:N] + b[:N]) % p, np.stack([a[te], b[te]], 1), (a[te] + b[te]) % p, p, np.arange(p)


def add600(seed):
    rng = np.random.default_rng(seed); c = rng.permutation(10000); a, b = c // 100, c % 100
    return np.stack([a[:600], b[:600]], 1), a[:600] + b[:600], np.stack([a[600:2600], b[600:2600]], 1), a[600:2600] + b[600:2600], 199, np.arange(199)


TESTS = {"mod307_d12": lambda s: modp_deg(307, 12, s), "mod997_d15": lambda s: modp_deg(997, 15, s),
         "mod307_d3": lambda s: modp_deg(307, 3, s), "add600": add600, "par20_40": lambda s: ct.parity(20, 40, s),
         "par14": lambda s: ct.parity(14, 700, s), "par20": lambda s: ct.parity(20, 1000, s), "par30": lambda s: ct.parity(30, 1500, s),
         "dig8": lambda s: ct.digits(s), "mod97": lambda s: ct.modp(97, s), "mod997": lambda s: ct.modp(997, s)}

def protect(seed):
    """Z8: mod 97 learned and protected (routing law), then parity 10 on new symbols in the same jar (law 3)."""
    from routed import routing_act
    P1, W1, Pq1, Wq1, _, _ = ct.modp(97, seed)
    P2, W2, Pq2, Wq2, _, _ = ct.parity(10, 500, seed)
    import os
    lv = int(os.environ.get("LAW", 3))
    J = RelJar(97 + 22, 16, seed, law_version=lv)
    corr = os.environ.get("CORRECTED") == "1"
    if corr:
        J.reduced_len, J.stop_when_locked = "median", True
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
        changed = J.round(J.grouped(origs + J.derived), np.zeros(J.S, bool), hist, ghist, rnd)
        if not changed and not added and rnd > 50:
            break
    after = float((J.answer(Pq1, np.arange(97)) == Wq1).mean())
    par = float((J.answer(Pq2 + 97, np.array([117, 118])) == Wq2 + 97).mean())
    r = {"test": "Z8 protect", "seed": seed, "mod97_before": before, "mod97_after": after,
         "bit_for_bit": bool(np.array_equal(snap, J.theta[:97])), "parity10_alongside": par}
    json.dump(r, open(f"derivation{'' if lv == 3 else '2'}{'c' if corr else ''}_results_protect_s{seed}.json", "w"), indent=1)
    print(f"law {lv} Z8 seed {seed}: mod 97 {100 * before:.1f}% -> {100 * after:.1f}%, bit for bit {r['bit_for_bit']}, parity 10 alongside {100 * par:.1f}%", flush=True)


if __name__ == "__main__":
    test, seed = sys.argv[1], int(sys.argv[2])
    if test == "protect":
        protect(seed); sys.exit()
    twins = len(sys.argv) < 4 or sys.argv[3] != "single"
    import os
    LV = int(os.environ.get("LAW", 3))                       # 3 = THE DERIVATION LAW, 4 = THE DERIVATION LAW v2
    CORR = os.environ.get("CORRECTED") == "1"                # RESEARCH 76: typical-length REDUCED + derive only while unlocked
    P, W, Pq, Wq, S, wh = TESTS[test](seed)
    t0 = time.time()
    Js = [RelJar(S, 16, seed, law_version=LV)] + ([RelJar(S, 16, seed + 7919, law_version=LV)] if twins else [])
    if CORR:
        for J in Js:
            J.reduced_len, J.stop_when_locked = "median", True
    rounds = [J.consolidate(P, W, max_rounds=3000, max_seconds=600) for J in Js]
    preds = [J.answer(Pq, wh) for J in Js]
    pred = preds[0] if not twins else np.where(preds[0] == preds[1], preds[0], -1)
    r = {"test": test, "seed": seed, "law": LV, "corrected": CORR, "twins": twins, "right": float((pred == Wq).mean()), "wrong": float(((pred >= 0) & (pred != Wq)).mean()),
         "single_twin_wrong": float(((preds[0] >= 0) & (preds[0] != Wq)).mean()), "rounds": rounds, "seconds": time.time() - t0,
         "originals": int(len(W)), "derived": [len(J.derived) for J in Js], "steps": [len(J.steps) for J in Js],
         "max_derived_plus_steps": [J.max_total for J in Js], "cap": 4 * int(len(W)), "locked": [int(J.locked.sum()) for J in Js],
         "acts_FOLLOW_HOLD_DERIVE_STEP_FLAG_SWAP_DROP": [J.comb_acts3.tolist() for J in Js]}
    json.dump(r, open(f"derivation{'' if LV == 3 else '2'}{'c' if CORR else ''}_results_{test}_s{seed}.json", "w"), indent=1)
    print(f"law {LV}{'c' if CORR else ''} {test:11s} seed {seed}{'' if twins else ' (one jar)'}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:4.1f}% "
          f"(one twin wrong {100 * r['single_twin_wrong']:.1f}%) | rounds {rounds} {r['seconds']:.0f}s | derived {r['derived']} steps {r['steps']} "
          f"max {r['max_derived_plus_steps']} cap {r['cap']} | acts {r['acts_FOLLOW_HOLD_DERIVE_STEP_FLAG_SWAP_DROP'][0]}", flush=True)
