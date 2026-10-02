"""Online law tests (targets: prompts/online_law_prompt.md; predictions: PREDICTIONS_online.md).
   python3 online_test.py A|B|freshA [workers]      (SEED=0|1; SMOKE=1 for a tiny bug-check run)
A: develop and form concepts on MNIST digits 0-4 (the hybrid), then stream digits 5-9.
B: the hybrid MNIST jar (saved state of section 27), then stream Fashion-MNIST.
freshA: a jar developed on digits 5-9 alone (the FRESH baseline of scenario A).
Arms after the old concepts form: FROZEN (no new cells), SPEC (the law, body as specified),
FIXED (the law, body follow-up: family-wise DRIFT test, eager fork). Old concepts read only the old
view (the old cells, computed among themselves); new concepts read the view of every cell born at
the moment they form.
"""
import copy
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

import bench_real as br
import develop_jar as dj
import develop_test as dt
import online_jar as oj

PASSES1, PASSES2, K4_PASSES, FREE, P = 20, 20, 3, 128, 7


def view_rep(W, b, X, THR, topk=20):
    out = []
    for i in range(0, len(X), 500):
        Pt, n = dj.patches(X[i:i + 500], P)
        A = Pt @ W.T - b
        top = torch.topk(A, min(topk, W.shape[0]), dim=-1)
        H = torch.zeros_like(A).scatter_(-1, top.indices, top.values) * (n >= THR).float()[..., None]
        side = int(round(H.shape[1] ** 0.5))
        H = H.transpose(1, 2).reshape(len(Pt), W.shape[0], side, side)
        out.append(F.adaptive_max_pool2d(F.adaptive_max_pool2d(H, 4), 2).flatten(1))
    return torch.cat(out)


def stream(L, X, THR, seed, passes, dep):
    for p in range(passes):
        rng = torch.Generator().manual_seed(seed * 1000 + p)
        for i in torch.randperm(len(X), generator=rng).tolist():
            Pt, n = dj.patches(X[i:i + 1], P)
            ok = (n[0] >= THR).nonzero().flatten()
            for j in ok[torch.randperm(len(ok), generator=rng)[:4]].tolist():
                L.present(Pt[0, j], True, dep)


def develop(X, THR, seed, log):
    g = torch.Generator().manual_seed(seed)
    born = []
    while len(born) < 128:
        i = int(torch.randint(len(X), (1,), generator=g))
        Pt, n = dj.patches(X[i:i + 1], P)
        ok = (n[0] >= THR).nonzero().flatten()
        if len(ok):
            born.append(Pt[0, int(ok[torch.randint(len(ok), (1,), generator=g)])])
    L = dj.DevLayer(torch.stack(born), stall="fit", freeze=True)
    for p in range(PASSES1):
        stream(L, X, THR, 100 * seed + p + 1, 1, torch.zeros(128, dtype=torch.bool))
        log(f"development pass {p + 1}: locked {100 * float(L.locked.float().mean()):.1f}%, locked-cell recycles {L.locked_recycles}")
    return L


def thr_of(X, seed):
    g = torch.Generator().manual_seed(seed)
    _, n = dj.patches(X[torch.randperm(len(X), generator=g)[:2000]], P)
    return 0.1 * float(n.mean())


def grid_pool(R, tag, workers):
    """R = (Rtr, ytr, Rva, yva, Rte, yte): concept grid picked on validation, then the chosen pool."""
    path = f"online_reps_{tag}.pt"
    torch.save(dict(zip(("Rtr", "ytr", "Rva", "yva", "Rte", "yte"), R)), path)
    with mp.get_context("spawn").Pool(workers) as pool_:
        rows = list(pool_.imap_unordered(dt.grid_job, [(path, r, ps) for r in dt.RHOS_FULL for ps in dt.PASSES_FULL]))
    os.remove(path)
    best = max(rows, key=lambda r: (r[2], -r[0], -r[1]))
    pool = dt.train_pool(R[0], R[1], np.arange(len(R[1])), best[0], best[1], 0)
    return {"rho": best[0], "passes": best[1], "val": best[2], "test": best[3], "cells": best[4]}, pool


def best_cos(pool, R):
    idx = pool.com.nonzero().flatten()
    Rn = R / (R.norm(dim=1, keepdim=True) + 1e-12)
    S = Rn @ pool.U[idx].T
    v, j = S.max(1)
    return v, pool.label[idx][j]


