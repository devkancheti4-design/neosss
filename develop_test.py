"""Development law tests H1-H5 (targets: prompts/development_law_prompt.md; protocol and predictions:
PREDICTIONS_develop.md).   python3 develop_test.py mnist|cifar10 [workers]
"""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch

import bench_real as br
import concept_jar as cj
import develop_jar as dj

K1 = K2 = 128
PASSES, EXTRA = 20, 5
SHOTS, PRACTICE, DRAWS = (1, 5, 10, 50), (100, 101, 102), range(10)
RHOS_FEW, PASSES_FEW = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01), (1, 3)
RHOS_FULL, PASSES_FULL = (0.5, 0.6, 0.7, 0.8, 0.9), (1, 2, 3)


def train_pool(F, y, idx, rho, ps, seed, cap=2000):
    pool = cj.ConceptPool(cap, F.shape[1], rho)
    g = torch.Generator().manual_seed(seed)
    for _ in range(ps):
        for i in torch.as_tensor(idx)[torch.randperm(len(idx), generator=g)].tolist():
            pool.present(F[i], int(y[i]))
    return pool


def grid_job(args):
    path, rho, ps = args
    torch.set_num_threads(1)
    d = torch.load(path)
    pool = train_pool(d["Rtr"], d["ytr"], np.arange(len(d["ytr"])), rho, ps, 0)
    acc = lambda F, y: (pool.predict(F) == y).float().mean().item()
    return rho, ps, acc(d["Rva"], d["yva"]), acc(d["Rte"], d["yte"]), int(pool.com.sum())


