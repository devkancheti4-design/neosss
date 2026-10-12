"""SMALL ARITHMETIC TESTS of the jar (predictions: PREDICTIONS_arith.md).   python3 arith_test.py
The user: "running out of memory, so run small tests that have concrete arithmetic". Every answer is exact.
Numbers 0..199 and the operators + and x are RANDOM unit vectors (64-d): no structure is given away.
THE JAR (no gradients), with its verified laws (ports unchanged):
  concept law  every number, and every question key (a, op, b) = unit(concat(a, op, b)), gets its own concept cell
               (rho 0.9, no teacher); a question is answered only through a key cell that RESONATES
  relate law   links between cells (8 slots each, "own" fade 50): a fact is one window [key, answer] or [n, n+1]
  routing law  at the end of a skill, every link that answers its fact is CLAIMed (CONSOLIDATE, CELL = linked,
               HELPS_NOW = it recalls its fact) and becomes PROTECTED
THE RIVAL: a backprop MLP (input -> 128 ReLU -> 200 classes, Adam 0.01, full batch) trained until it gets every
fact right (at most 3,000 epochs); multiply-adds = 3 x forward per fact per epoch.
  T1 MEMORIZE   the 100 facts a + b (a, b = 0..9), each shown ONCE; recall all 100
  T2 CHAIN      only n -> n + 1 (n = 0..98), each shown ONCE; then a + k for every a + k <= 99, k = 1..9, by following
                k links (the MLP is iterated k times on its own answers); none of these sums is ever shown
  T3 NEVER FORGET  after T1, learn the 100 facts a x b; re-test a + b
  T4 ABSTAIN    a + b with a or b in 10..19 (never seen): the jar should say nothing; and a + k past 99 by chaining
  T5 COST       training multiply-adds, wall seconds, bytes of what was learned
Seeds 0-4. Writes arith_results.json.
"""
import json
import time

import numpy as np
import torch
import torch.nn.functional as F

import concept_jar as cj
import relate_jar as rj
from routed import routing_act

torch.set_num_threads(1)
DIM, NUM, FADE = 64, 200, 50
TUNE, KEEP, CLAIM, FREE = 0, 1, 2, 3


def unit(x):
    return x / x.norm(dim=-1, keepdim=True)


class Jar:
    """Concept cells for numbers and question keys, links between them, routing for finished skills."""

    def __init__(self, V, ops):
        self.V, self.ops = V, ops
        self.nums = cj.ConceptPool(NUM + 10, DIM, 0.9)
        self.keys = cj.ConceptPool(1000, 3 * DIM, 0.9)
        self.macs = 0
        for v in V:
            self.present(self.nums, v)
        self.num_cell = (V @ self.nums.U[: int(self.nums.com.sum())].T).argmax(1)
        assert len(set(self.num_cell.tolist())) == NUM
        self.links = rj.Links(NUM + 10 + 1000, fade=FADE, fade_mode="own")
        self.route_acts = [0] * 4

    def present(self, pool, x):
        self.macs += int(pool.com.sum()) * x.numel()                     # the resonance of every committed cell
        before = int(pool.acts[cj.LEARN]) + int(pool.acts[cj.RECRUIT])
        pool.present(x)
        self.macs += 2 * x.numel() * (int(pool.acts[cj.LEARN]) + int(pool.acts[cj.RECRUIT]) - before)

    def key_vec(self, a, op, b):
        return unit(torch.cat([self.V[a], self.ops[op], self.V[b]]))

    def key_cell(self, x, learn):
        """The key cell for question x: learn=True presents it (concept law); False only looks (resonance)."""
        if learn:
            self.present(self.keys, x)
        com = self.keys.com.nonzero().flatten()
        if len(com) == 0:
            return -1
        s = self.keys.U[com] @ x
        self.macs += len(com) * x.numel()
        w = int(s.argmax())
        return int(com[w]) if float(s[w]) >= self.keys.rho else -1          # no resonance: the jar abstains

    def node(self, kind, i):
        return i if kind == "num" else NUM + 10 + i

    def learn_fact(self, a, op, b, ans):
        k = self.key_cell(self.key_vec(a, op, b), True)
        self.links.window([self.node("key", k), self.node("num", int(self.num_cell[ans]))])

    def answer(self, a, op, b):
        k = self.key_cell(self.key_vec(a, op, b), False)
        if k < 0:
            return None
        t = self.links.follow(self.node("key", k))
        return self.cell_number(t)

    def cell_number(self, node):
        if node < 0 or node >= NUM + 10:
            return None
        hit = (self.num_cell == node).nonzero().flatten()
        return int(hit[0]) if len(hit) else None

    def learn_successor(self, n):
        self.links.window([int(self.num_cell[n]), int(self.num_cell[n + 1])])

    def chain(self, a, k):
        node = int(self.num_cell[a])
        for _ in range(k):
            node = self.links.follow(node)
            if node < 0:
                return None                                             # no link: the jar abstains
        return self.cell_number(node)

    def route(self, facts):
        """THE ROUTING LAW at the end of a skill, for every linked slot."""
        good = set()
        for a, op, b, ans in facts:
            k = self.key_cell(self.key_vec(a, op, b), False)
            if k >= 0:
                node = self.node("key", k)
                for s in range(self.links.tgt.shape[1]):
                    if int(self.links.tgt[node, s]) == int(self.num_cell[ans]):
                        good.add((node, s))
        L = self.links
        for i in range(L.tgt.shape[0]):
            for s in range(L.tgt.shape[1]):
                if int(L.tgt[i, s]) < 0:
                    continue
                owned = bool(L.protect[i, s])
                bits = int(owned) | (1 << 1) | (int((i, s) in good) << 2) | (1 << 4) | (int(owned) << 7)
                a = routing_act(bits)
                self.route_acts[a] += 1
                if a == CLAIM:
                    L.protect[i, s] = True

    def bytes(self):
        n_nums, n_keys = int(self.nums.com.sum()), int(self.keys.com.sum())
        links = int((self.links.tgt >= 0).sum())
        return 4 * (n_nums * DIM + n_keys * 3 * DIM) + links * (4 + 4)


