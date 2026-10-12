"""Why the derivation laws failed (RESEARCH section 74).   python3 derivation_investigation.py [part]
Part A (group tables): mod 307 from degree 12, seed 150, ONE jar with THE DERIVATION LAW v2 (law_version=4), run by hand so
each derivation round can be measured:
  - what the stored derived facts are (new TABLE facts a + b = c, 2-symbol facts, other);
  - how many of the current steps COULD make a new table fact right now (an original sharing two of the step's symbols with
    consistent signs; Lemma 13/14), against how many table facts were actually derived;
  - what partners the law's search picked for the steps.
Part B (the ceiling): how many new table facts the training facts allow in one and two generations, against the ~1,840
needed to lift the degree from 12 to 30 (the move dynamics' threshold at p = 307).
Part C (oracle): the real jar given 1,840 extra TRUE table facts directly (degree 30): does it then learn?
Part D (cost): mod 997 at 30p, law 4: facts held and seconds per derivation round vs per structure round."""
import sys
import time
from collections import defaultdict
from itertools import combinations

import numpy as np

from combination_jar import RelJar, key_of
from derivation_test import modp_deg
import combination_test as ct

p, d, seed = 307, 12, 150
part = sys.argv[1] if len(sys.argv) > 1 else "ABCD"


def is_table_fact(r, p):
    """A 3-symbol relation with coefficients (+1, +1, -1): a + b = c (mod p)?"""
    if len(r) != 3:
        return False
    pos = [s for s, c in r.items() if c > 0]; neg = [s for s, c in r.items() if c < 0]
    if len(pos) == 1 and len(neg) == 2:
        pos, neg = neg, pos
    return len(pos) == 2 and len(neg) == 1 and (pos[0] + pos[1]) % p == neg[0]


def pair_index(facts):
    idx = defaultdict(list)
    for k, f in enumerate(facts):
        for u, v in combinations(sorted(f), 2):
            idx[(u, v)].append(k)
    return idx


def potential(steps, origs, idx, held):
    """Steps that could make a NEW table fact now with one original sharing two symbols (consistent signs)."""
    n_steps_with, results = 0, set()
    for s in steps:
        if len(s) != 4:
            continue
        found = False
        for u, v in combinations(sorted(s), 2):
            for k in idx.get((u, v), []):
                o = origs[k]
                if s[u] * o[u] == s[v] * o[v]:                  # the same relation on both: one of s - o, s + o cancels both
                    r = RelJar.combine(s, o)
                    if r and is_table_fact(r, p) and key_of(r) not in held:
                        results.add(key_of(r)); found = True
        n_steps_with += found
    return n_steps_with, len(results)


if "A" in part:
    P, W, Pq, Wq, S, wh = modp_deg(p, d, seed)
    J = RelJar(S, 16, seed, law_version=4)
    origs = J.originals(P, W)
    answers = set(int(w) for w in np.unique(W))
    idx = pair_index(origs)
    hist = np.full((S, 201), np.nan, np.float32); ghist = []
    print(f"A. mod {p} degree {d} seed {seed}: {len(origs)} originals; ±1 originals {sum(all(abs(c) == 1 for c in o.values()) for o in origs)}", flush=True)
    t0 = time.time()
    for rnd in range(0, 1001):
        if rnd % 25 == 0:
            held = {key_of(r) for r in origs + J.derived + J.steps}
            pot_steps, pot_new = potential(J.steps, origs, idx, held)
            acts0 = J.comb_acts3.copy()
            J.derive(origs, answers)
            da = J.comb_acts3 - acts0
            table = sum(is_table_fact(r, p) for r in J.derived)
            lens = np.bincount([len(r) for r in J.steps], minlength=8)[:8] if J.steps else np.zeros(8, int)
            ages = np.array(J.step_age) if J.step_age else np.zeros(1)
            if rnd % 100 == 0:
                print(f"  round {rnd:4d}: before deriving, steps that COULD make a new table fact {pot_steps:4d} (distinct new table facts "
                      f"{pot_new:4d}) | this round: DERIVE {da[2]:4d} STEP {da[3]:5d} SWAP {da[5]:3d} DROP {da[6]:5d} | now: derived "
                      f"{len(J.derived):4d} (table facts {table:4d}), steps {len(J.steps):5d} (lengths 3/4/5: {lens[3]}/{lens[4]}/{lens[5]}), "
                      f"step age median {np.median(ages):.0f} | {time.time() - t0:.0f}s", flush=True)
        J.round(J.grouped(origs + J.derived), np.zeros(S, bool), hist, ghist, rnd)

