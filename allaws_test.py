"""ALL THE LAWS TOGETHER, no recursion (predictions: PREDICTIONS_allaws.md).   python3 allaws_test.py
The user: "no recursion; try with all laws, combination and lifetime, each cell relating, learning".
The jar: THE LIFETIME LAW over K = 6 small-jar slots (body v4: spawn on one group of related unexplained facts, adopt new
symbols, USED counts a jar that still answers its own facts, retire / dissolve / spawn as the law decides); inside every
small jar, THE STRUCTURE LAW v3 (symbol cells learn positions) and THE COMBINATION LAW (fact cells relate pairs of facts and
derive shorter ones; contradictions flagged), i.e. combination_jar.RelJar; THE ROUTING LAW protects a retired jar's cells.
Every cell relates and learns at its own level: symbols through the facts they share, facts through combination, jars
through birth, retirement and death.
The stream: 12 MIXED skills on their own fresh symbols, in order, in batches of 500 facts, through 6 slots:
  mod 97 | parity 10 | mod 89 | parity 12 | digit sum mod 10 of 4 digits | mod 83 | NOISE (12-bit strings, random answers) |
  parity 14 | mod 79 | digit sum mod 10 of 5 digits | parity 11 | mod 73
  data: mod p 30 p facts; parity 50 n strings; digit sums 2,000 / 2,500 numbers; held-out up to 2,000 unseen facts each.
Arms: A all laws; B no combination (small jars = the structure law v3 alone); C no lifetime (the same combining jars, built
when a slot is free and kept forever). FRESH seeds 110-112. 300 rounds per batch, up to 30 empty checkpoints at the end.
Writes allaws_results.json."""
import json
import resource
import time

import numpy as np

import structure3_test as s3
from combination_jar import RelJar
from lifetime_law import DISSOLVE, KEEP, RETIRE, SPAWN, TABLE as LT
from routed import routing_act

K, F_NOVEL, BATCH, ROUNDS, EXTRA = 6, 50, 500, 300, 30
SEEDS = (110, 111, 112)
PLAN = [("mod", 97), ("parity", 10), ("mod", 89), ("parity", 12), ("digits", 4), ("mod", 83), ("noise", 12),
        ("parity", 14), ("mod", 79), ("digits", 5), ("parity", 11), ("mod", 73)]


def make_skills(seed):
    rng = np.random.default_rng(seed)
    out, off = [], 0
    for kind, n in PLAN:
        if kind == "mod":
            p = n
            n_tr, n_te = 30 * p, min(2000, p * p - 30 * p)
            codes = rng.choice(p * p, n_tr + n_te, replace=False)
            a, b = codes // p, codes % p
            P, W, S, wholes = np.stack([a, b], 1), (a + b) % p, p, np.arange(p)
        elif kind in ("parity", "noise"):
            n_tr = 50 * n
            n_te = min(2000, 2 ** n - n_tr)
            codes = rng.choice(2 ** n, n_tr + n_te, replace=False)
            X = ((codes[:, None] >> np.arange(n)) & 1)
            P = 2 * np.arange(n)[None, :] + X
            W = 2 * n + (rng.integers(0, 2, len(X)) if kind == "noise" else X.sum(1) % 2)
            S, wholes = 2 * n + 2, np.array([2 * n, 2 * n + 1])
        else:
            n_tr, n_te = (2000 if n == 4 else 2500), 2000
            X = rng.integers(0, 10, (n_tr + n_te, n))
            P, W, S, wholes = 10 * np.arange(n)[None, :] + X, 10 * n + X.sum(1) % 10, 10 * n + 10, 10 * n + np.arange(10)
        out.append({"kind": kind, "n": n, "P": P + off, "W": W + off, "wholes": wholes + off, "n_tr": n_tr, "off": off})
        off += S
    return out, off


