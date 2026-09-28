"""The memory jar learning skills in sequence under the routing law (dotlaw/routing.c).

Skills: A = recall symbols on lines 0-7, B = lines 8-15, C = lines 16-23 (delay 50). For each
skill: protocol v2 training; the optimizer may move only free players (owned players' settings
are copied unchanged into every candidate); the practice readout reads only free players. At
the last round every free player is measured and the routing law decides:
  OWNED        a record: the player belongs to an earlier skill
  CELL         out of the chase and deaf to noise (both < 1/2)
  HELPS_NOW    the player ON ITS OWN tells the current skill's symbols apart clearly above chance
               (held-out accuracy > 1/8 + 3 standard errors). Measured this way because "drop it and
               see if the loss rises" claims nothing when many cells hold the same symbol (pilot:
               17 cells, 0 claims); the old measure is still reported for comparison.
  HELPS_OLD    dropping it lowers an old skill's recall with its original readout; old readouts
               read only their owned players, so this is 0 for any free player unless something
               is broken (the law's alarm); it is measured, not assumed
  CONSOLIDATE  the last round;   POOL_LOW / STALLED  measured, and given no vote by the law
  CLAIMED      a latch; claims convert to OWNED at once, so FREE never fires (as the law notes)
Each skill's readout reads only its owned players. After every new skill, every earlier skill is
re-tested with its ORIGINAL readout.
"""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch

D, SKILLS = 50, 3
TUNE, KEEP, CLAIM, FREE = 0, 1, 2, 3
OUT = os.environ.get("OUT", "routed")


def routing_act(x):
    """Exact port of routing_act() in dotlaw/routing.c (checked against the compiled C on all 256 bytes)."""
    x &= 0xFF
    owned, cell, hnow, hold, cons, pool, stall, claimed = [(x >> i) & 1 for i in range(8)]
    keep = owned | hold
    free = claimed & (1 - owned) & (1 - hnow)
    claim = cons & cell & hnow & (1 - owned) & (1 - hold)
    mask = keep | (free << 1) | (claim << 2) | 16
    p = (mask & -mask).bit_length() - 1
    return (1 + (p & 3)) ^ ((p + 3) >> 2)


ROUTE = [routing_act(x) for x in range(256)]


def setup():
    import recall_optout as ro
    import recall_test as rt
    rt.K, rt.DIM = 8 * SKILLS, 8 * SKILLS + 3
    ro.NOISE = 8 * SKILLS + 2
    return ro, rt


def skill_episodes(s):
    def make(n, delay, seed):
        import recall_test as rt
        rng = np.random.default_rng(seed + 777 * s)
        y = rng.integers(0, 8, n)
        X = np.zeros((n, delay + 2, rt.DIM), dtype=np.float32)
        X[np.arange(n), 0, y + 8 * s] = 1.0
        X[:, 0, rt.K] = 1.0
        X[:, 1:delay + 1, rt.K + 2] = rng.normal(0, 1.0, (n, delay))
        X[:, delay + 1, rt.K + 1] = 1.0
        return X, y
    return make


def coords(players, N):
    return [g * N + j for g in range(6) for j in players]


def practice_loss(F, y, lam):
    import recall_test as rt
    Y = torch.eye(8)[torch.from_numpy(y)] - 1.0 / 8
    half = len(F) // 2
    Z = (F - F[:half].mean(0)) / (F[:half].std(0) + 1e-6)
    A = Z[:half]
    W = A.T @ torch.linalg.solve(A @ A.T + lam * torch.eye(half), Y[:half])
    return float(((Z[half:] @ W - Y[half:]) ** 2).mean())


def make_task(s, seed, frozen, owned):
    import memory_jar as mj
    import recall_optout as ro
    import recall_test as rt

    class RoutedTask(mj.MemoryTask):
        def __init__(self, delay, sd):
            super().__init__(delay, sd)
            self.make = skill_episodes(s)
            self.fixed = coords(np.flatnonzero(owned), ro.N)
            self.free_cols = [3 * j + k for j in np.flatnonzero(~owned) for k in range(3)]

        def mask(self, T):
            T = T.clone()
            if self.fixed:
                T[:, self.fixed] = frozen[self.fixed]
            return T

        def features(self, T, seeds):
            C, B = T.shape[0], len(seeds)
            X, y = self.make(B, self.D, int(seeds[0]))
            X = torch.from_numpy(X).repeat(C, 1, 1)
            settle = torch.zeros(C, rt.DIM)
            noise = torch.Generator().manual_seed(int(seeds[0]) + 1)
            jar = mj.MemoryJar(ro.settings(T), self.W_in, seed=int(seeds[0]))
            with torch.no_grad():
                for _ in range(ro.SETTLE):
                    settle[:, ro.NOISE] = torch.randn(C, generator=noise)
                    jar.step(settle)
                jar.expand(B)
                for t in range(X.shape[1]):
                    f = jar.step(X[:, t])
            return f.view(C, B, -1)[..., :ro.N * 3], y

        def losses(self, T, seeds, _):
            F, y = self.features(self.mask(T), seeds)
            return torch.tensor([practice_loss(F[c][:, self.free_cols], y, ro.LAM) for c in range(len(F))])
    return RoutedTask


