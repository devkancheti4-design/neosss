"""The jar fine-tuner with the dot law (dotlaw/dot.c) deciding what every hunter does.

Each step, before anyone moves, the body measures eight facts about each hunter, all
from per-dot losses and catch counts (and its own motion), packs them into a byte, and
the law returns an act:
  PROMOTE  it beat the free dot: it becomes free and the jar keeps its weights
  PREDICT  chase: re-aim at the free dot and where it is heading
  DRIFT    coast under friction, no new aim
  RESTART  reseed near the free dot with a fresh velocity
The free dot keeps evading, as in finetune.run_jar. The body owns every number (speed,
friction, radius, tolerances, k); the law owns every decision.
"""
import sys
import time

import numpy as np
import torch

import finetune as ft

RESTART, DRIFT, PREDICT, PROMOTE = 0, 1, 2, 4


def law(x):
    """Exact port of dot() in dotlaw/dot.c (checked against the compiled C for all 256 bytes)."""
    x &= 0xFF
    beat, dead, keep, conv, cap, near, crowd, rese = [(x >> i) & 1 for i in range(8)]
    restart = dead & (1 - keep) & (1 - rese)
    drift = conv | cap | near | crowd
    mask = ((restart | (drift << 1) | 4) & ~(-beat)) | 16
    return (mask & -mask).bit_length() - 1


TABLE = torch.tensor([law(x) for x in range(256)])


def run_jar_law(tu, H, y, check, setting, seed, players=16, lead=3.0, friction=0.8, log=None):
    speed, k = setting
    g = torch.Generator().manual_seed(seed)
    d = tu.theta0.numel()
    unit = lambda v: v / (v.norm(dim=-1, keepdim=True) + 1e-12)
    x = tu.theta0[None].repeat(players, 1) + speed * unit(torch.randn(players, d, generator=g)) * torch.rand(players, 1, generator=g)
    v = torch.zeros_like(x)
    feed = ft.batches(len(H), seed)
    idx = next(feed)
    with torch.no_grad():
        L = tu.losses(x, H[idx], y[idx])
    runs, free = players, 0
    best, stale = L.clone(), torch.zeros(players, dtype=torch.long)
    caught, reseeded = torch.zeros(players, dtype=torch.long), torch.zeros(players, dtype=torch.long)
    radius = 2 * speed
    counts = torch.zeros(5, dtype=torch.long)
    while runs < ft.BUDGET:
        # --- the body measures eight facts per dot ---
        dist = (x - x[free]).norm(dim=1)
        near = dist < radius
        near[free] = False
        bits = ((L < L[free]).long()
                | ((stale >= k).long() << 1)
                | (((caught > 0) | (L <= L.min() * 1.02) | torch.tensor(runs > 0.8 * ft.BUDGET)).long() << 2)
                | (torch.tensor(bool(L.max() - L.min() < 0.02 * L.mean())).long().expand(players) << 3)
                | ((v.norm(dim=1) >= 0.99 * speed).long() << 4)
                | (near.long() << 5)
                | (torch.tensor(int(near.sum()) >= 3).long().expand(players) << 6)
                | ((reseeded > 0).long() << 7))
        act = TABLE[bits]
        act[free] = -1                                            # the free dot is not a hunter
        counts += torch.bincount(act[act >= 0], minlength=5)
        # --- the law rules: promotion first ---
        winners = (act == PROMOTE).nonzero()[:, 0]
        if len(winners):
            new = int(winners[L[winners].argmin()])
            act[free] = PREDICT                                   # the old free dot joins the hunt
            act[new] = -1
            caught[new] += 1
            free = new
            act[winners[winners != new]] = PREDICT
        # --- the body carries out the acts ---
        shake = unit(torch.randn(players, d, generator=g))
        heading = x[free] + lead * v[free]
        acc = torch.zeros_like(x)
        chase = act == PREDICT
        acc[chase] = 0.6 * speed * unit(heading[None] - x[chase]) + 0.4 * speed * shake[chase]
        away = x[free][None] - (x + lead * v)
        dd = away.norm(dim=1, keepdim=True) + 1e-12
        w = away / dd * torch.exp(-dd / (5 * speed))
        w[free] = 0
        acc[free] = 0.6 * speed * ft_unit(w.sum(0)) + 0.4 * speed * shake[free]
        v = friction * v + acc                                    # DRIFT: friction only, no new aim
        again = act == RESTART
        if again.any():
            n = int(again.sum())
            x[again] = x[free][None] + speed * unit(torch.randn(n, d, generator=g)) * torch.rand(n, 1, generator=g)
            v[again] = speed * unit(torch.randn(n, d, generator=g))
            reseeded[again] = k + 1
            stale[again] = 0
            best[again] = float("inf")
        top = torch.full((players, 1), speed)
        top[free] = 1.5 * speed
        v = v * torch.clamp(top / (v.norm(dim=1, keepdim=True) + 1e-12), max=1.0)
        x = x + v
        # --- a new batch lands; everyone is measured ---
        idx = next(feed)
        with torch.no_grad():
            L = tu.losses(x, H[idx], y[idx])
        runs += players
        better = L < best
        best = torch.minimum(best, L)
        stale = torch.where(better, torch.zeros_like(stale), stale + 1)
        reseeded = (reseeded - 1).clamp(min=0)
        check(runs, x[free])
    if log is not None:
        log.append(counts)


def ft_unit(v):
    return v / (v.norm() + 1e-12)


if __name__ == "__main__":
    torch.set_num_threads(8)
    t0 = time.time()
    A, B = ft.tasks()
    grid = [(s, k) for s in (0.03, 0.1, 0.3, 1.0) for k in (3, 8)]
    names = {RESTART: "restart", DRIFT: "drift", PREDICT: "chase", PROMOTE: "promote"}
    for which in sys.argv[1:] or ["answer layer", "last two layers"]:
        results, acts = [], []
        for seed in ft.SEEDS:
            net = ft.pretrain(A, seed)
            tu = ft.Tunable(net, which, seed)
            (Xtr, ytr), (Xva, yva), (Xte, yte) = B
            with torch.no_grad():
                Htr, Hva, Hte = tu.front(Xtr), tu.front(Xva), tu.front(Xte)
            best = None
            for setting in grid:
                curve, final, log = {}, {}, []

                def check(runs, theta):
                    for c in ft.CHECKS:
                        if c not in curve and runs >= c:
                            curve[c] = tu.accuracy(theta, Hva, yva)
                            if c == ft.CHECKS[-1]:
                                final["test"] = tu.accuracy(theta, Hte, yte)
                run_jar_law(tu, Htr, ytr, check, setting, seed, log=log)
                if best is None or curve[ft.CHECKS[-1]] > best[0][ft.CHECKS[-1]]:
                    best = (curve, final["test"], setting, log[0])
            results.append(best)
        cells = [np.mean([r[0][c] for r in results]) for c in ft.CHECKS]
        te = np.mean([r[1] for r in results])
        total = sum(r[3] for r in results)
        share = ", ".join(f"{names[a]} {100 * total[a].item() / total.sum().item():.1f}%" for a in (PROMOTE, PREDICT, DRIFT, RESTART))
        print(f"\n{which}: jar with the dot law   " + "  ".join(f"{c:,} runs {100 * v:.1f}%" for c, v in zip(ft.CHECKS, cells))
              + f"   test {100 * te:.1f}%", flush=True)
        print(f"  settings picked (speed, k) per seed: {[r[2] for r in results]}", flush=True)
        print(f"  what the hunters did: {share}", flush=True)
    print(f"({time.time() - t0:.0f}s)")