class SmallJar:
    def __init__(self, facts, engine, seed, born):
        self.engine = engine
        self.sym = np.unique(np.concatenate([np.concatenate([f[0], [f[1]]]) for f in facts]))
        if engine in ("rel2", "rel3", "rel4", "rel4c"):  # combination v2, DERIVATION LAW v1 / v2 / v2 corrected; two TWINS
            lv = {"rel2": 2, "rel3": 3, "rel4": 4, "rel4c": 4}[engine]
            self.Js = [RelJar(len(self.sym), 16, seed, law_version=lv), RelJar(len(self.sym), 16, seed + 7919, law_version=lv)]
            if engine == "rel4c":
                for J in self.Js:
                    J.reduced_len, J.stop_when_locked = "median", True
        else:
            self.Js = [RelJar(len(self.sym), 16, seed) if engine == "rel" else s3.Jar(len(self.sym), 16, seed)]
        self.J = self.Js[0]
        self.width = len(facts[0][0])
        self.P = np.zeros((0, self.width), int); self.W = np.zeros(0, int)
        self.wholes = set()
        self.born, self.res_prev = born, None
        self.add(facts)

    def local(self, x):
        return np.searchsorted(self.sym, x)

    def add(self, facts):
        facts = [f for f in facts if len(f[0]) == self.width]
        if not facts:
            return
        self.P = np.concatenate([self.P, self.local(np.array([f[0] for f in facts]))])
        self.W = np.concatenate([self.W, self.local(np.array([f[1] for f in facts]))])
        self.wholes |= {int(f[1]) for f in facts}

    def adopt(self, new):
        new = np.setdiff1d(np.unique(new), self.sym)
        if not len(new):
            return
        P_g, W_g = self.sym[self.P], self.sym[self.W]
        self.sym = np.concatenate([self.sym, new])
        order = np.argsort(self.sym, kind="stable")
        grow = lambda a, fill: np.concatenate([a, np.full((len(new),) + a.shape[1:], fill, dtype=a.dtype)])
        for J in self.Js:
            J.theta = np.concatenate([J.theta, J.rng.uniform(0, 2 * np.pi, (len(new), J.m)).astype(np.float32)])[order]
            J.locked, J.protected = grow(J.locked, False)[order], grow(J.protected, False)[order]
            J.reseeds, J.reopens = grow(J.reseeds, 0)[order], grow(J.reopens, 0)[order]
            J.S = len(order)
            if hasattr(J, "clear_derived"):
                J.clear_derived()
        self.sym = self.sym[order]
        self.P = np.zeros((0, self.width), int); self.W = np.zeros(0, int)
        self.add([(p, w) for p, w in zip(P_g, W_g)])

    def consolidate(self):
        if len(self.W):
            for J in self.Js:
                J.consolidate(self.P, self.W, max_rounds=ROUNDS)

    def residual(self):
        th = self.J.theta
        return float((1 - np.cos(th[self.P].sum(1) - th[self.W]).mean(1)).mean()) if len(self.W) else 1.0

    def settled(self):
        occ = np.bincount(np.concatenate([self.P.ravel(), self.W]), minlength=len(self.sym))
        act = occ >= 2
        return bool(act.any() and all(J.locked[act].all() for J in self.Js))

    def answer(self, P):
        if P.shape[1] != self.width:
            return np.full(len(P), -1)
        loc = np.minimum(self.local(P), len(self.sym) - 1)
        mine = (self.sym[loc] == P).all(1)
        out = np.full(len(P), -1)
        if mine.any():
            wl = self.local(np.array(sorted(self.wholes)))
            preds = [J.answer(loc[mine], wl) for J in self.Js]
            pred = preds[0]
            for q in preds[1:]:                     # the twin guard: answer only where every twin gives the same whole
                pred = np.where(pred == q, pred, -1)
            out[mine] = np.where(pred >= 0, self.sym[np.maximum(pred, 0)], -1)
        return out