def acc(pool, R, y):
    return (pool.predict(R) == y).float().mean().item()


if __name__ == "__main__":
    MODE = sys.argv[1]
    UNION = os.environ.get("VIEW") == "union"     # labelled follow-up: one shared space for old and new concepts
    WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    SEED = int(os.environ.get("SEED", 0))
    SMOKE = os.environ.get("SMOKE") == "1"
    torch.set_num_threads(2)
    t0 = time.time()
    log = lambda s: print(f"[online {MODE} s{SEED}] {s}  ({time.time() - t0:.0f}s)", flush=True)
    shape = (1, 28, 28)
    mnist = [(X.cpu().float().reshape(len(X), *shape), y.cpu()) for X, y in br.load("mnist")]
    if SMOKE:
        PASSES1, PASSES2, K4_PASSES = 1, 1, 1
        mnist = [(X[:n], y[:n]) for (X, y), n in zip(mnist, (4000, 600, 600))]
    out = {"mode": MODE, "seed": SEED, "passes_new": PASSES2, "free_slots": FREE}

    if MODE == "freshA":
        (Xtr, ytr), (Xva, yva), (Xte, yte) = [(X[y >= 5], y[y >= 5]) for X, y in mnist]
        THR = thr_of(Xtr, SEED)
        L = develop(Xtr, THR, SEED, log)
        W, b = L.W, L.b
        best, _ = grid_pool([view_rep(W, b, Xtr, THR), ytr, view_rep(W, b, Xva, THR), yva, view_rep(W, b, Xte, THR), yte],
                            f"freshA_s{SEED}", WORKERS)
        out["fresh_new"] = best
        log(f"FRESH (a jar on digits 5-9 alone): test {100 * best['test']:.2f}%")
        json.dump(out, open(f"online_results_freshA_s{SEED}.json", "w"), indent=1)
        sys.exit()

    if MODE == "A":
        (Xo_tr, yo_tr), (Xo_va, yo_va), (Xo_te, yo_te) = [(X[y < 5], y[y < 5]) for X, y in mnist]
        (Xn_tr, yn_tr), (Xn_va, yn_va), (Xn_te, yn_te) = [(X[y >= 5], y[y >= 5]) for X, y in mnist]
        THR_o = thr_of(Xo_tr, SEED)
        THR_n = THR_o                                       # same domain
        L = develop(Xo_tr, THR_o, SEED, log)
    else:
        (Xo_tr, yo_tr), (Xo_va, yo_va), (Xo_te, yo_te) = mnist
        import fashion_data
        fash = [(X.cpu().float().reshape(len(X), *shape), y.cpu()) for X, y in fashion_data.load()]
        if SMOKE:
            fash = [(X[:n], y[:n]) for (X, y), n in zip(fash, (4000, 600, 600))]
        (Xn_tr, yn_tr), (Xn_va, yn_va), (Xn_te, yn_te) = fash
        st = torch.load(f"develop_state_mnist{'_s1' if SEED else ''}_fix_hybrid.pt", weights_only=False)
        L, THR_o = st["L1"], st["THR"]
        THR_n = thr_of(Xn_tr, SEED)
        log(f"loaded the hybrid MNIST jar (section 27, seed {SEED}): locked {100 * float(L.locked.float().mean()):.1f}%")

    # the old concepts, on the old view (the old cells among themselves)
    O = oj.make_online(L, FREE)
    n_old = O.n_old
    Wo, bo = O.W[:n_old], O.b[:n_old]
    Ro = [view_rep(Wo, bo, X, THR_o) for X in (Xo_tr, Xo_va, Xo_te)]
    best_old, pool_old = grid_pool([Ro[0], yo_tr, Ro[1], yo_va, Ro[2], yo_te], f"{MODE}_s{SEED}_old", WORKERS)
    old_before = acc(pool_old, Ro[2], yo_te)
    log(f"old concepts: test {100 * old_before:.2f}% on the old data ({best_old['cells']} cells, rho {best_old['rho']})")
    Pold = pool_old.P[pool_old.com]
    weighted = Pold.abs().reshape(-1, n_old, 4).amax(dim=(0, 2)) > 1e-6
    O.read[:n_old] = True       # the old view's top-20 code is a function of EVERY old cell, so all are read
    frozen_now = O.freeze_read(O.read)
    snapW, snapb = O.W[:n_old].clone(), O.b[:n_old].clone()
    out["old_cells_with_concept_weight"] = int(weighted.sum())
    log(f"old cells read {int(O.read.sum())} of {n_old} ({int(weighted.sum())} carry concept weight); unlocked ones frozen now {frozen_now}")

    # the frozen moment: poorly explained rate p0 and each read cell's fit f0, on one pass of old data
    rng = torch.Generator().manual_seed(SEED * 7 + 3)
    pats = []
    for i in torch.randperm(len(Xo_tr), generator=rng).tolist():
        Pt, n = dj.patches(Xo_tr[i:i + 1], P)
        ok = (n[0] >= THR_o).nonzero().flatten()
        pats.append(Pt[0, ok[torch.randperm(len(ok), generator=rng)[:4]]])
    pats = torch.cat(pats)
    A_ = pats @ Wo.T - bo
    win = A_.argmax(1)
    cosw = (pats * Wo[win]).sum(1)
    O.p0 = float((cosw < 0.5).float().mean())
    cnt = torch.bincount(win, minlength=n_old).float()
    O.f0[:n_old] = torch.where(cnt > 0, torch.zeros(n_old).index_add_(0, win, cosw) / cnt.clamp(min=1), torch.full((n_old,), float("nan")))
    out["frozen_moment"] = {"p0": O.p0, "patches": len(pats)}
    log(f"frozen moment: {100 * O.p0:.2f}% of old-data patches poorly explained")

    out["old"] = dict(best_old, test_before=old_before)
    out["arms"] = {}
    Rn_te_old = view_rep(Wo, bo, Xn_te, THR_n)
    for arm in ("FROZEN", "SPEC", "FIXED"):
        res = {}
        if arm == "FROZEN":
            Wv, bv, OV = Wo, bo, None
        else:
            # K4: more passes of OLD data with the law on (on a copy): nothing should be created
            Q = copy.deepcopy(O)
            Q.variant, Q.online_on = arm.lower(), True
            if not UNION:
                stream(Q, Xo_tr, THR_o, 5000 + SEED, K4_PASSES, Q.read)
            res["K4_old_data"] = {"acts": Q.on_acts.tolist(), "drift_windows": Q.drift_windows,
                                  "novel_windows": Q.novel_windows, "windows": Q.windows_seen}
            log(f"{arm} K4 ({K4_PASSES} passes of old data): PASS/GROW/FORK/PRUNE/EMPTY {Q.on_acts.tolist()}; "
                f"DRIFT on {Q.drift_windows}, NOVEL on {Q.novel_windows} of {Q.windows_seen} windows")
            del Q
            OV = copy.deepcopy(O)
            OV.variant, OV.online_on = arm.lower(), True
            for p in range(PASSES2):
                stream(OV, Xn_tr, THR_n, 9000 + 100 * SEED + p, 1, OV.read)
                nb = int(OV.born.sum()) - n_old
                log(f"{arm} new data pass {p + 1}: new cells {nb} (locked {int((OV.locked & OV.born)[n_old:].sum())}); "
                    f"acts PASS/GROW/FORK/PRUNE/EMPTY {OV.on_acts.tolist()}; DRIFT {OV.drift_windows}, NOVEL {OV.novel_windows} of {OV.windows_seen} windows")
            mask = OV.born.clone()
            Wv, bv = OV.W[mask].clone(), OV.b[mask].clone()
            if UNION:
                torch.save({"OV": OV, "THR_o": THR_o, "THR_n": THR_n}, f"online_state_{MODE}_s{SEED}_{arm}.pt")
                newm = mask.clone()
                newm[:n_old] = False
                Wnew, bnew = OV.W[newm].clone(), OV.b[newm].clone()
            res["new_cells"] = int(mask.sum()) - n_old
            res["new_cells_locked"] = int((OV.locked & mask)[n_old:].sum())
            res["acts"] = OV.on_acts.tolist()
            res["drift_windows"], res["novel_windows"], res["windows"] = OV.drift_windows, OV.novel_windows, OV.windows_seen
            # K1: every old read cell bit for bit unchanged; old concepts exactly unchanged on the old test data
            res["K1_old_cells_unchanged"] = bool(torch.equal(OV.W[:n_old], snapW) and torch.equal(OV.b[:n_old], snapb))
            Ro_te2 = view_rep(OV.W[:n_old], OV.b[:n_old], Xo_te, THR_o)
            res["K1_old_view_identical"] = bool(torch.equal(Ro_te2, Ro[2]))
            res["K1_old_test_after"] = acc(pool_old, Ro_te2, yo_te)
            res["K1_exact"] = res["K1_old_test_after"] == old_before
            log(f"{arm} K1: old cells unchanged {res['K1_old_cells_unchanged']}, old view identical {res['K1_old_view_identical']}, "
                f"old concepts {100 * old_before:.2f}% -> {100 * res['K1_old_test_after']:.2f}%")
        rep = lambda X: view_rep(Wv, bv, X, THR_n)
        if UNION:
            rep = ((lambda X: view_rep(Wo, bo, X, THR_n)) if (arm == "FROZEN" or len(Wnew) == 0) else
                   (lambda X: torch.cat([view_rep(Wo, bo, X, THR_n), view_rep(Wnew, bnew, X, THR_n)], 1)))
        Rn = [rep(X) for X in (Xn_tr, Xn_va, Xn_te)]
        best_new, pool_new = grid_pool([Rn[0], yn_tr, Rn[1], yn_va, Rn[2], yn_te], f"{MODE}_s{SEED}_{arm}", WORKERS)
        res["new"] = best_new
        log(f"{arm}: new data test {100 * best_new['test']:.2f}% ({best_new['cells']} cells, rho {best_new['rho']})")
        if MODE == "A" or UNION:
            # everything together: the old concepts on the old view, the new concepts on this arm's view
            if MODE == "A":
                X10, y10, off = mnist[2][0], mnist[2][1], 0
            else:                                   # B: MNIST test + Fashion test (Fashion as labels 10-19)
                X10, y10, off = torch.cat([Xo_te, Xn_te]), torch.cat([yo_te, yn_te + 10]), 10
            if UNION:
                # one shared space: old concepts (zero on the new block) and new concepts on the same vector
                yo_mask10 = (y10 < 5) if MODE == "A" else (torch.arange(len(y10)) < len(yo_te))
                R10 = rep(X10)
                no = 4 * n_old
                Rn10 = R10 / (R10.norm(dim=1, keepdim=True) + 1e-12)
                io = pool_old.com.nonzero().flatten()
                So = Rn10[:, :no] @ pool_old.U[io].T
                co, j = So.max(1)
                lo = pool_old.label[io][j]
                cn, ln = best_cos(pool_new, R10)
                ln = ln + off
                res["ten_digits_single_space"] = (torch.where(cn > co, ln, lo) == y10).float().mean().item()
                # two stages: old task or new task, judged in the old view that every concept shares;
                # then the chosen pool decides in its own space (old concepts: exactly as before)
                Ro10 = view_rep(Wo, bo, X10, THR_o)
                co2, lo2 = best_cos(pool_old, Ro10)
                inn = pool_new.com.nonzero().flatten()
                Pn = pool_new.P[inn][:, :no]
                Un = Pn / (Pn.norm(dim=1, keepdim=True) + 1e-12)
                cn2 = ((Ro10 / (Ro10.norm(dim=1, keepdim=True) + 1e-12)) @ Un.T).max(1).values
                res["ten_digits_two_stage"] = (torch.where(cn2 > co2, ln, lo2) == y10).float().mean().item()
                res["old_labels_on_union_same_as_old_view"] = bool(torch.equal(
                    pool_old.label[io][So[yo_mask10].argmax(1)], pool_old.predict(view_rep(Wo, bo, X10[yo_mask10], THR_o))))
            else:
                co, lo = best_cos(pool_old, view_rep(Wo, bo, X10, THR_o))
                cn, ln = best_cos(pool_new, view_rep(Wv, bv, X10, THR_n))
                ln = ln + off
            res["ten_digits"] = (torch.where(cn > co, ln, lo) == y10).float().mean().item()
            log(f"{arm}: all ten digits {100 * res['ten_digits']:.2f}%"
                + (f" (single space; two stages {100 * res['ten_digits_two_stage']:.2f}%)" if UNION else ""))
        out["arms"][arm] = res
        json.dump(out, open(f"online_results_{MODE}_s{SEED}{'_union' if UNION else ''}{'_smoke' if SMOKE else ''}.json", "w"), indent=1, default=str)
    log("done")
