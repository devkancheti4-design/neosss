"""The jar fine-tuner with the dot law (WHEN) and direction law v2 (WHERE and HOW FAR).

Body v2, as the law specifies:
- each step 4 probe pairs (8 of the 16 dots) sit at free +/- r*z_i; d_i = L(f + r z_i) - L(f - r z_i);
  the pack estimate is sum_i d_i z_i / (8 r); ESTIMATE is set when at least 3 of the 4 d_i share
  a sign; the PAIRED direction (for every aiming dot) is downhill along that estimate
- WINNING   promotions on at least 20% of the last k = 8 steps
- CONFIRMED the last two winning jumps point the same way (cos > 0)
- SPREAD    max loss - min loss > 1e-3 * |min loss|
- STALE     a dot's own best loss has not improved for k = 8 of its steps
- LATE      runs * 5 > budget * 4
- IMPROVED  its last move lowered its loss. The law asks for the same batch on both sides,
            which would cost an extra run per dot per step; the body instead compares the
            dot's loss relative to the free dot's on each batch, which cancels most of the
            batch-to-batch difference at no extra cost.
- NEARFREE  measured, and ignored by the law, as v2 requires.
"""
import sys
import time

import numpy as np
import torch

import finetune as ft
from jar_law import PREDICT, PROMOTE, RESTART, TABLE as WHEN

CHASE, WINNER, PAIRED, CONTRAST, REPEAT, EXPLORE = range(6)
MULT = torch.tensor([0.5, 1.0, 1.5])
K, PAIRS = 8, 4


def direction_v2(x):
    """Exact port of direction() in dotlaw/direction_v2.c (checked against the compiled C on all 256 bytes)."""
    x &= 0xFF
    im, wn, es, sp, st, nf, cf, lt = [(x >> i) & 1 for i in range(8)]
    mask = (im & (1 - st)) | (es << 1) | ((wn & cf) << 2) | ((1 - sp) << 3) | ((st & (1 - im)) << 4) | 64
    p = (mask & -mask).bit_length() - 1
    lane = (p ^ (7 & (4 - p))) + (1 & ((p + 2) >> 2))
    shrink = st | lt
    return 3 * lane + (1 - shrink) + (wn & (1 - shrink))


WHERE = torch.tensor([direction_v2(x) for x in range(256)])