if "B" in part:
    P, W, Pq, Wq, S, wh = modp_deg(p, d, seed)
    origs = RelJar(S, 16, seed).originals(P, W)
    origs = [o for o in origs if all(abs(c) == 1 for c in o.values())]
    held = {key_of(o) for o in origs}
    idx = pair_index(origs)
    by_sym = defaultdict(list)
    for k, o in enumerate(origs):
        for s in o:
            by_sym[s].append(k)
    steps = {}
    for s_, ks in by_sym.items():                                       # every pair of originals sharing a symbol
        for i, j in combinations(ks, 2):
            r = RelJar.combine(origs[i], origs[j])
            if r and len(r) == 4:
                steps[key_of(r)] = r
    gen1 = set()
    for st in steps.values():
        for u, v in combinations(sorted(st), 2):
            for k in idx.get((u, v), []):
                r = RelJar.combine(st, origs[k])
                if r and is_table_fact(r, p) and key_of(r) not in held:
                    gen1.add(key_of(r))
    print(f"B. the ceiling: {len(origs)} originals give {len(steps)} distinct 4-symbol steps (pairs sharing one symbol); "
          f"one generation (step + original) gives {len(gen1)} NEW table facts; needed for degree 30: "
          f"{int(30 * p / 3) - len(origs)} (of {p * p} in the table)", flush=True)
    g2_origs = origs + [dict(k) for k in gen1]
    held2 = {key_of(o) for o in g2_origs}
    idx2 = pair_index(g2_origs)
    by2 = defaultdict(list)
    for k, o in enumerate(g2_origs):
        for s in o:
            by2[s].append(k)
    gen2 = set()
    rng = np.random.default_rng(0)
    for s_, ks in by2.items():
        ks = ks if len(ks) <= 60 else list(rng.choice(ks, 60, replace=False))
        for i, j in combinations(ks, 2):
            st = RelJar.combine(g2_origs[i], g2_origs[j])
            if not st or len(st) != 4:
                continue
            for u, v in combinations(sorted(st), 2):
                for k in idx2.get((u, v), []):
                    r = RelJar.combine(st, g2_origs[k])
                    if r and is_table_fact(r, p) and key_of(r) not in held2:
                        gen2.add(key_of(r))
    print(f"   a second generation (from originals + generation 1, sampled) gives at least {len(gen2)} more", flush=True)

if "C" in part:
    rng = np.random.default_rng(seed); c = rng.permutation(p * p); a, b = c // p, c % p
    N0, N1 = int(round(d * p / 3)), int(round(30 * p / 3))
    te = slice(N1, N1 + 2000)
    Pq, Wq = np.stack([a[te], b[te]], 1), (a[te] + b[te]) % p
    for N in (N0, N1):
        P, W = np.stack([a[:N], b[:N]], 1), (a[:N] + b[:N]) % p
        t0 = time.time(); J = RelJar(p, 16, seed, use_combination=False); J.consolidate(P, W, max_rounds=3000, max_seconds=600)
        o = J.answer(Pq, np.arange(p))
        print(f"C. oracle: the real jar (structure law alone) on mod {p} with {N} true facts (degree {3 * N / p:.0f}): right "
              f"{100 * np.mean(o == Wq):.1f}% wrong {100 * np.mean((o >= 0) & (o != Wq)):.1f}% | {time.time() - t0:.0f}s", flush=True)

if "D" in part:
    P, W, Pq, Wq, S, wh = ct.modp(997, seed)
    J = RelJar(S, 16, seed, law_version=4)
    origs = J.originals(P, W); answers = set(int(w) for w in np.unique(W))
    hist = np.full((S, 201), np.nan, np.float32); ghist = []
    td, ts, nd = 0.0, 0.0, 0
    for rnd in range(0, 101):
        if rnd % 25 == 0:
            t0 = time.time(); J.derive(origs, answers); dt = time.time() - t0; td += dt; nd += 1
            print(f"D. mod 997 at 30p, derivation round at {rnd:3d}: facts searched {len(origs) + len(J.derived) + len(J.steps):6d} "
                  f"(steps {len(J.steps)}), {dt:.1f}s", flush=True)
        t0 = time.time(); J.round(J.grouped(origs + J.derived), np.zeros(S, bool), hist, ghist, rnd); ts += time.time() - t0
    print(f"D. mean seconds: a derivation round {td / nd:.1f}, a structure round {ts / 101:.3f}; locked {int(J.locked.sum())}/997 by round 100", flush=True)