class MLP:
    def __init__(self, din, seed):
        torch.manual_seed(seed)
        self.net = torch.nn.Sequential(torch.nn.Linear(din, 128), torch.nn.ReLU(), torch.nn.Linear(128, NUM))
        self.opt = torch.optim.Adam(self.net.parameters(), lr=0.01)
        self.fwd = din * 128 + 128 * NUM
        self.macs = 0

    def fit(self, X, y, max_epochs=3000):
        for ep in range(1, max_epochs + 1):
            loss = F.cross_entropy(self.net(X), y)
            self.opt.zero_grad()
            loss.backward()
            self.opt.step()
            self.macs += 3 * self.fwd * len(X)
            if ep % 5 == 0 and bool((self.predict(X) == y).all()):
                return ep
        return max_epochs

    @torch.no_grad()
    def predict(self, X):
        return self.net(X).argmax(1)


def run(seed):
    g = torch.Generator().manual_seed(seed)
    V = unit(torch.randn(NUM, DIM, generator=g))
    ops = {"+": unit(torch.randn(DIM, generator=g)), "x": unit(torch.randn(DIM, generator=g))}
    rng = np.random.default_rng(seed)
    add = [(a, "+", b, a + b) for a in range(10) for b in range(10)]
    mul = [(a, "x", b, a * b) for a in range(10) for b in range(10)]
    unseen = [(a, "+", b, a + b) for a in range(10, 20) for b in range(10)] + [(a, "+", b, a + b) for a in range(10) for b in range(10, 20)]
    chains = [(a, k) for a in range(100) for k in range(1, 10) if a + k <= 99]
    past = [(a, k) for a in range(91, 100) for k in range(1, 10) if a + k > 99]
    res = {"seed": seed}

    # ---------------- the jar ----------------
    t0 = time.perf_counter()
    J = Jar(V, ops)
    base_macs = J.macs
    for i in rng.permutation(len(add)):
        J.learn_fact(*add[i])
    t1_macs = J.macs - base_macs
    t1 = np.mean([J.answer(a, op, b) == ans for a, op, b, ans in add])
    J.route(add)
    for i in rng.permutation(len(mul)):
        J.learn_fact(*mul[i])
    t3_add = np.mean([J.answer(a, op, b) == ans for a, op, b, ans in add])
    t3_mul = np.mean([J.answer(a, op, b) == ans for a, op, b, ans in mul])
    ans4 = [J.answer(a, op, b) for a, op, b, ans in unseen]
    t4 = {"abstained": float(np.mean([x is None for x in ans4])),
          "wrong": float(np.mean([x is not None and x != t[3] for x, t in zip(ans4, unseen)]))}
    J2 = Jar(V, ops)
    m0 = J2.macs
    for n in rng.permutation(99):
        J2.learn_successor(int(n))
    t2_macs = J2.macs - m0
    t2 = np.mean([J2.chain(a, k) == a + k for a, k in chains])
    past_ans = [J2.chain(a, k) for a, k in past]
    jar_wall = time.perf_counter() - t0
    res["jar"] = {"T1_add_recall": float(t1), "T1_train_macs": t1_macs, "T2_chain_accuracy": float(t2), "T2_train_macs": t2_macs,
                  "T3_add_after_mul": float(t3_add), "T3_mul": float(t3_mul), "T4_unseen_add": t4,
                  "T4_chain_past_99": {"abstained": float(np.mean([x is None for x in past_ans])),
                                       "wrong": float(np.mean([x is not None for x in past_ans]))},
                  "routing_acts_TUNE_KEEP_CLAIM_FREE": J.route_acts, "relate_acts": J.links.acts.tolist(),
                  "presentations_per_fact": 1, "bytes_learned": J.bytes(), "wall_s_all_tests": jar_wall}

    # ---------------- the backprop MLP ----------------
    t0 = time.perf_counter()
    X = torch.stack([J.key_vec(a, op, b) for a, op, b, _ in add]); y = torch.tensor([t[3] for t in add])
    M = MLP(3 * DIM, seed)
    ep1 = M.fit(X, y)
    m1 = M.macs
    r1 = float((M.predict(X) == y).float().mean())
    Xm = torch.stack([J.key_vec(a, op, b) for a, op, b, _ in mul]); ym = torch.tensor([t[3] for t in mul])
    ep3 = M.fit(Xm, ym)
    r3_add = float((M.predict(X) == y).float().mean())
    r3_mul = float((M.predict(Xm) == ym).float().mean())
    Xu = torch.stack([J.key_vec(a, op, b) for a, op, b, _ in unseen]); yu = torch.tensor([t[3] for t in unseen])
    r4_right = float((M.predict(Xu) == yu).float().mean())
    S = MLP(DIM, seed)
    Xs, ys = V[:99], torch.arange(1, 100)
    ep2 = S.fit(Xs, ys)
    def mchain(a, k):
        v = V[a][None]
        for _ in range(k):
            v = V[S.predict(v)]
        return int((v @ V.T).argmax())
    r2 = float(np.mean([mchain(a, k) == a + k for a, k in chains]))
    res["mlp"] = {"T1_add_recall": r1, "T1_epochs": ep1, "T1_train_macs": m1, "T2_chain_accuracy": r2, "T2_epochs": ep2,
                  "T2_train_macs": S.macs, "T3_add_after_mul": r3_add, "T3_mul": r3_mul, "T3_mul_epochs": ep3,
                  "T4_unseen_add": {"abstained": 0.0, "right": r4_right, "wrong": 1 - r4_right},
                  "T4_chain_past_99": {"abstained": 0.0, "wrong": 1.0},
                  "bytes_learned": 4 * sum(p.numel() for p in M.net.parameters()), "wall_s_all_tests": time.perf_counter() - t0}
    return res