def run_jar_dir2(tu, H, y, check, speed, seed, players=16, lead=3.0, friction=0.8, log=None):
    g = torch.Generator().manual_seed(seed)
    d = tu.theta0.numel()
    unit = lambda v: v / (v.norm(dim=-1, keepdim=True) + 1e-12)
    rnd = lambda n: unit(torch.randn(n, d, generator=g))
    x = tu.theta0[None].repeat(players, 1) + speed * rnd(players) * torch.rand(players, 1, generator=g)
    v = torch.zeros_like(x)
    last_move = torch.zeros_like(x)
    step_len = torch.full((players,), float(speed))
    feed = ft.batches(len(H), seed)
    idx = next(feed)
    with torch.no_grad():
        L = tu.losses(x, H[idx], y[idx])
    runs, free, t = players, 0, 0
    best, stale = L.clone(), torch.zeros(players, dtype=torch.long)
    caught, reseeded = torch.zeros(players, dtype=torch.long), torch.zeros(players, dtype=torch.long)
    rel_prev = torch.full((players,), float("-inf"))
    wins, jumps = [], []                                   # promotion history, last winning jumps
    est_dir, est_ok = torch.zeros(d), False
    probes = torch.tensor([], dtype=torch.long)
    radius = 2 * speed
    lanes, steps = torch.zeros(6, dtype=torch.long), torch.zeros(3, dtype=torch.long)
    while runs < ft.BUDGET:
        t += 1
        rel = L - L[free]
        dist = (x - x[free]).norm(dim=1)
        near = dist < radius
        near[free] = False
        late = runs * 5 > ft.BUDGET * 4
        # ---- the dot law: WHEN (unchanged) ----
        when_bits = ((rel < 0).long()
                     | ((stale >= K).long() << 1)
                     | (((caught > 0) | (L <= L.min() * 1.02) | torch.tensor(late)).long() << 2)
                     | (torch.tensor(bool(L.max() - L.min() < 0.02 * L.mean())).long().expand(players) << 3)
                     | ((v.norm(dim=1) >= 0.99 * step_len).long() << 4)
                     | (near.long() << 5)
                     | (torch.tensor(int(near.sum()) >= 3).long().expand(players) << 6)
                     | ((reseeded > 0).long() << 7))
        act = WHEN[when_bits]
        act[free] = -1
        winners = (act == PROMOTE).nonzero()[:, 0]
        promoted = bool(len(winners))
        if promoted:
            new = int(winners[L[winners].argmin()])
            jumps = (jumps + [x[new] - x[free]])[-2:]
            act[free] = PREDICT
            act[new] = -1
            caught[new] += 1
            free = new
            act[winners[winners != new]] = PREDICT
        wins = (wins + [promoted])[-K:]
        # ---- the direction law v2: WHERE and HOW FAR ----
        winning = sum(wins) * 5 >= K
        confirmed = len(jumps) == 2 and float(unit(jumps[0][None])[0] @ unit(jumps[1][None])[0]) > 0
        spread = bool(L.max() - L.min() > 1e-3 * abs(float(L.min())))
        improved = rel < rel_prev
        where_bits = (improved.long()
                      | (torch.tensor(winning).long().expand(players) << 1)
                      | (torch.tensor(est_ok).long().expand(players) << 2)
                      | (torch.tensor(spread).long().expand(players) << 3)
                      | ((stale >= K).long() << 4)
                      | (near.long() << 5)
                      | (torch.tensor(confirmed).long().expand(players) << 6)
                      | (torch.tensor(late).long().expand(players) << 7))
        wact = WHERE[where_bits]
        lane, step = wact // 3, wact % 3
        aim = act == PREDICT
        lanes += torch.bincount(lane[aim], minlength=6)
        steps += torch.bincount(step[aim], minlength=3)
        heading = x[free] + lead * v[free]
        cand = torch.zeros(6, players, d)
        cand[CHASE] = unit(heading[None] - x)
        cand[WINNER] = unit(jumps[-1][None]).expand(players, d) if jumps else cand[CHASE]
        cand[PAIRED] = est_dir[None].expand(players, d) if est_ok else cand[CHASE]
        D = torch.cdist(x, x)
        nb = D.topk(5, largest=False).indices[:, 1:]
        cand[CONTRAST] = unit(((L[:, None] - L[nb])[..., None] * (x[nb] - x[:, None])).sum(1))
        cand[REPEAT] = torch.where(improved, 1.0, -1.0)[:, None] * unit(last_move)
        mean_dir = unit(v.mean(0)[None])[0]
        z = rnd(players)
        cand[EXPLORE] = unit(z - (z @ mean_dir)[:, None] * mean_dir[None])
        chosen = cand[lane, torch.arange(players)]
        step_len = torch.where(aim, (step_len * MULT[step]).clamp(0.02 * speed, 20 * speed), step_len)
        # ---- the body carries it out ----
        acc = torch.zeros_like(x)
        acc[aim] = step_len[aim, None] * chosen[aim]
        away = x[free][None] - (x + lead * v)
        dd = away.norm(dim=1, keepdim=True) + 1e-12
        w = away / dd * torch.exp(-dd / (5 * speed))
        w[free] = 0
        acc[free] = 0.6 * speed * unit(w.sum(0)[None])[0] + 0.4 * speed * rnd(1)[0]
        v = friction * v + acc
        again = act == RESTART
        if again.any():
            n = int(again.sum())
            x[again] = x[free][None] + speed * rnd(n) * torch.rand(n, 1, generator=g)
            v[again] = speed * rnd(n)
            reseeded[again], stale[again], best[again] = K + 1, 0, float("inf")
            step_len[again] = speed
        top = step_len.clone()[:, None]
        top[free] = 1.5 * speed
        v = v * torch.clamp(top / (v.norm(dim=1, keepdim=True) + 1e-12), max=1.0)
        old = x.clone()
        x = x + v
        # ---- 4 probe pairs straddle the free dot ----
        hunters = torch.tensor([j for j in range(players) if j != free])
        probes = hunters[torch.randperm(len(hunters), generator=g)[:2 * PAIRS]]
        zs = rnd(PAIRS)
        x[probes[:PAIRS]] = x[free][None] + speed * zs
        x[probes[PAIRS:]] = x[free][None] - speed * zs
        v[probes] = 0
        last_move = x - old
        # ---- a new batch lands; everyone is measured ----
        idx = next(feed)
        with torch.no_grad():
            L = tu.losses(x, H[idx], y[idx])
        runs += players
        dpair = L[probes[:PAIRS]] - L[probes[PAIRS:]]
        est = (dpair[:, None] * zs).sum(0) / (2 * PAIRS * speed)
        est_dir = -unit(est[None])[0]                          # downhill along the estimate
        est_ok = int(max((dpair > 0).sum(), (dpair < 0).sum())) >= 3
        better = L < best
        best = torch.minimum(best, L)
        stale = torch.where(better, torch.zeros_like(stale), stale + 1)
        reseeded = (reseeded - 1).clamp(min=0)
        rel_prev = rel.clone()
        rel_prev[again] = float("-inf")
        rel_prev[probes] = float("-inf")
        check(runs, x[free])
    if log is not None:
        log.append((lanes, steps))