def largest_group(facts):
    syms = sorted({int(s) for f in facts for s in list(f[0]) + [f[1]]})
    idx = {s: i for i, s in enumerate(syms)}
    parent = list(range(len(syms)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for parts, w in facts:
        r0 = find(idx[int(w)])
        for a in parts:
            parent[find(idx[int(a)])] = r0
    roots = [find(idx[int(f[1])]) for f in facts]
    vals, counts = np.unique(roots, return_counts=True)
    top = vals[np.argmax(counts)]
    return [i for i, r in enumerate(roots) if r == top]


def run(seed, engine, use_law):
    sk, n_sym = make_skills(seed)
    stream = [(sk_i["P"][j], int(sk_i["W"][j])) for sk_i in sk for j in range(sk_i["n_tr"])]
    batches = [stream[i:i + BATCH] for i in range(0, len(stream), BATCH)]
    slots, archive = [None] * K, []
    owner = np.full(n_sym, -1)
    pool = []
    acts_count = np.zeros(5, int)
    max_living, used_dissolved = 0, 0
    t0 = time.time()
    for b in range(len(batches) + EXTRA):
        batch = batches[b] if b < len(batches) else []
        if b >= len(batches) and all(s is None for s in slots) and not pool:
            break
        window = {k: [] for k in range(K)}
        for parts, w in batch:
            syms = np.concatenate([parts, [w]])
            o = set(owner[syms].tolist())
            known = o - {-1}
            if len(known) == 1 and next(iter(known)) < 100 and -1 in o:
                k = next(iter(known))
                slots[k].adopt(syms[owner[syms] == -1]); owner[syms] = k
                o = {k}
            if len(o) == 1 and -1 not in o:
                k = o.pop()
                if k < 100:
                    slots[k].add([(parts, w)]); window[k].append((parts, w))
            elif not known:
                pool.append((parts, w))
        for jar in slots:
            if jar is not None:
                jar.consolidate()
        novel = len(pool) >= F_NOVEL
        empty = [k for k in range(K) if slots[k] is None]
        nextborn = empty[0] if empty else -1
        acts = []
        for k in range(K):
            jar = slots[k]
            alive = jar is not None
            learning = settled = used = False
            if alive:
                res = jar.residual()
                learning = (b - jar.born < 2) or (jar.res_prev is not None and jar.res_prev - res >= 0.01 * max(jar.res_prev, 0.05))
                jar.res_prev = res
                settled = jar.settled()
                if window[k]:
                    Pw = np.array([f[0] for f in window[k]]); Ww = np.array([f[1] for f in window[k]])
                    used = bool((jar.answer(Pw) == Ww).any())
                elif len(jar.W):
                    used = bool((jar.answer(jar.sym[jar.P]) == jar.sym[jar.W]).mean() >= 0.9)
            bits = (1 | (int(alive) << 1) | (int(learning) << 2) | (int(settled) << 3) | (int(used) << 4)
                    | (int(novel) << 5) | (int(k == nextborn) << 6))
            a = LT[bits] if use_law else (SPAWN if (not alive and k == nextborn and novel) else KEEP)
            used_dissolved += int(a == DISSOLVE and used)
            acts.append(a)
        for k, a in enumerate(acts):
            acts_count[a] += 1
            jar = slots[k]
            if a == RETIRE:
                for J in jar.Js:
                    for c in range(len(jar.sym)):
                        bits = int(J.protected[c]) | (int(J.locked[c]) << 1) | (1 << 2) | (1 << 4) | (int(J.protected[c]) << 7)
                        if routing_act(bits) == 2:
                            J.protected[c] = True
                archive.append((jar, [J.theta.copy() for J in jar.Js]))
                owner[jar.sym] = 100 + len(archive) - 1
                slots[k] = None
            elif a == DISSOLVE:
                pool += [(jar.sym[p], int(jar.sym[w])) for p, w in zip(jar.P, jar.W)]
                owner[jar.sym] = -1
                slots[k] = None
            elif a == SPAWN and pool:
                take = largest_group(pool)
                facts = [pool[i] for i in take]
                width = len(facts[0][0])
                facts = [f for f in facts if len(f[0]) == width]
                jar = SmallJar(facts, engine, seed * 1000 + b, b)
                owner[jar.sym] = k
                slots[k] = jar
                taken = set(take)
                pool = [f for i, f in enumerate(pool) if i not in taken]
        max_living = max(max_living, sum(s is not None for s in slots))
    final = []
    for s in sk:
        Pq, Wq = s["P"][s["n_tr"]:], s["W"][s["n_tr"]:]
        o0 = owner[Pq[:, 0]]
        same = (owner[Pq] == o0[:, None]).all(1) & (owner[Wq] == o0) & (o0 >= 0)
        pred = np.full(len(Wq), -1)
        for o in np.unique(o0[same]):
            jar = slots[o] if o < 100 else archive[o - 100][0]
            if jar is not None:
                q = np.flatnonzero(same & (o0 == o))
                pred[q] = jar.answer(Pq[q])
        final.append({"skill": f"{s['kind']} {s['n']}", "right": float((pred == Wq).mean()),
                      "wrong": float(((pred >= 0) & (pred != Wq)).mean()), "abstained": float((pred < 0).mean())})
    return {"seed": seed, "engine": engine, "law": use_law, "final": final, "acts_FOLLOW_KEEP_RETIRE_DISSOLVE_SPAWN": acts_count.tolist(),
            "retired": len(archive), "archive_bit_for_bit": all(all(np.array_equal(J.theta, sn) for J, sn in zip(j.Js, snap)) for j, snap in archive),
            "max_living": max_living, "dissolved_while_used": used_dissolved, "seconds": time.time() - t0}


if __name__ == "__main__":
    t_all = time.time()
    res = []
    arms = [("A all laws", "rel", True), ("B no combination", "v3", True), ("C no lifetime", "rel", False)]
    for seed in SEEDS:
        for name, engine, law in arms:
            r = run(seed, engine, law)
            r["arm"] = name
            res.append(r)
            json.dump(res, open("allaws_results.json", "w"), indent=1)
            real = [f for f in r["final"] if not f["skill"].startswith("noise")]
            print(f"seed {seed} {name:17s}: skills >= 90%: {sum(f['right'] >= 0.9 for f in real)} of 11 | "
                  + " ".join(f"{f['skill']}:{round(100 * f['right'])}" for f in r["final"])
                  + f" | wrong max {100 * max(f['wrong'] for f in r['final']):.1f}% retired {r['retired']} bit-for-bit {r['archive_bit_for_bit']} "
                  f"max living {r['max_living']} {r['seconds']:.0f}s", flush=True)
    print(f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.0f} MB, total {time.time() - t_all:.0f}s")
