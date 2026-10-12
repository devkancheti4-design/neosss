"""THE LIFETIME LAW on a stream of skills (prompt: prompts/lifetime_law_prompt.md; predictions: PREDICTIONS_lifetime.md).
   python3 lifetime_test.py
The law dotlaw/originals/lifetime.c (verbatim; port lifetime_law.py equal to the C on all 256 bytes). The body exactly as the
prompt specifies:
  the big jar has K = 6 SLOTS; a small jar in a slot owns a set of symbols and learns them with THE STRUCTURE LAW v3
  (structure3_test.Jar, m = 16), up to 300 rounds after each batch
  the stream: 12 skills a + b mod p (p = 97, 89, 83, 79, 73, 71, 67, 61, 59, 53, 47, 43) on their own fresh symbols, 30 facts
  per symbol, in order, plus ONE NOISE skill (97 fresh symbols, RANDOM wholes) after the 6th; batches of 500 facts; then up
  to 30 empty checkpoints (consolidation goes on) until no jar lives and nothing is unexplained
  routing of a fact: to the living or archived jar that owns its symbols; a fact whose symbols no jar owns is UNEXPLAINED
  (it waits in the pool)
  life checkpoint after every batch, every slot measures: ALIVE; LEARNING (mean residual fell by >= 1% of max(residual,
  0.05) since the last checkpoint, or born fewer than 2 checkpoints ago); SETTLED (all its active cells LOCKED); USED (a fact
  of the window answered right through its cells); NOVEL (>= 50 facts in the pool); NEXTBORN (lowest empty slot); PROTECTED
  (never set here: a retired jar leaves its slot for the archive)
  RETIRE: the routing law claims its locked cells (protected); the jar answers from the archive; the slot empties.
  DISSOLVE: its cells are freed, its facts return to the pool, the slot empties. SPAWN: a new jar for every fact in the pool.
THE CONTROL (no lifetime law): the same body; a slot spawns when it is empty, next and the pool is novel, and a jar lives
forever (never retires or dissolves).
Held-out facts of every skill (up to 2,000) are asked after every checkpoint, through the jar that owns their symbols.
FRESH seeds 60-62. Writes lifetime_results.json.
"""
import json
import resource
import time

import numpy as np

import structure3_test as s3
from combination_jar import RelJar
import os as _os
ENGINE = _os.environ.get("ENGINE", "v3")       # "rel": each small jar is the combining jar (structure v3 + combination law)
from lifetime_law import DISSOLVE, KEEP, RETIRE, SPAWN, TABLE as LT
from routed import routing_act

PRIMES = (97, 89, 83, 79, 73, 71, 67, 61, 59, 53, 47, 43)
K, F_NOVEL, BATCH, ROUNDS, EXTRA = 6, 50, 500, 300, 30
SEEDS = (60, 61, 62)
import os
BODY = int(os.environ.get("BODY", 1))
if BODY == 2:      # USED also counts a jar that still answers >= 90% of its own stored facts right (stated before the run)
    SEEDS = (63, 64, 65)
if BODY == 3:      # as 2, and a fact with ONE living owner goes to it, which adopts the fact's new symbols; SPAWN only ever
    SEEDS = (66, 67, 68)   # takes symbols no jar owns (body v2 let a spawn re-own symbols another jar had learned)
if BODY == 4:      # as 3, and a SPAWN takes the largest group of pool facts connected by shared symbols, not the whole pool
    SEEDS = (69, 70, 71)   # (body v3: the noise skill's facts and the next skill's were born into one jar that never settled)


def skills(seed):
    rng = np.random.default_rng(seed)
    out, off = [], 0
    plan = [(p, False) for p in PRIMES[:6]] + [(97, True)] + [(p, False) for p in PRIMES[6:]]
    for p, noise in plan:
        n_tr, n_te = 30 * p, min(2000, p * p - 30 * p)
        codes = rng.choice(p * p, n_tr + n_te, replace=False)
        a, b = codes // p, codes % p
        W = rng.integers(0, p, len(codes)) if noise else (a + b) % p
        out.append({"p": p, "noise": noise, "off": off, "P": np.stack([a, b], 1) + off, "W": W + off, "n_tr": n_tr})
        off += p
    return out, off