if __name__ == "__main__":
    t0 = time.time()
    runs = [run(s) for s in range(5)]
    json.dump({"runs": runs}, open("arith_results.json", "w"), indent=1)
    keys = ["T1_add_recall", "T2_chain_accuracy", "T3_add_after_mul", "T3_mul"]
    for who in ("jar", "mlp"):
        print(f"\n{who}")
        for k in keys:
            print(f"  {k:20s} " + " ".join(f"{100 * r[who][k]:6.1f}%" for r in runs))
        for k in ("T4_unseen_add", "T4_chain_past_99"):
            print(f"  {k:20s} " + " ".join(f"abst {100 * r[who][k]['abstained']:5.1f}% wrong {100 * r[who][k]['wrong']:5.1f}%" for r in runs[:2]) + " ...")
        print(f"  T1 train MACs {np.mean([r[who]['T1_train_macs'] for r in runs]):.3g}  T2 train MACs {np.mean([r[who]['T2_train_macs'] for r in runs]):.3g}"
              f"  bytes {np.mean([r[who]['bytes_learned'] for r in runs]):.0f}  wall {np.mean([r[who]['wall_s_all_tests'] for r in runs]):.2f}s")
        if who == "mlp":
            print(f"  epochs to 100%: T1 {[r['mlp']['T1_epochs'] for r in runs]}  T2 {[r['mlp']['T2_epochs'] for r in runs]}  T3 x {[r['mlp']['T3_mul_epochs'] for r in runs]}")
    print(f"\nroutes (seed 0) {runs[0]['jar']['routing_acts_TUNE_KEEP_CLAIM_FREE']}  relate {runs[0]['jar']['relate_acts']}  total {time.time() - t0:.0f}s")