if __name__ == "__main__":
    DATA = sys.argv[1]
    TENURE = os.environ.get("TENURE") == "1"
    SEED = int(os.environ.get("SEED", 0))
    STALL, FREEZE = os.environ.get("STALL", "fit"), os.environ.get("FREEZE") == "1"
    REOPEN = os.environ.get("REOPEN") == "1"
    TAG = ((f"_tenure_s{SEED}" if TENURE else (f"_s{SEED}" if SEED else "")) + ("_fix" if (STALL == "stat" or FREEZE) else "")
           + ("_reopen" if REOPEN else "") + ("_hybrid" if (FREEZE and not TENURE) else ""))
    WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    torch.set_num_threads(2)
    t0 = time.time()
    log = lambda s: print(f"[develop {DATA}] {s}  ({time.time() - t0:.0f}s)", flush=True)
    out = {"data": DATA}
    shape = (3, 32, 32) if DATA == "cifar10" else (1, 28, 28)
    P = 5 if DATA == "cifar10" else 7
    (Xtr, ytr), (Xva, yva), (Xte, yte) = [(X.cpu().float().reshape(len(X), *shape), y.cpu()) for X, y in (__import__("fashion_data").load() if DATA == "fashion" else br.load(DATA))]
    if os.environ.get("SMOKE"):                       # tiny run to catch bugs, not a result
        PASSES, EXTRA = 2, 1
        Xtr, ytr, Xva, yva, Xte, yte = Xtr[:3000], ytr[:3000], Xva[:500], yva[:500], Xte[:500], yte[:500]
        SHOTS, RHOS_FULL, PASSES_FULL = (10,), (0.6,), (1,)
    g = torch.Generator().manual_seed(SEED)
    _, nsample = dj.patches(Xtr[torch.randperm(len(Xtr), generator=g)[:2000]], P)
    THR = 0.1 * float(nsample.mean())

    # layer 1 born as random valid patches
    born = []
    while len(born) < K1:
        i = int(torch.randint(len(Xtr), (1,), generator=g))
        Pt, n = dj.patches(Xtr[i:i + 1], P)
        ok = (n[0] >= THR).nonzero().flatten()
        if len(ok):
            born.append(Pt[0, int(ok[torch.randint(len(ok), (1,), generator=g)])])
    L1 = dj.DevLayer(torch.stack(born), tenure=TENURE, stall=STALL, freeze=FREEZE, reopen=REOPEN)
    L2 = None
    concept_P = None                                    # committed concept prototypes, once they exist

    def dep1():
        d = torch.zeros(K1, dtype=torch.bool)
        if L2 is not None and bool(L2.locked.any()):
            w = L2.W[L2.locked].abs().reshape(-1, K1, 4).amax(dim=(0, 2))
            d |= w > 0.05
        if concept_P is not None:
            d |= concept_P[:, : 4 * K1].abs().reshape(-1, K1, 4).amax(dim=(0, 2)) > 1e-6
        return d

    def dep2():
        if concept_P is None:
            return torch.zeros(K2, dtype=torch.bool)
        return concept_P[:, 4 * K1:].abs().amax(0) > 1e-6

    ready_pass = None
    early_l2 = 0

    def run_pass(seed):
        global L2, ready_pass
        rng = torch.Generator().manual_seed(seed)
        for i in torch.randperm(len(Xtr), generator=rng).tolist():
            img = Xtr[i:i + 1]
            Pt, n = dj.patches(img, P)
            ok = (n[0] >= THR).nonzero().flatten()
            for j in ok[torch.randperm(len(ok), generator=rng)[:4]].tolist():
                L1.present(Pt[0, j], True, dep1)
            ready = float((L1.locked | L1.waiting).float().mean()) >= 0.95     # stable: locked or frozen
            if ready:
                pooled = dj.layer1_pooled(L1, img, P, THR)
                Q, qn = dj.layer2_inputs(pooled)
                if L2 is None:                          # layer 2 is born when it becomes READY
                    bornq = []
                    for k in torch.randint(len(Xtr), (K2,), generator=rng).tolist():
                        q, nn_ = dj.layer2_inputs(dj.layer1_pooled(L1, Xtr[k:k + 1], P, THR))
                        bornq.append(q[0, int(torch.randint(9, (1,), generator=rng))])
                    L2 = dj.DevLayer(torch.stack(bornq), tenure=TENURE, stall=STALL, freeze=FREEZE, reopen=REOPEN)
                    ready_pass = seed
                for j in torch.randperm(9, generator=rng)[:2].tolist():
                    if float(qn[0, j]) > 1e-6:
                        L2.present(Q[0, j], True, dep2)

    passes = []
    for p in range(PASSES):
        run_pass(100 * SEED + p + 1)
        row = {"pass": p + 1, "l1_locked": float(L1.locked.float().mean()), "l1_locked_recycles": L1.locked_recycles,
               "l2_locked_recycles": L2.locked_recycles if L2 is not None else 0,
               "l2_locked": float(L2.locked.float().mean()) if L2 is not None else None,
               "l1_reopen_acts": L1.ro_acts.tolist(), "l2_reopen_acts": L2.ro_acts.tolist() if L2 is not None else None}
        passes.append(row)
        log(f"pass {p + 1}: layer 1 locked {100 * row['l1_locked']:.1f}% (locked-cell recycles so far {L1.locked_recycles}), layer 2 "
            + (f"locked {100 * row['l2_locked']:.1f}%" if L2 is not None else "not ready")
            + (f"; reopen law layer 1 REOPEN {int(L1.ro_acts[1])} RESEED {int(L1.ro_acts[2])}"
               + (f", layer 2 REOPEN {int(L2.ro_acts[1])} RESEED {int(L2.ro_acts[2])}" if L2 is not None else "") if REOPEN else ""))
    out["development"] = passes
    out["layer2_ready_at_pass"] = ready_pass
    out["H4_layer1_95pct_locked"] = passes[-1]["l1_locked"] >= 0.95
    out["H5_used"] = {"layer1": float(L1.used_last.float().mean()),
                      "layer2": float(L2.used_last.float().mean()) if L2 is not None else None}
    out["tenure"] = TENURE
    out["seed"] = SEED
    out["reopen"] = REOPEN
    out["reopen_law"] = {"layer1": {"acts": L1.ro_acts.tolist(), "unlocks": int(L1.reopens.sum()), "cells_spent": int((L1.reopens >= 2).sum()),
                                    "need_windows": L1.need_windows, "reseed_fallback": L1.reseed_fallback},
                         "layer2": ({"acts": L2.ro_acts.tolist(), "unlocks": int(L2.reopens.sum()), "cells_spent": int((L2.reopens >= 2).sum()),
                                     "need_windows": L2.need_windows, "reseed_fallback": L2.reseed_fallback} if L2 is not None else None)}
    out["acts_tenure"] = {"layer1": L1.ten_acts.tolist(), "layer2": L2.ten_acts.tolist() if L2 is not None else None}
    out["acts"] = {"layer1_feature": L1.feat_acts.tolist(), "layer1_develop": L1.dev_acts.tolist(),
                   "layer2_feature": L2.feat_acts.tolist() if L2 is not None else None,
                   "layer2_develop": L2.dev_acts.tolist() if L2 is not None else None}
    log(f"H4 layer 1 >= 95% locked: {out['H4_layer1_95pct_locked']} (layer 2 ready at pass {ready_pass});  "
        f"H5 used: {out['H5_used']}")

    torch.save({"L1": L1, "L2": L2, "THR": THR}, f"develop_state_{DATA}{TAG}.pt")    # survives a session restart
    placeholder = dj.DevLayer(torch.randn(K2, 4 * K1))      # never read: only fills the layer-2 slot when unused

    def reps(X, use_l2):
        L2r = L2 if (use_l2 and L2 is not None) else placeholder
        return torch.cat([dj.represent(L1, L2r, X[i:i + 500], P, THR, use_l2 and L2 is not None) for i in range(0, len(X), 500)])

    use_l2_c = L2 is not None                              # what the concepts will read, fixed now
    Rtr, Rva, Rte = reps(Xtr, use_l2_c), reps(Xva, use_l2_c), reps(Xte, use_l2_c)
    path = f"develop_reps_{DATA}{TAG}.pt"
    torch.save({"Rtr": Rtr, "ytr": ytr, "Rva": Rva, "yva": yva, "Rte": Rte, "yte": yte}, path)
    log(f"representations: {Rtr.shape[1]} numbers per image")

    if DATA in ("mnist", "fashion"):
        def draw(k, seed):
            rng = np.random.default_rng(seed)
            yy = ytr.numpy()
            return np.concatenate([rng.choice(np.flatnonzero(yy == c), k, replace=False) for c in range(10)])
        acc = lambda pool, F, y: (pool.predict(F) == y).float().mean().item()
        few = {}
        for k in SHOTS:
            grid = [(r, ps) for r in RHOS_FEW for ps in PASSES_FEW]
            vals = {c: np.mean([acc(train_pool(Rtr, ytr, draw(k, s), c[0], c[1], s), Rva, yva) for s in PRACTICE]) for c in grid}
            r, ps = max(grid, key=lambda c: vals[c])
            accs = np.array([acc(train_pool(Rtr, ytr, draw(k, s), r, ps, s), Rte, yte) for s in DRAWS])
            few[k] = {"mean": float(accs.mean()), "spread": float(accs.std()), "rho": r, "passes": ps}
            log(f"H2 few-shot k = {k:2d}: {100 * accs.mean():.1f}% +- {100 * accs.std():.1f}")
        out["H2_fewshot"] = few

    with mp.get_context("spawn").Pool(WORKERS) as pool_:
        rows = list(pool_.imap_unordered(grid_job, [(path, r, ps) for r in RHOS_FULL for ps in PASSES_FULL]))
    best = max(rows, key=lambda r: r[2])
    out["full_grid"] = rows
    out["full"] = {"rho": best[0], "passes": best[1], "val": best[2], "test": best[3], "cells": best[4]}
    log(f"{'H2' if DATA == 'mnist' else 'H3'} full data: test {100 * best[3]:.1f}% with {best[4]} concept cells "
        f"(rho {best[0]}, {best[1]} passes)")

    # H1: 5 more passes with concepts reading the features
    cpool = train_pool(Rtr, ytr, np.arange(len(ytr)), best[0], best[1], 0)
    concept_P = cpool.P[cpool.com]
    if FREEZE:
        f1 = L1.freeze_read(dep1())
        f2 = L2.freeze_read(dep2()) if L2 is not None else 0
        log(f"concepts formed: read, unlocked cells frozen (WAIT): layer 1 {f1}, layer 2 {f2}; "
            f"layer 1 locked {100 * float(L1.locked.float().mean()):.1f}%")
    before = (cpool.predict(Rte) == yte).float().mean().item()
    snap1 = (L1.locked.clone(), L1.W.clone(), L1.b.clone())
    snap2 = (L2.locked.clone(), L2.W.clone(), L2.b.clone()) if L2 is not None else None
    dmask1, dmask2 = dep1().clone(), (dep2().clone() if L2 is not None else None)
    for p in range(EXTRA):
        run_pass(1000 + 100 * SEED + p)
    same1 = ((L1.W == snap1[1]).all(1) & (L1.b == snap1[2]))[snap1[0]]
    same2 = ((L2.W == snap2[1]).all(1) & (L2.b == snap2[2]))[snap2[0]] if snap2 is not None else torch.ones(0, dtype=torch.bool)
    Rte2 = reps(Xte, use_l2_c)
    after = (cpool.predict(Rte2) == yte).float().mean().item()
    out["H1"] = {"locked_layer1_unchanged": float(same1.float().mean()) if len(same1) else None,
                 "locked_layer2_unchanged": float(same2.float().mean()) if len(same2) else None,
                 "concept_test_before": before, "concept_test_after": after,
                 "representation_identical": bool(torch.equal(Rte, Rte2))}
    log(f"H1 after {EXTRA} more passes: locked layer-1 cells unchanged {out['H1']['locked_layer1_unchanged']}, "
        f"layer-2 {out['H1']['locked_layer2_unchanged']}; concept test {100 * before:.2f}% -> {100 * after:.2f}%; "
        f"representation identical {out['H1']['representation_identical']}")
    k2a = bool(((L1.W == snap1[1]).all(1) & (L1.b == snap1[2]))[dmask1].all())
    k2b = (bool(((L2.W == snap2[1]).all(1) & (L2.b == snap2[2]))[dmask2].all())
           if (L2 is not None and snap2 is not None) else None)     # layer 2 may be born during the extra passes
    out["K2"] = {"depended_layer1_unchanged": k2a, "depended_layer2_unchanged": k2b,
                 "depended_layer1": int(dmask1.sum()), "depended_layer2": int(dmask2.sum()) if dmask2 is not None else None,
                 "concept_exactly_unchanged": before == after}
    log(f"K2 depended cells unchanged: layer 1 {k2a} ({int(dmask1.sum())} cells), layer 2 {k2b}; concept accuracy "
        f"exactly unchanged: {before == after}")
    json.dump(out, open(f"develop_results_{DATA}{TAG}.json", "w"), indent=1, default=str)
    os.remove(path)