class SmallJar:
    def __init__(self, P, W, seed, born):
        self.sym = np.unique(np.concatenate([P.ravel(), W]))
        self.J = (RelJar if ENGINE == "rel" else s3.Jar)(len(self.sym), 16, seed)
        self.P = np.zeros((0, P.shape[1]), int); self.W = np.zeros(0, int)
        self.born, self.res_prev = born, None
        self.add(P, W)

    def adopt(self, new):
        """Body v3: the jar grows new cells (random positions) for symbols that first appear in its facts."""
        new = np.setdiff1d(np.unique(new), self.sym)
        if not len(new):
            return
        P_g, W_g = self.sym[self.P], self.sym[self.W]
        self.sym = np.concatenate([self.sym, new])
        order = np.argsort(self.sym, kind="stable")
        J = self.J
        grow = lambda a, fill: np.concatenate([a, np.full((len(new),) + a.shape[1:], fill, dtype=a.dtype)])
        J.theta = np.concatenate([J.theta, J.rng.uniform(0, 2 * np.pi, (len(new), J.m)).astype(np.float32)])[order]
        J.locked, J.protected = grow(J.locked, False)[order], grow(J.protected, False)[order]
        J.reseeds, J.reopens = grow(J.reseeds, 0)[order], grow(J.reopens, 0)[order]
        self.sym = self.sym[order]
        J.S = len(self.sym)
        if hasattr(J, "clear_derived"):
            J.clear_derived()                     # derived facts were in the old symbol order: they are derived again
        self.P = np.zeros((0, P_g.shape[1]), int); self.W = np.zeros(0, int)
        self.add(P_g, W_g)

    def local(self, x):
        return np.searchsorted(self.sym, x)

    def add(self, P, W):
        self.P = np.concatenate([self.P, self.local(P)]); self.W = np.concatenate([self.W, self.local(W)])

    def residual(self):
        th = self.J.theta
        return float((1 - np.cos(th[self.P].sum(1) - th[self.W]).mean(1)).mean()) if len(self.W) else 1.0

    def settled(self):
        occ = np.bincount(np.concatenate([self.P.ravel(), self.W]), minlength=len(self.sym))
        act = occ >= 2
        return bool(act.any() and self.J.locked[act].all())

    def answer(self, P):
        """Questions whose symbols are not all this jar's are abstained (-1)."""
        loc = np.minimum(self.local(P), len(self.sym) - 1)
        mine = (self.sym[loc] == P).all(1)
        out = np.full(len(P), -1)
        if mine.any():
            pred = self.J.answer(loc[mine], np.arange(len(self.sym)))
            out[mine] = np.where(pred >= 0, self.sym[np.maximum(pred, 0)], -1)
        return out


