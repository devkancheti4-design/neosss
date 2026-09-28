"""The jar fine-tuner with both laws: the dot law decides WHEN a hunter acts
(dotlaw/dot.c: promote / aim / coast / restart), the direction law decides WHERE
and HOW FAR (dotlaw/direction.c) for every hunter that takes aim.

The body computes, for every hunter, the six candidate directions the direction
law chooses among:
  CHASE     toward where the free dot is heading
  WINNER    along the last winning jump (the free dot's displacement at the last promotion)
  PAIRED    two probe hunters sit at free +/- r*z each step; the pair's direction is
            sign(L- - L+) * z, from evaluations the pack pays for anyway
  CONTRAST  loss-weighted pull toward better nearby dots, away from worse ones
  REPEAT    its own last move if that lowered its loss, else the reverse
  EXPLORE   a fresh random direction, orthogonal to the pack's average motion
and keeps a step length per dot that the law shrinks (x0.5), holds or grows (x1.5).
Every number here belongs to the body; every decision belongs to the two laws.
"""
import sys
import time

import numpy as np
import torch

import finetune as ft
from jar_law import DRIFT, PREDICT, PROMOTE, RESTART, TABLE as WHEN

CHASE, WINNER, PAIRED, CONTRAST, REPEAT, EXPLORE = range(6)
MULT = torch.tensor([0.5, 1.0, 1.5])


def direction(x):
    """Exact port of direction() in dotlaw/direction.c (checked against the compiled C on all 256 bytes)."""
    x &= 0xFF
    im, wf, pr, sp, st, nf, ag, lt = [(x >> i) & 1 for i in range(8)]
    mask = (im & (1 - nf) & (1 - st)) | ((wf & ag) << 1) | (pr << 2) | ((1 - sp) << 3) | ((st | nf) << 4) | 64
    p = (mask & -mask).bit_length() - 1
    lane = (p + ((4 - p) >> 3)) ^ (p + (4 | ((p >> 2) - p)))
    shrink = st | lt | nf
    return 3 * lane + (1 - shrink) + (im & (1 - shrink))


WHERE = torch.tensor([direction(x) for x in range(256)])