if __name__ == "__main__":
    torch.set_num_threads(8)
    t0 = time.time()
    A, B = ft.tasks()
    grid = (0.01, 0.03, 0.1, 0.3, 1.0)
    lnames = ["chase", "winner", "paired", "contrast", "repeat", "explore"]
    snames = ["shrink", "hold", "grow"]
    for which in sys.argv[1:] or ["answer layer", "last two layers"]:
        results = []
        for seed in ft.SEEDS:
            net = ft.pretrain(A, seed)
            tu = ft.Tunable(net, which, seed)
            (Xtr, ytr), (Xva, yva), (Xte, yte) = B
            with torch.no_grad():
                Htr, Hva, Hte = tu.front(Xtr), tu.front(Xva), tu.front(Xte)
            best = None
            for speed in grid:
                curve, final, log = {}, {}, []

                def check(runs, theta):
                    for c in ft.CHECKS:
                        if c not in curve and runs >= c:
                            curve[c] = tu.accuracy(theta, Hva, yva)
                            if c == ft.CHECKS[-1]:
                                final["test"] = tu.accuracy(theta, Hte, yte)
                run_jar_dir2(tu, Htr, ytr, check, speed, seed, log=log)
                if best is None or curve[ft.CHECKS[-1]] > best[0][ft.CHECKS[-1]]:
                    best = (curve, final["test"], speed, log[0])
            results.append(best)
        cells = [np.mean([r[0][c] for r in results]) for c in ft.CHECKS]
        te = np.mean([r[1] for r in results])
        L_ = sum(r[3][0] for r in results)
        S_ = sum(r[3][1] for r in results)
        print(f"\n{which}: jar + dot law + direction v2   " + "  ".join(f"{c:,} runs {100 * v:.1f}%" for c, v in zip(ft.CHECKS, cells))
              + f"   test {100 * te:.1f}%", flush=True)
        print(f"  base step picked per seed: {[r[2] for r in results]}", flush=True)
        print("  real lane shares: " + ", ".join(f"{n} {100 * L_[i].item() / max(1, L_.sum().item()):.1f}%" for i, n in enumerate(lnames)), flush=True)
        print("  real step shares: " + ", ".join(f"{n} {100 * S_[i].item() / max(1, S_.sum().item()):.1f}%" for i, n in enumerate(snames)), flush=True)
    print(f"({time.time() - t0:.0f}s)")