def largest_group(P, W):
    """The largest set of pool facts connected by shared symbols (union-find over the facts' symbols)."""
    syms = np.unique(np.concatenate([P.ravel(), W]))
    idx = {s: i for i, s in enumerate(syms)}
    parent = list(range(len(syms)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for parts, c in zip(P, W):
        r0 = find(idx[c])
        for a in parts:
            parent[find(idx[a])] = r0
    roots = np.array([find(idx[a]) for a in P[:, 0]])
    vals, counts = np.unique(roots, return_counts=True)
    return np.flatnonzero(roots == vals[np.argmax(counts)])


def ask(P, owner, slots, archive):
    """Each question goes to the jar that owns ALL its symbols (living or archived); otherwise it is abstained."""
    out = np.full(len(P), -1)
    o0 = owner[P[:, 0]]
    same = (owner[P] == o0[:, None]).all(1) & (o0 >= 0)
    for o in np.unique(o0[same]):
        jar = slots[o] if o < 100 else archive[o - 100][0]
        if jar is None:
            continue
        q = np.flatnonzero(same & (o0 == o))
        out[q] = jar.answer(P[q])
    return out


def run(seed, use_law, sk_override=None, batch=None, rounds=None, extra=None):
    global BATCH, ROUNDS, EXTRA
    if batch:
        BATCH = batch
    if rounds:
        ROUNDS = rounds
    if extra is not None:
        EXTRA = extra
    sk, n_sym = sk_override if sk_override else skills(seed)
    stream_P = np.concatenate([s["P"][: s["n_tr"]] for s in sk]); stream_W = np.concatenate([s["W"][: s["n_tr"]] for s in sk])
    first_batch = {}
    pos = 0
    for i, s in enumerate(sk):
        first_batch[i] = pos // BATCH; pos += s["n_tr"]
    batches = [(stream_P[i:i + BATCH], stream_W[i:i + BATCH]) for i in range(0, len(stream_W), BATCH)]
    slots = [None] * K
    archive = []                                        # (jar, theta snapshot at retirement)
    owner = np.full(n_sym, -1)                          # symbol -> slot (0..K-1) or archive (100 + index) or -1
    pool_P, pool_W = np.zeros((0, stream_P.shape[1]), int), np.zeros(0, int)
    log, acts_count = [], np.zeros(5, int)
    reach90 = {i: None for i in range(len(sk))}
    max_living, spawns_without_novel, used_dissolved = 0, 0, 0
    t0 = time.time()
    total = len(batches) + EXTRA
    for b in range(total):
        P, W = batches[b] if b < len(batches) else (np.zeros((0, stream_P.shape[1]), int), np.zeros(0, int))
        if b >= len(batches) and all(s is None for s in slots) and not len(pool_W):
            break
        window = {k: [] for k in range(K)}
        for f in range(len(W)):
            syms = np.concatenate([P[f], [W[f]]])
            o = set(owner[syms].tolist())
            known = o - {-1}
            if BODY >= 3 and len(known) == 1 and next(iter(known)) < 100 and -1 in o:
                k = next(iter(known))                                    # body v3: the one living owner adopts the new symbols
                slots[k].adopt(syms[owner[syms] == -1]); owner[syms] = k
                o = {k}
            if len(o) == 1 and -1 not in o:
                k = o.pop()
                if k < 100:
                    slots[k].add(P[f:f + 1], W[f:f + 1]); window[k].append(f)
            elif BODY < 3 or not known:
                pool_P = np.concatenate([pool_P, P[f:f + 1]]); pool_W = np.concatenate([pool_W, W[f:f + 1]])
        for k, jar in enumerate(slots):
            if jar is not None:
                jar.J.consolidate(jar.P, jar.W, max_rounds=ROUNDS)
        novel = len(pool_W) >= F_NOVEL
        empty = [k for k in range(K) if slots[k] is None]
        nextborn = empty[0] if empty else -1
        acts = []
        for k in range(K):
            jar = slots[k]
            alive = jar is not None
            if alive:
                res = jar.residual()
                learning = (b - jar.born < 2) or (jar.res_prev is not None and jar.res_prev - res >= 0.01 * max(jar.res_prev, 0.05))
                jar.res_prev = res
                settled = jar.settled()
                used = False
                if window[k]:
                    pr = jar.answer(P[window[k]])
                    used = bool((pr == W[window[k]]).any())
                elif BODY >= 2 and len(jar.W):                       # body v2: it still explains its own facts
                    gP, gW = jar.sym[jar.P], jar.sym[jar.W]
                    used = bool((jar.answer(gP) == gW).mean() >= 0.9)
            else:
                learning = settled = used = False
            bits = (1 | (int(alive) << 1) | (int(learning) << 2) | (int(settled) << 3) | (int(used) << 4)
                    | (int(novel) << 5) | (int(k == nextborn) << 6))
            if use_law:
                a = LT[bits]
            else:
                a = SPAWN if (not alive and k == nextborn and novel) else KEEP
            if a == DISSOLVE and used:
                used_dissolved += 1
            acts.append(a)
        for k, a in enumerate(acts):
            acts_count[a] += 1
            jar = slots[k]
            if a == RETIRE:
                for c in range(len(jar.sym)):
                    bits = int(jar.J.protected[c]) | (int(jar.J.locked[c]) << 1) | (1 << 2) | (1 << 4) | (int(jar.J.protected[c]) << 7)
                    if routing_act(bits) == 2:
                        jar.J.protected[c] = True
                archive.append((jar, jar.J.theta.copy()))
                owner[jar.sym] = 100 + len(archive) - 1
                slots[k] = None
            elif a == DISSOLVE:
                pool_P = np.concatenate([pool_P, jar.sym[jar.P]]); pool_W = np.concatenate([pool_W, jar.sym[jar.W]])
                owner[jar.sym] = -1
                slots[k] = None
            elif a == SPAWN:
                if not novel:
                    spawns_without_novel += 1
                if BODY >= 4:                                # body v4: one jar per group of related unexplained facts
                    take = largest_group(pool_P, pool_W)
                else:
                    take = np.arange(len(pool_W))
                jar = SmallJar(pool_P[take], pool_W[take], seed * 1000 + b, b)
                owner[jar.sym] = k
                slots[k] = jar
                rest = np.setdiff1d(np.arange(len(pool_W)), take)
                pool_P, pool_W = pool_P[rest], pool_W[rest]
        max_living = max(max_living, sum(s is not None for s in slots))
        right = []
        for i, s in enumerate(sk):
            Pq, Wq = s["P"][s["n_tr"]:], s["W"][s["n_tr"]:]
            pred = ask(Pq, owner, slots, archive)
            right.append(float((pred == Wq).mean()))
            if reach90[i] is None and right[-1] >= 0.9 and not s["noise"]:
                reach90[i] = b - first_batch[i] + 1
        log.append({"checkpoint": b, "living": sum(s is not None for s in slots), "archived": len(archive), "pool": int(len(pool_W)),
                    "acts": [int(a) for a in acts], "right": right})
    final = []
    for i, s in enumerate(sk):
        Pq, Wq = s["P"][s["n_tr"]:], s["W"][s["n_tr"]:]
        pred = ask(Pq, owner, slots, archive)
        final.append({"p": s["p"], "noise": s["noise"], "right": float((pred == Wq).mean()),
                      "wrong": float(((pred >= 0) & (pred != Wq)).mean()), "abstained": float((pred < 0).mean()),
                      "checkpoints_to_90": reach90[i]})
    unchanged = all(np.array_equal(j.J.theta, snap) for j, snap in archive)
    return {"seed": seed, "law": use_law, "final": final, "checkpoints": len(log), "max_living": max_living,
            "acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN": acts_count.tolist(), "retired": len(archive),
            "archive_bit_for_bit": unchanged, "spawns_without_novel": spawns_without_novel,
            "dissolved_while_used": used_dissolved, "seconds": time.time() - t0, "log": log}


if __name__ == "__main__":
    t_all = time.time()
    res = []
    for seed in SEEDS:
        for law in (True, False):
            r = run(seed, law)
            res.append(r)
            json.dump(res, open("lifetime_results.json" if BODY == 1 else f"lifetime_results_v{BODY}.json", "w"), indent=1)
            fin = r["final"]
            learned = [f for f in fin if not f["noise"] and f["right"] >= 0.9]
            print(f"seed {seed} {'LIFETIME LAW' if law else 'no law      '}: skills >= 90%: {len(learned)} of 12 | right per skill "
                  f"{[round(100 * f['right']) for f in fin]} | checkpoints to 90% {[f['checkpoints_to_90'] for f in fin]} | "
                  f"retired {r['retired']} acts {r['acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN']} max living {r['max_living']} "
                  f"archive bit for bit {r['archive_bit_for_bit']} wrong max {100 * max(f['wrong'] for f in fin):.1f}% {r['seconds']:.0f}s", flush=True)
    print(f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.0f} MB, total {time.time() - t_all:.0f}s")