def run_jar_dir(tu, H, y, check, setting, seed, players=16, lead=3.0, friction=0.8, log=None):
    speed, k = setting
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
    rel_prev = torch.full((players,), float("-inf"))            # nothing to compare with yet: not improved
    win_jump, win_t = torch.zeros(d), -10 ** 9
    probes, probe_dir = torch.tensor([], dtype=torch.long), torch.zeros(d)
    radius = 2 * speed
    lanes = torch.zeros(6, dtype=torch.long)
    while runs < ft.BUDGET:
        t += 1
        rel = L - L[free]
        dist = (x - x[free]).norm(dim=1)
        near = dist < radius
        near[free] = False
        spread = bool(L.max() - L.min() >= 0.02 * L.mean())
        late = runs > 0.8 * ft.BUDGET
        # ---- the dot law: WHEN ----
        when_bits = ((rel < 0).long()
                     | ((stale >= k).long() << 1)
                     | (((caught > 0) | (L <= L.min() * 1.02) | torch.tensor(late)).long() << 2)
                     | (torch.tensor(not spread).long().expand(players) << 3)
                     | ((v.norm(dim=1) >= 0.99 * step_len).long() << 4)
                     | (near.long() << 5)
                     | (torch.tensor(int(near.sum()) >= 3).long().expand(players) << 6)
                     | ((reseeded > 0).long() << 7))
        act = WHEN[when_bits]
        act[free] = -1
        winners = (act == PROMOTE).nonzero()[:, 0]
        if len(winners):
            new = int(winners[L[winners].argmin()])
            win_jump, win_t = x[new] - x[free], t
            act[free] = PREDICT
            act[new] = -1
            caught[new] += 1
            free = new
            act[winners[winners != new]] = PREDICT
        # ---- the direction law: WHERE and HOW FAR, for every hunter taking aim ----
        paired = torch.zeros(players, dtype=torch.bool)
        paired[probes] = True
        agree = (unit(last_move) @ unit(win_jump[None])[0]) > 0.707 if win_jump.norm() > 0 else torch.zeros(players, dtype=torch.bool)
        improved = rel < rel_prev
        where_bits = (improved.long()
                      | (torch.tensor(t - win_t <= k).long().expand(players) << 1)
                      | (paired.long() << 2)
                      | (torch.tensor(spread).long().expand(players) << 3)
                      | ((stale >= k).long() << 4)
                      | (near.long() << 5)
                      | (agree.long() << 6)
                      | (torch.tensor(late).long().expand(players) << 7))
        wact = WHERE[where_bits]
        lane, step = wact // 3, wact % 3
        aim = act == PREDICT
        lanes += torch.bincount(lane[aim], minlength=6)
        heading = x[free] + lead * v[free]
        cand = torch.zeros(6, players, d)
        cand[CHASE] = unit(heading[None] - x)
        cand[WINNER] = unit(win_jump[None]).expand(players, d) if win_jump.norm() > 0 else cand[CHASE]
        cand[PAIRED] = probe_dir[None].expand(players, d) if paired.any() else cand[CHASE]
        D = torch.cdist(x, x)
        nb = D.topk(5, largest=False).indices[:, 1:]            # the four nearest dots
        pull = ((L[:, None] - L[nb])[..., None] * (x[nb] - x[:, None])).sum(1)
        cand[CONTRAST] = unit(pull)
        sign = torch.where(improved, 1.0, -1.0)[:, None]
        cand[REPEAT] = sign * unit(last_move)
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
        v = friction * v + acc                                   # coasting dots: friction only
        again = act == RESTART
        if again.any():
            n = int(again.sum())
            x[again] = x[free][None] + speed * rnd(n) * torch.rand(n, 1, generator=g)
            v[again] = speed * rnd(n)
            reseeded[again], stale[again], best[again] = k + 1, 0, float("inf")
            step_len[again] = speed
        top = step_len.clone()[:, None]
        top[free] = 1.5 * speed
        v = v * torch.clamp(top / (v.norm(dim=1, keepdim=True) + 1e-12), max=1.0)
        old = x.clone()
        x = x + v
        # two probe hunters straddle the free dot, for the paired estimate
        hunters = torch.tensor([j for j in range(players) if j != free])
        probes = hunters[torch.randperm(len(hunters), generator=g)[:2]]
        zp = rnd(1)[0]
        x[probes[0]], x[probes[1]] = x[free] + speed * zp, x[free] - speed * zp
        v[probes] = 0
        last_move = x - old
        # ---- a new batch lands; everyone is measured ----
        idx = next(feed)
        with torch.no_grad():
            L = tu.losses(x, H[idx], y[idx])
        runs += players
        probe_dir = torch.sign(L[probes[1]] - L[probes[0]]) * zp
        better = L < best
        best = torch.minimum(best, L)
        stale = torch.where(better, torch.zeros_like(stale), stale + 1)
        reseeded = (reseeded - 1).clamp(min=0)
        rel_prev = rel.clone()                                   # where each dot stood before this move
        rel_prev[again] = float("-inf")                          # reseeded or placed, not moved:
        rel_prev[probes] = float("-inf")                         # no evidence either way
        check(runs, x[free])
    if log is not None:
        log.append(lanes)


if __name__ == "__main__":
    torch.set_num_threads(8)
    t0 = time.time()
    A, B = ft.tasks()
    grid = [(s, k) for s in (0.03, 0.1, 0.3, 1.0) for k in (3, 8)]
    names = ["chase", "winner", "paired", "contrast", "repeat", "explore"]
    for which in sys.argv[1:] or ["answer layer", "last two layers"]:
        results = []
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
                run_jar_dir(tu, Htr, ytr, check, setting, seed, log=log)
                if best is None or curve[ft.CHECKS[-1]] > best[0][ft.CHECKS[-1]]:
                    best = (curve, final["test"], setting, log[0])
            results.append(best)
        cells = [np.mean([r[0][c] for r in results]) for c in ft.CHECKS]
        te = np.mean([r[1] for r in results])
        total = sum(r[3] for r in results)
        share = ", ".join(f"{n} {100 * total[i].item() / max(1, total.sum().item()):.1f}%" for i, n in enumerate(names))
        print(f"\n{which}: jar with both laws   " + "  ".join(f"{c:,} runs {100 * v:.1f}%" for c, v in zip(ft.CHECKS, cells))
              + f"   test {100 * te:.1f}%", flush=True)
        print(f"  settings picked (speed, k) per seed: {[r[2] for r in results]}", flush=True)
        print(f"  directions the aiming hunters took: {share}", flush=True)
    print(f"({time.time() - t0:.0f}s)")