FIXES = os.environ.get("FIXES") == "1"    # fix 1: fresh free players; fix 2: search only free players


class FreeOnly:
    """Fix 2: the optimizer sees only the free players' settings; owned players are never proposed moves."""

    def __init__(self, task, full, idx):
        self.task, self.full, self.idx = task, full.clone(), idx
        self.theta0 = full[idx].clone()

    def expand(self, T):
        F = self.full[None].repeat(len(T), 1)
        F[:, self.idx] = T
        return F

    def losses(self, T, seeds, y):
        return self.task.losses(self.expand(T), seeds, y)


def train_skill(s, seed, theta, owned):
    import finetune as ft
    import jar_dir2 as j2
    import recall_optout as ro
    if FIXES:                                                       # fix 1: unclaimed players start fresh
        fresh = coords(np.flatnonzero(~owned), ro.N)
        theta = theta.clone()
        theta[fresh] = ro.theta0()[fresh]
    frozen = theta.clone()
    Task = make_task(s, seed, frozen, owned)
    free_idx = torch.tensor(coords(np.flatnonzero(~owned), ro.N))
    for delay, rounds in ((20, 40), (D, 40)):
        task = Task(delay, seed)
        task.theta0 = theta.clone()
        tu = FreeOnly(task, theta, free_idx) if FIXES else task
        ft.BUDGET, ft.BATCH = 16 * rounds, 1024
        kept = {}
        practice = torch.arange(10 ** 6) * 7 + 1_000_003 * seed + 17 + delay + 99991 * s
        j2.run_jar_dir2(tu, practice, practice, lambda runs, th: kept.update(theta=th.clone()), 3.0, seed)
        best = tu.expand(kept["theta"][None]) if FIXES else kept["theta"][None]
        theta = task.mask(best)[0]
    return theta, Task(D, seed)


def consolidate(task, theta, owned, readouts, seed, s):
    """The last round: measure the eight facts for every player and let the routing law decide."""
    import recall_optout as ro
    N = ro.N
    b, f, g, h, n, p = [v[0].numpy() for v in ro.settings(theta[None])]
    cell = (p < 0.5) & (n < 0.5)
    batches = [torch.tensor([10 ** 8 + 1000 * seed + 31 * s + i] * 1024) for i in range(8)]
    base = []
    for bt in batches:
        F, y = task.features(theta[None], bt)
        base.append((F[0], y))
    free = np.flatnonzero(~owned)
    cols = lambda players: [3 * j + k for j in players for k in range(3)]
    losses = [practice_loss(F[:, cols(free)], y, ro.LAM) for F, y in base]
    tol = 3 * float(np.std(losses))
    F0, y0 = base[0]
    ref = losses[0]
    # HELPS_NOW, redefined for redundant memory: removing one of many cells that hold the same
    # symbol never raises the loss, so "remove it and see" claims nothing. Instead: can this
    # player ON ITS OWN tell the current skill's symbols apart, clearly above chance?
    # (held-out accuracy of a readout on its own 3 coordinates > 1/8 + 3 standard errors)
    half = len(F0) // 2
    se = float(np.sqrt(0.125 * 0.875 / (len(F0) - half)))
    helps_now = np.zeros(N, bool)
    solo = np.zeros(N)
    Y = torch.eye(8)[torch.from_numpy(y0)]
    for j in free:
        Z = F0[:, 3 * j:3 * j + 3]
        Z = torch.cat([(Z - Z[:half].mean(0)) / (Z[:half].std(0) + 1e-6), torch.ones(len(Z), 1)], 1)
        W = torch.linalg.solve(Z[:half].T @ Z[:half] + 1e-3 * torch.eye(4), Z[:half].T @ Y[:half])
        solo[j] = float(((Z[half:] @ W).argmax(1).numpy() == y0[half:]).mean())
        helps_now[j] = solo[j] > 0.125 + 3 * se
    ablation = sum(practice_loss(F0[:, cols(free[free != j])], y0, ro.LAM) - ref > tol for j in free[:8])
    helps_old = np.zeros(N, bool)
    for j in free:                              # old readouts read only owned players: measure, don't assume
        helps_old[j] = any(j in r["players"] for r in readouts)
    acts = np.array([ROUTE[int(owned[j]) | (int(cell[j]) << 1) | (int(helps_now[j]) << 2) | (int(helps_old[j]) << 3)
                           | (1 << 4) | (int((~owned).sum() < max(1, sum(len(r["players"]) for r in readouts[-1:]))) << 5)]
                     for j in range(N)])
    return acts, dict(cells=int(cell[free].sum()), helps_now=int(helps_now[free].sum()), tol=tol,
                      old_style_helps_in_first8=int(ablation), best_solo=float(solo[free].max()),
                      alarms=int(helps_old.sum()), keep_on_free=int((acts[free] == KEEP).sum()))


