"""The Blind Sandbox Grid, small, on the VARIANT jar (the main jar + RELABEL; BIND acts on relate-law
links, which this test does not use).   SEED=0 python3 variant_jar/sandbox_variant.py   (SMOKE=1: short days)
Same world, stream, acting and KEEP WHAT WORKED as the main jar (sandbox_test.py); the only difference:
every taught move (sensor reading -> action) first goes through the relabel law for the winning cell,
then the concept law, exactly as in relabel_test.py (v1) and relabel2_test.py (v2), with the taught
moves as the examples and WINDOW = 50 taught moves. Predictions: variant_jar/predictions/PREDICTIONS_sandbox_variant.md.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # the main jar's modules
os.chdir(sys.path[0])                                                             # and its data

import json
import time
from collections import deque

import torch

import sandbox_test as sb
import variant_laws as le

WINDOW = 50


class RelabelJar(sb.Jar):
    def __init__(self, rng):
        super().__init__(rng)
        self.t, self.hist, self.relabels, self.reverts = 0, {}, 0, 0
        self.last = torch.full((sb.CAP,), -10 ** 9)
        self.prev = torch.full((sb.CAP,), -1)
        self.since, self.record = {}, []

    def teach(self, x, y):
        pool, t = self.pool, self.t
        self.t += 1
        w, _ = self.winner(x)
        if w >= 0:
            self.relabel(w, int(pool.label[w]), y, t)
        pool.present(x, y)                                     # then the concept law


class RelabelV1(RelabelJar):
    name = "variant_relabel_v1"

    def relabel(self, w, lab, y, t):
        self.record = [r for r in self.record if r[0] >= t - WINDOW]
        wrong = lab != y
        h = self.hist.setdefault(w, deque(maxlen=4))
        h.append(y if wrong else None)
        evidence = wrong and sum(1 for v in h if v == y) >= 3          # 3 of the last 4 wins wrong, toward the same label
        neigh = wrong and any(old == lab and new == y and float(self.pool.U[c] @ self.pool.U[w]) >= sb.RHO
                              for (_, c, old, new) in self.record if c != w)
        prot = bool(self.pool.frozen[w])
        cool = (t - int(self.last[w])) <= WINDOW
        bits = 1 | (1 << 1) | (1 << 2) | (int(wrong) << 3) | (int(evidence) << 4) | (int(neigh) << 5) \
            | (int(prot) << 6) | (int(cool) << 7)
        if int(le.RLB[bits]) == le.RELABEL:
            self.record.append((t, w, lab, y))
            self.pool.label[w] = y
            self.hist[w] = deque(maxlen=4)
            self.last[w] = t
            self.relabels += 1

    def stats(self):
        return {**super().stats(), "relabels": self.relabels}


class RelabelV2(RelabelJar):
    name = "variant_relabel_v2"

    def relabel(self, w, lab, y, t):
        pool, rec = self.pool, [r for r in self.record if r[0] >= t - WINDOW]
        self.record = rec
        wrong = lab != y
        h = self.hist.setdefault(w, deque(maxlen=4))
        h.append(y if wrong else None)
        recent = (t - int(self.last[w])) <= WINDOW
        if recent:
            sc = self.since.setdefault(w, [0, 0])
            if y == lab:
                sc[0] += 1
            elif y == int(self.prev[w]):
                sc[1] += 1
            if sc[0] >= 2:
                for r in rec:
                    if r[1] == w and r[3] == lab:
                        r[4] = True
        sc = self.since.get(w, [0, 0])
        undone = recent and sc[1] >= 2 and sc[0] == 0
        evidence = wrong and sum(1 for v in h if v == y) >= 3
        conf_nb = wrong and any(r[4] and r[2] == lab and r[3] == y and r[1] != w and float(pool.U[r[1]] @ pool.U[w]) >= sb.RHO
                                for r in rec)
        regime = wrong and sum(1 for r in rec if r[4] and r[2] == lab and r[3] == y) >= 3
        prot = bool(pool.frozen[w])
        bits = 1 | (int(wrong) << 1) | (int(evidence) << 2) | (int(conf_nb) << 3) | (int(regime) << 4) \
            | (int(prot) << 5) | (int(recent) << 6) | (int(undone) << 7)
        act = int(le.RLB2[bits])
        if act == le.R2_RELABEL:
            self.prev[w] = lab
            pool.label[w] = y
            self.hist[w] = deque(maxlen=4)
            self.record.append([t, w, lab, y, False])
            self.last[w] = t
            self.since[w] = [0, 0]
            self.relabels += 1
        elif act == le.R2_REVERT:
            pool.label[w] = self.prev[w]
            self.record = [r for r in self.record if r[1] != w]
            self.last[w] = -10 ** 9
            self.since[w] = [0, 0]
            self.reverts += 1

    def stats(self):
        return {**super().stats(), "relabels": self.relabels, "reverts": self.reverts}


if __name__ == "__main__":
    t0 = time.time()
    phases = open(os.environ["PHASES"], "a") if os.environ.get("PHASES") else None
    res = {"seed": sb.SEED, "day_steps": sb.DAY}
    for make in (RelabelV1, RelabelV2):
        res[make.name] = sb.run(make, phases)
        print(f"[sandbox variant s{sb.SEED}] {make.name}: {json.dumps(res[make.name])}  ({time.time() - t0:.0f}s)", flush=True)
    if not sb.SMOKE and not phases:
        json.dump(res, open(f"variant_jar/results/sandbox_variant_results_s{sb.SEED}.json", "w"), indent=1)
    print(f"[sandbox variant s{sb.SEED}] done  ({time.time() - t0:.0f}s)", flush=True)