def evaluate(theta, s, players, seed, readout=None):
    """Stream the skill's 3,000 test-protocol episodes; fit a readout on `players` (or apply `readout`)."""
    import memory_jar as mj
    import recall_optout as ro
    import recall_test as rt
    X, y = skill_episodes(s)(rt.TRAIN + rt.VAL + rt.TEST, D, 10 ** 7 + 1000 * seed + D)
    st = [v.expand(rt.GAMES, ro.N) for v in ro.settings(theta[None])]
    jar = mj.MemoryJar(st, ro.RecallTask(D, seed).W_in, seed=seed)
    F = rt.stream_features(X, None, lambda h: jar.step(h).numpy())
    F = F[:, [3 * j + k for j in players for k in range(3)]]
    tr, va, te = slice(0, rt.TRAIN), slice(rt.TRAIN, rt.TRAIN + rt.VAL), slice(rt.TRAIN + rt.VAL, None)
    if readout is None:
        mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-6
        Z = np.hstack([(F - mu) / sd, np.ones((len(F), 1))])
        best = None
        for lam in (1e-2, 1, 100, 1e4):
            W = np.linalg.solve(Z[tr].T @ Z[tr] + lam * np.eye(Z.shape[1]), Z[tr].T @ np.eye(8)[y[tr]])
            v = ((Z[va] @ W).argmax(1) == y[va]).mean()
            if best is None or v > best[0]:
                best = (v, W)
        readout = dict(mu=mu, sd=sd, W=best[1], players=list(players))
    Z = np.hstack([(F[te] - readout["mu"]) / readout["sd"], np.ones((len(F[te]), 1))])
    return float(((Z @ readout["W"]).argmax(1) == y[te]).mean()), readout


def run_seed(seed, skills=SKILLS):
    torch.set_num_threads(1)
    ro, rt = setup()
    t0 = time.time()
    theta, owned, readouts, log = ro.theta0(), np.zeros(ro.N, bool), [], []
    for s in range(skills):
        theta, task = train_skill(s, seed, theta, owned)
        acts, facts = consolidate(task, theta, owned, readouts, seed, s)
        claimed = np.flatnonzero(acts == CLAIM)
        owned = owned | (acts == CLAIM)
        acc_new, r = evaluate(theta, s, claimed, seed) if len(claimed) else (0.125, None)
        readouts.append(r if r else dict(players=[]))
        old = [evaluate(theta, k, readouts[k]["players"], seed, readouts[k])[0] if readouts[k]["players"] else float("nan")
               for k in range(s)]
        entry = dict(seed=seed, skill="ABC"[s], new=acc_new, old={"ABC"[k]: v for k, v in enumerate(old)},
                     claimed=len(claimed), owned_total=int(owned.sum()), secs=round(time.time() - t0), **facts)
        log.append(entry)
        print("  " + json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in entry.items()}), flush=True)
        json.dump(log, open(f"{OUT}/seed{seed}.json", "w"))
    torch.save(theta, f"{OUT}/jar_seed{seed}.pt")
    return log


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    seeds = [int(a) for a in sys.argv[2:]] or [61, 62, 63]
    skills = int(os.environ.get("SKILLS_TO_RUN", SKILLS))
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as pool:
        logs = pool.starmap(run_seed, [(s, skills) for s in seeds])
    print("\nsummary (test recall; old skills with their ORIGINAL readouts)")
    for log in logs:
        for e in log:
            olds = "  ".join(f"{k} {100 * v:.1f}%" for k, v in e["old"].items())
            print(f"  seed {e['seed']} after {e['skill']}: new skill {100 * e['new']:.1f}% | old: {olds or '-'} | "
                  f"claimed {e['claimed']}, owned {e['owned_total']}/64, alarms {e['alarms']}")
