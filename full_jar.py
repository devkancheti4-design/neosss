"""THE FULL JAR: the jar's own laws at jar level, the cell laws inside every cell (user's design, 2026-10-11).

JAR LEVEL (the four jar laws, exact tables):
  memory law   (memory.c)   4 memory dots hold the id of the world the jar is in. At a world change the
                            body raises MARK (ASK = 0): loaded dots CLEAR; the next episodes (RECENT,
                            the symbol buffered for k = 4 episodes, the law's precondition) they TAKE the
                            new id and then HOLD it; every other episode ASK = 1 reads it. The dots are
                            held symbolically (no 3D game physics here): DRIFTED, NEARFREE, NOISY are 0.
  routing law  (routing.c)  at the end of a world (CONSOLIDATE) every cell and the controller measure
                            OWNED, CELL, HELPS_NOW, HELPS_OLD, CONSOLIDATE, POOL_LOW, STALLED, CLAIMED.
                            CLAIM makes them the world's own; KEEP holds owned players bit for bit:
                            an owned cell is PROTECTED for every cell law and answers only in its world.
  dot law + direction law v2 (dot.c, direction_v2.c)
                            a swarm of 16 dots searches the world's controller theta (a linear policy:
                            scores = W z + b, act = the best score) without gradients, as jar_dir2.py does,
                            but each dot's loss is IMAGINED: the controller is rolled H steps through
                            the cells' own rules (no extra flights).
CELL LEVEL (every cell, exact tables): concept law (its situation), rule law (one rule cell per push:
what that push does in this situation), relate law (links), ultimate law v2 (proof, sleep, wake).
WORLDS: a world cell (concept law, over the mean reading of an episode's first 10 steps) recognizes the
world; an outcome alarm (after 30 episodes in a world, the mean of the last 10 returns falls 3 standard
errors below the up-to-100 before them) also marks a change. It is measured robustly: by the success
rate (binomial, 3 standard errors) when the world's earlier success rate is at least 1/2, otherwise by the
median return (3 standard errors from the median absolute deviation). A world that returns with
the same signature (calm air after crosswinds, the plain maze after the reversed one) is found by a
PROBE: every 20 episodes in a world that has an older world of the same signature, one episode is
flown as that older world (its owned cells and controller answer); if that episode's return beats the
mean of the current world's last 10 by 3 standard errors, the older world is recalled. On a change the jar first tries the known worlds with the same signature,
most recent first (its owned cells and controller answer for 3 episodes; kept if the median of those
returns lies within 3 spreads of that world's own typical returns, its band), else it opens a new world.
A signature change must persist for 3 episodes in a row.
ACTING: the best awake cell (own world or unowned) answers with its own action. A newborn cell (no
action yet) explores at random, unless the controller's imagined next step lands on a cell whose record
is better than the present cell's (it imagines progress); then the controller's push is taken. (In smoke runs, letting the controller overrule a cell's
action by one-step imagination collapsed the maze; ABLATE=overrule restores that variant.) A cell's value: (episodes that ended in SUCCESS within K steps after it -
those that ended in FAILURE) / visits. Newborn cells take their first credited move (from either).
"""
from collections import deque

import numpy as np
import torch

import concept_jar as cj
import jar_dir2 as j2
import jar_law as jl
import memory_jar as mj
import relate_jar as rj
import routed as rd
import rule_jar as rl
import ultimate_law as ul

CON, RULE, WHEN, WHERE = cj.CON.numpy(), rl.RULE.numpy(), jl.TABLE.numpy(), j2.WHERE.numpy()
MEM, ROUTE = mj.MEM.numpy(), np.array(rd.ROUTE)
ACTS = ("PASS", "REINFORCE", "HOLD", "SWITCH", "SHELVE", "WAKE", "RELEASE")


class JarSearch:
    """The jar's swarm under the dot law (WHEN) and direction law v2 (WHERE), as jar_dir2.run_jar_dir2,
    kept alive between calls; loss(X) gives the 16 dots' losses."""

    def __init__(self, theta0, speed, seed, players=16, lead=3.0, friction=0.8):
        self.g = torch.Generator().manual_seed(seed)
        self.P, self.speed, self.lead, self.fr = players, speed, lead, friction
        d = theta0.numel()
        self.d = d
        self.x = theta0[None].repeat(players, 1) + speed * self.rnd(players) * torch.rand(players, 1, generator=self.g)
        self.v = torch.zeros_like(self.x)
        self.last_move = torch.zeros_like(self.x)
        self.step_len = torch.full((players,), float(speed))
        self.L = None
        self.free, self.t, self.runs = 0, 0, 0
        self.stale = torch.zeros(players, dtype=torch.long)
        self.caught, self.reseeded = torch.zeros(players, dtype=torch.long), torch.zeros(players, dtype=torch.long)
        self.rel_prev = torch.full((players,), float("-inf"))
        self.wins, self.jumps = [], []
        self.est_dir, self.est_ok = torch.zeros(d), False
        self.lanes, self.steps = torch.zeros(6, dtype=torch.long), torch.zeros(3, dtype=torch.long)
        self.when = torch.zeros(5, dtype=torch.long)

    def unit(self, v):
        return v / (v.norm(dim=-1, keepdim=True) + 1e-12)

    def rnd(self, n):
        return self.unit(torch.randn(n, self.d, generator=self.g))

    def best(self):
        return self.x[self.free].clone()

    def step(self, loss):
        P, speed, unit = self.P, self.speed, self.unit
        if self.L is None:
            self.L = torch.as_tensor(loss(self.x), dtype=torch.float32)
            self.best_L = self.L.clone()
            self.free = int(self.L.argmin())
            return
        x, v, L, free = self.x, self.v, self.L, self.free
        self.t += 1
        rel = L - L[free]
        near = (x - x[free]).norm(dim=1) < 2 * speed
        near[free] = False
        when_bits = ((rel < 0).long() | ((self.stale >= j2.K).long() << 1)
                     | (((self.caught > 0) | (L <= L.min() * 1.02 if L.min() > 0 else L <= L.min() * 0.98)).long() << 2)
                     | (torch.tensor(bool(L.max() - L.min() < 0.02 * abs(float(L.mean())))).long().expand(P) << 3)
                     | ((v.norm(dim=1) >= 0.99 * self.step_len).long() << 4) | (near.long() << 5)
                     | (torch.tensor(int(near.sum()) >= 3).long().expand(P) << 6) | ((self.reseeded > 0).long() << 7))
        act = torch.from_numpy(WHEN[when_bits.numpy()])
        act[free] = -1
        self.when += torch.bincount(act[act >= 0], minlength=5)
        winners = (act == jl.PROMOTE).nonzero()[:, 0]
        promoted = bool(len(winners))
        if promoted:
            new = int(winners[L[winners].argmin()])
            self.jumps = (self.jumps + [x[new] - x[free]])[-2:]
            act[free] = jl.PREDICT
            act[new] = -1
            self.caught[new] += 1
            free = new
            act[winners[winners != new]] = jl.PREDICT
        self.wins = (self.wins + [promoted])[-j2.K:]
        winning = sum(self.wins) * 5 >= j2.K
        confirmed = len(self.jumps) == 2 and float(unit(self.jumps[0][None])[0] @ unit(self.jumps[1][None])[0]) > 0
        spread = bool(L.max() - L.min() > 1e-3 * abs(float(L.min())))
        improved = rel < self.rel_prev
        where_bits = (improved.long() | (torch.tensor(winning).long().expand(P) << 1) | (torch.tensor(self.est_ok).long().expand(P) << 2)
                      | (torch.tensor(spread).long().expand(P) << 3) | ((self.stale >= j2.K).long() << 4) | (near.long() << 5)
                      | (torch.tensor(confirmed).long().expand(P) << 6))
        wact = torch.from_numpy(WHERE[where_bits.numpy()])
        lane, stp = wact // 3, wact % 3
        aim = act == jl.PREDICT
        self.lanes += torch.bincount(lane[aim], minlength=6)
        self.steps += torch.bincount(stp[aim], minlength=3)
        heading = x[free] + self.lead * v[free]
        cand = torch.zeros(6, P, self.d)
        cand[j2.CHASE] = unit(heading[None] - x)
        cand[j2.WINNER] = unit(self.jumps[-1][None]).expand(P, self.d) if self.jumps else cand[j2.CHASE]
        cand[j2.PAIRED] = self.est_dir[None].expand(P, self.d) if self.est_ok else cand[j2.CHASE]
        nb = torch.cdist(x, x).topk(5, largest=False).indices[:, 1:]
        cand[j2.CONTRAST] = unit(((L[:, None] - L[nb])[..., None] * (x[nb] - x[:, None])).sum(1))
        cand[j2.REPEAT] = torch.where(improved, 1.0, -1.0)[:, None] * unit(self.last_move)
        mean_dir = unit(v.mean(0)[None])[0]
        z = self.rnd(P)
        cand[j2.EXPLORE] = unit(z - (z @ mean_dir)[:, None] * mean_dir[None])
        chosen = cand[lane, torch.arange(P)]
        self.step_len = torch.where(aim, (self.step_len * j2.MULT[stp]).clamp(0.02 * speed, 20 * speed), self.step_len)
        acc = torch.zeros_like(x)
        acc[aim] = self.step_len[aim, None] * chosen[aim]
        away = x[free][None] - (x + self.lead * v)
        dd = away.norm(dim=1, keepdim=True) + 1e-12
        w = away / dd * torch.exp(-dd / (5 * speed))
        w[free] = 0
        acc[free] = 0.6 * speed * unit(w.sum(0)[None])[0] + 0.4 * speed * self.rnd(1)[0]
        v = self.fr * v + acc
        again = act == jl.RESTART
        if again.any():
            n = int(again.sum())
            x[again] = x[free][None] + speed * self.rnd(n) * torch.rand(n, 1, generator=self.g)
            v[again] = speed * self.rnd(n)
            self.reseeded[again], self.stale[again], self.best_L[again] = j2.K + 1, 0, float("inf")
            self.step_len[again] = speed
        top = self.step_len.clone()[:, None]
        top[free] = 1.5 * speed
        v = v * torch.clamp(top / (v.norm(dim=1, keepdim=True) + 1e-12), max=1.0)
        old = x.clone()
        x = x + v
        hunters = torch.tensor([j for j in range(P) if j != free])
        probes = hunters[torch.randperm(len(hunters), generator=self.g)[:2 * j2.PAIRS]]
        zs = self.rnd(j2.PAIRS)
        x[probes[:j2.PAIRS]] = x[free][None] + speed * zs
        x[probes[j2.PAIRS:]] = x[free][None] - speed * zs
        v[probes] = 0
        self.last_move = x - old
        L = torch.as_tensor(loss(x), dtype=torch.float32)
        self.runs += P
        dpair = L[probes[:j2.PAIRS]] - L[probes[j2.PAIRS:]]
        est = (dpair[:, None] * zs).sum(0) / (2 * j2.PAIRS * speed)
        self.est_dir = -unit(est[None])[0]
        self.est_ok = int(max((dpair > 0).sum(), (dpair < 0).sum())) >= 3
        better = L < self.best_L
        self.best_L = torch.minimum(self.best_L, L)
        self.stale = torch.where(better, torch.zeros_like(self.stale), self.stale + 1)
        self.reseeded = (self.reseeded - 1).clamp(min=0)
        self.rel_prev = rel.clone()
        self.rel_prev[again] = float("-inf")
        self.rel_prev[probes] = float("-inf")
        self.x, self.v, self.L, self.free = x, v, L, free


class FullJar:
    name = "full_jar"

    def __init__(self, rng, D, A, cap, rho, code=None, raw=None, Draw=None, eps=0.1, rho_r=0.8, K=20, seed=0,
                 rho_w=0.5, H=10, M=8, search_steps=3, speed=0.3, code_batch=None, scale=None, ablate=(),
                 ctl_mode="gate", think=1):
        self.rng, self.D, self.nA, self.cap, self.rho, self.eps, self.rho_r, self.K = rng, D, A, cap, rho, eps, rho_r, K
        self.code = code or (lambda s: s)
        self.raw = raw or (lambda s: s)
        self.Dr = Draw or D
        self.code_batch = code_batch or (lambda Sb: np.stack([self.code(v) for v in Sb]))
        self.scale = scale if scale is not None else 1.0
        self.credit_w = {}
        self.ablate = set(ablate)                        # for diagnosis only: "overrule", "alarm", "worlds"
        self.ctl_mode, self.think = ctl_mode, think      # version 1: "gate", 1
        self.H, self.M, self.search_steps, self.speed, self.seed = H, M, search_steps, speed, seed
        z = lambda dt=float: np.zeros(cap, dtype=dt)
        # ---- cells
        self.P, self.U, self.n, self.com = np.zeros((cap, D)), np.zeros((cap, D), dtype=np.float32), z(), z(bool)
        self.R, self.nr, self.rcom = np.zeros((cap, A, self.Dr)), np.zeros((cap, A)), np.zeros((cap, A), dtype=bool)
        self.links = rj.Links(cap, L=8, fade=50, fade_mode="own")
        self.action, self.credit, self.fails = np.full(cap, -1), z(int), z(int)
        self.verified, self.dormant = z(bool), z(bool)
        self.hist = [deque(maxlen=2) for _ in range(cap)]
        self.watch = [deque(maxlen=2) for _ in range(cap)]
        self.failed = [set() for _ in range(cap)]
        self.visits, self.goodn, self.badn = z(), z(), z()
        self.owner = np.full(cap, -1)                    # routing: the world that owns the cell
        self.claimed = z(bool)
        # ---- worlds and the jar's laws
        self.wcells = cj.ConceptPool(64, D, rho_w)
        self.worlds = []                                 # dicts: sig (world cell), theta (owned controller), record
        self.mem_loaded = np.zeros(4, dtype=bool)
        self.mem_held = np.full(4, -1)
        self.mem_buffer, self.mem_recent = -1, 99
        self.cur = -1
        self.trial = None                                # (candidate worlds left, episodes tried) during recall
        self.probe = None                                # (older world flown, world to come back to)
        self.returns = []
        self.wreturns = []
        self.search = None
        self.buf = deque(maxlen=500)
        self.acts = np.zeros(7, dtype=int)
        self.mem_acts, self.route_acts = np.zeros(5, dtype=int), np.zeros(4, dtype=int)
        self.chosen_by = np.zeros(4, dtype=int)          # cell agreed / cell by imagination / controller by imagination / controller alone
        self.marks, self.recalls = 0, 0
        self.events = []                                 # (episode, event, world) for the record
        self.sig_run = 0
        self.new_episode()

    # ------------------------------------------------------------------ worlds: memory and routing laws
    def _theta0(self):
        return torch.from_numpy(self.rng.normal(0, 0.1, self.nA * (self.Dr + 1))).float()

    def _memory(self, mark, ask, symbol):
        if mark:
            self.mem_buffer, self.mem_recent = symbol, 0
        recent = self.mem_recent < 4
        for j in range(4):
            bits = int(mark) | (int(ask) << 1) | (1 << 2) | (int(self.mem_loaded[j]) << 3) | (int(recent) << 7)
            a = int(MEM[bits])
            self.mem_acts[a] += 1
            if a == mj.CLEAR:
                self.mem_loaded[j], self.mem_held[j] = False, -1
            elif a == mj.TAKE:
                self.mem_loaded[j], self.mem_held[j] = True, self.mem_buffer
        self.mem_recent += 1
        held = self.mem_held[self.mem_loaded]
        return int(np.bincount(held).argmax()) if len(held) else self.mem_buffer

    def _consolidate(self):
        """The routing law at the end of world self.cur, for every cell and for the controller."""
        w = self.cur
        if w < 0:
            return
        free = int((~self.com).sum())
        for i in np.flatnonzero(self.com).tolist():
            owned = self.owner[i] >= 0
            cell = self.action[i] >= 0
            helps = bool(self.verified[i]) and not owned and self.credit_w.get(i, 0) > 0
            bits = int(owned) | (int(cell) << 1) | (int(helps) << 2) | (1 << 4) | (int(free < 16) << 5) | (int(self.claimed[i]) << 7)
            a = int(ROUTE[bits])
            self.route_acts[a] += 1
            if a == rd.CLAIM:
                self.owner[i], self.claimed[i] = w, True
            elif a == rd.FREE:
                self.claimed[i] = False
        if self.search is not None:
            rets = self.wreturns[-20:]
            base = self.worlds[w].get("random_mean")
            helps = len(rets) >= 5 and base is not None and np.mean(rets) > base + 3 * np.std(rets) / np.sqrt(len(rets))
            bits = int(self.worlds[w]["theta"] is not None) | (1 << 1) | (int(helps) << 2) | (1 << 4)
            a = int(ROUTE[bits])
            self.route_acts[a] += 1
            if a == rd.CLAIM:
                self.worlds[w]["theta"] = self.search.best()

    def _enter(self, w, fresh):
        self.cur = w
        self.wreturns, self.wsucc = [], []
        self.credit_w = {}
        th = self.worlds[w]["theta"]
        self.search = JarSearch(th.clone() if th is not None else self._theta0(), self.speed, self.seed + 7 * w)
        self.controller = th.clone() if th is not None else self.search.best()

    def _world_start(self, sig):
        """Called with the signature of the episode's first readings. Returns nothing; sets self.cur."""
        xn = sig / (np.linalg.norm(sig) + 1e-12)
        pool = self.wcells
        before = int(pool.com.sum())
        pool.present(torch.from_numpy(sig.astype(np.float32)))
        idx = pool.com.nonzero().flatten()
        wc = int(idx[int(torch.argmax(pool.U[idx] @ torch.from_numpy(xn.astype(np.float32))))])
        alarm = False
        if self.cur >= 0 and self.trial is None and len(self.wreturns) >= 30 and "alarm" not in self.ablate:     # the outcome alarm (a jar fact)
            last, before = self.wreturns[-10:], self.wreturns[-110:-10]
            sl, sb = self.wsucc[-10:], self.wsucc[-110:-10]
            p = float(np.mean(sb))
            if p >= 0.5:                                  # worlds with successes: the success rate (binomial)
                alarm = sum(sl) < 10 * p - 3 * np.sqrt(10 * p * (1 - p) + 1e-9) - 1e-9
            else:                                         # otherwise the median return (robust to rare long tails)
                mad = 1.4826 * float(np.median(np.abs(np.array(before) - np.median(before)))) + 1e-9
                alarm = np.median(last) < np.median(before) - 3 * 1.25 * mad / np.sqrt(10)
        if "worlds" in self.ablate and self.cur >= 0:
            wc = self.worlds[self.cur]["sig"]
        if self.cur >= 0 and wc != self.worlds[self.cur]["sig"]:
            self.sig_run += 1                             # a signature change must persist 3 episodes
        else:
            self.sig_run = 0
        changed = self.cur < 0 or self.sig_run >= 3 or alarm
        if changed:
            self.sig_run = 0
        if self.trial is not None:                        # trying a known world after a change
            cands, tried = self.trial
            if len(self.wreturns) >= 3:
                wd = self.worlds[self.cur]
                band = wd.get("band")                     # the world's own typical returns: (median, spread)
                if band is not None and abs(np.median(self.wreturns[-3:]) - band[0]) <= 3 * band[1]:
                    self.trial = None                     # recalled
                    self.recalls += 1
                    self.events.append((len(self.returns), "recalled", self.cur))
                    return
                if cands:
                    self._enter(cands.pop(0), False)
                    self.trial = (cands, 0)
                    return
                self.trial = None
                self._new_world(wc)
                return
            return
        if self.probe is not None:                        # the probe episode just flown
            k, back = self.probe
            self.probe = None
            r = self.returns[-1]
            mine = self.worlds[back]["probe_base"]
            if mine is not None and r > mine[0] + 3 * mine[1]:
                self.marks += 1
                self.recalls += 1
                self.events.append((len(self.returns), "probe recalled", k))
                self.cur = back
                self._consolidate()
                self._memory(True, False, k)
                self._enter(k, False)
                return
            self.cur = back
            self.search, self.controller, self.wreturns, self.credit_w, self.wsucc = self.saved
        if not changed:
            self._memory(False, True, self.cur)
            sib = [k for k in range(self.cur) if self.worlds[k]["sig"] == self.worlds[self.cur]["sig"]
                   and (self.worlds[k]["theta"] is not None or (self.owner == k).any())]
            if sib and len(self.wreturns) >= 20 and len(self.wreturns) % 20 == 0:
                last = self.wreturns[-10:]
                self.worlds[self.cur]["probe_base"] = (float(np.mean(last)), float(np.std(last) + 1e-9) / np.sqrt(10))
                self.saved = (self.search, self.controller, self.wreturns, self.credit_w, self.wsucc)
                k = sib[-1]
                self.probe = (k, self.cur)
                self.cur = k
                th = self.worlds[k]["theta"]
                self.controller = th.clone() if th is not None else self.controller
            return
        self.marks += 1
        self.events.append((len(self.returns), "alarm" if alarm else "signature", self.cur))
        self._consolidate()
        cands = [k for k in range(len(self.worlds) - 1, -1, -1) if self.worlds[k]["sig"] == wc and k != self.cur
                 and (self.worlds[k]["theta"] is not None or (self.owner == k).any())]
        if cands:
            k = cands.pop(0)
            self._memory(True, False, k)
            self._enter(k, False)
            self.trial = (cands, 0)
            self.events.append((len(self.returns), "trying", k))
        else:
            self._new_world(wc)

    def _new_world(self, wc):
        self.events.append((len(self.returns), "new world", len(self.worlds)))
        self.worlds.append({"sig": wc, "theta": None, "record": None, "random_mean": None, "probe_base": None, "band": None})
        w = len(self.worlds) - 1
        self._memory(True, False, w)
        self._enter(w, True)

    # ------------------------------------------------------------------ cells: the concept law
    def _usable(self):
        """Cells that may answer in the current world: awake, committed, own world or unowned."""
        return self.com & ~self.dormant & ((self.owner < 0) | (self.owner == self.cur))

    def _protected(self):
        return self.owner >= 0

    def _perceive(self, x, xn):
        aw = self.com & ~self.dormant & ((self.owner < 0) | (self.owner == self.cur))
        sims = np.full(self.cap, -np.inf, dtype=np.float32)
        idx = np.flatnonzero(aw)
        if len(idx):
            sims[idx] = self.U[idx] @ xn
        w = int(np.argmax(sims)) if len(idx) else -1
        res = sims >= self.rho
        free = np.flatnonzero(~self.com)
        bits = 1 | (aw.astype(int) << 1) | (res.astype(int) << 3)
        if w >= 0:
            bits[w] |= 1 << 2
        if len(free):
            bits[free[0]] |= 1 << 6
        bits |= int(not res.any()) << 7
        act = CON[bits]
        act = np.where(self.verified | self.dormant | self._protected(), cj.HOLD, act)
        if w >= 0 and act[w] == cj.LEARN:
            self.n[w] += 1
            self.P[w] += (x - self.P[w]) / self.n[w]
            self.U[w] = self.P[w] / (np.linalg.norm(self.P[w]) + 1e-12)
        for j in np.flatnonzero(act == cj.RECRUIT).tolist():
            self._born(j, x, xn)
            sims[j] = 1.0
            w = j
        return sims, (w if w >= 0 and sims[w] >= self.rho else -1)

    def _born(self, j, x, xn):
        self.P[j], self.U[j], self.n[j], self.com[j] = x, xn, 1, True
        self.action[j] = -1
        self.credit[j] = self.fails[j] = 0
        self.verified[j] = self.dormant[j] = self.claimed[j] = False
        self.owner[j] = -1
        self.hist[j].clear(); self.watch[j].clear(); self.failed[j] = set()
        self.R[j], self.nr[j], self.rcom[j] = 0, 0, False
        self.visits[j] = self.goodn[j] = self.badn[j] = 0
        self.links.tgt[j], self.links.w[j], self.links.unused[j] = -1, 0.0, 0

    def _value(self, c):
        return (self.goodn[c] - self.badn[c]) / (self.visits[c] + 1.0)

    # ------------------------------------------------------------------ imagination: the cells' rules
    def _cells_of(self, Z):
        """Awake usable cells for imagined raw readings Z (n, Dr): (cell index or -1)."""
        X = self.code_batch(np.asarray(Z) * self.scale).astype(np.float32)
        Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
        us = np.flatnonzero(self._usable())
        if not len(us):
            return np.full(len(Z), -1)
        S = Xn @ self.U[us].T
        k = S.argmax(1)
        return np.where(S[np.arange(len(Z)), k] >= self.rho, us[k], -1)

    def _policy(self, theta, Z):
        W = theta.reshape(self.nA, self.Dr + 1)
        return (np.asarray(Z) @ W[:, :-1].T + W[:, -1]).argmax(-1)

    def imagined_loss(self, X):
        Th = X.numpy()
        starts = np.array([self.buf[i] for i in self.rng.integers(len(self.buf), size=self.M)])
        P = len(Th)
        Z = np.repeat(starts[None], P, 0).reshape(P * self.M, self.Dr)
        alive = np.ones(P * self.M, dtype=bool)
        cost = np.zeros(P * self.M)
        for h in range(self.H):
            idx = np.flatnonzero(alive)
            if not len(idx):
                break
            c = self._cells_of(Z[idx])
            Wt = Th[idx // self.M].reshape(len(idx), self.nA, self.Dr + 1)
            a = (np.einsum("nad,nd->na", Wt[:, :, :-1], Z[idx]) + Wt[:, :, -1]).argmax(1)
            ok = (c >= 0)
            ok[ok] &= self.rcom[c[ok], a[ok]] & (self.nr[c[ok], a[ok]] >= 3)      # the rule law: CONFIRMED
            Z2 = Z[idx].copy()
            Z2[ok] = Z[idx][ok] + self.R[c[ok], a[ok]]
            c2 = np.full(len(idx), -1)
            if ok.any():
                c2[ok] = self._cells_of(Z2[ok])                                   # LANDS
            land = ok & (c2 >= 0)
            cost[idx[land]] -= (self.goodn[c2[land]] - self.badn[c2[land]]) / (self.visits[c2[land]] + 1.0)
            alive[idx[~land]] = False
            Z[idx[land]] = Z2[land]
        return cost.reshape(P, self.M).mean(1)

    # ------------------------------------------------------------------ an episode
    def new_episode(self):
        self.t = 0
        self.keys, self.answered, self.would, self.seq, self.explored, self.trace = [], {}, {}, [], {}, []
        self.sig, self.started, self.pending = [], False, None

    def act(self, s, explore=True):
        x = self.code(s).astype(np.float32)
        z = self.raw(s).astype(np.float64)
        xn = x / (np.linalg.norm(x) + 1e-12)
        if not self.started:
            self.sig.append(x)
            if len(self.sig) == 1 and self.cur < 0:
                pass
        if not self.started and (len(self.sig) >= 10):
            self._world_start(np.mean(self.sig, 0))
            self.started = True
        if self.cur < 0:                                  # before the first world is known: explore
            self.t += 1
            self.keys.append(x.tobytes())
            self.trace.append(-1)
            self.buf.append(z)
            return int(self.rng.integers(self.nA))
        t = self.t
        self.t += 1
        self.keys.append(x.tobytes())
        self.buf.append(z)
        sims, c = self._perceive(x, xn)
        self.trace.append(c)
        if c >= 0:
            self.visits[c] += 1
        di = np.flatnonzero(self.com & self.dormant & ((self.owner < 0) | (self.owner == self.cur)))
        if len(di):
            ds = self.U[di] @ xn
            ok = ds >= max(self.rho, float(sims.max()) if np.isfinite(sims.max()) else -np.inf)
            if ok.any():
                self.would.setdefault(int(di[np.flatnonzero(ok)[0]]), []).append(t)
        self.pending = (c, z, None)
        if explore and self.rng.random() < self.eps:
            a = int(self.rng.integers(self.nA))
            self.pending = (c, z, a)
            return a
        a_ctl = int(self._policy(self.controller.numpy(), z))
        if self.think > 1 and c >= 0 and self.action[c] >= 0:
            cand = np.flatnonzero(sims >= self.rho)
            cand = cand[np.argsort(-sims[cand], kind="stable")][: self.think]
            cand = cand[self.action[cand] >= 0]
            best, bscore = c, None
            for k in cand.tolist():
                a_k = int(self.action[k])
                score = 0.0
                if self.rcom[k, a_k] and self.nr[k, a_k] >= 3:
                    land = self._cells_of(np.array([z + self.R[k, a_k]]))[0]
                    score = float(self.credit[land] - self.fails[land]) if land >= 0 else 0.0
                if bscore is None or score > bscore:
                    best, bscore = k, score
            c = best
        a_cell = int(self.action[c]) if c >= 0 and self.action[c] >= 0 else -1
        if a_cell < 0:
            # a newborn cell explores, unless the controller's imagined next step lands on a cell with a good record
            good = False
            if self.ctl_mode == "half":
                good = self.rng.random() < 0.5
            elif self.ctl_mode == "gate" and c >= 0 and self.rcom[c, a_ctl] and self.nr[c, a_ctl] >= 3:
                k = self._cells_of(np.array([z + self.R[c, a_ctl]]))[0]
                good = k >= 0 and self._value(k) > self._value(c)          # the imagined next situation is better than this one
            a = a_ctl if good else int(self.rng.integers(self.nA))
            self.chosen_by[3 if good else 0] += 0 if not good else 1
            if c >= 0:
                self.explored.setdefault(c, []).append((t, a))
            self.pending = (c, z, a)
            return a
        if "overrule" not in self.ablate:                # final design: a cell's own action is never overruled
            a_ctl = a_cell
        if a_cell == a_ctl:
            self.chosen_by[0] += 1
            pick = "cell"
        else:
            v = []
            for a in (a_cell, a_ctl):
                if self.rcom[c, a] and self.nr[c, a] >= 3:
                    k = self._cells_of(np.array([z + self.R[c, a]]))[0]
                    v.append(self._value(k) if k >= 0 else None)
                else:
                    v.append(None)
            if v[1] is not None and (v[0] is None or v[1] > v[0]) and not (self.verified[c] and v[0] is not None and v[0] >= v[1]):
                pick = "ctl"
                self.chosen_by[2] += 1
            else:
                pick = "cell"
                self.chosen_by[1] += 1
        if pick == "cell":
            self.answered.setdefault(c, []).append((t, x))
            self.seq.append(c)
            self.pending = (c, z, a_cell)
            return a_cell
        self.pending = (c, z, a_ctl)
        return a_ctl

    def observe(self, s, a, r, s2, terminal):
        if self.pending is None:
            return
        c, z, _ = self.pending
        self.pending = None
        if c < 0 or self.owner[c] >= 0:                   # owned cells are kept: no rule learning
            return
        d = self.raw(s2).astype(np.float64) - z
        nd = np.linalg.norm(d)
        Rc = self.R[c, a]
        res = bool(self.rcom[c, a]) and nd > 0 and float(Rc @ d) / (np.linalg.norm(Rc) * nd + 1e-12) >= self.rho_r
        bits = 1 | (int(self.rcom[c, a]) << 1) | (1 << 3) | (int(res) << 4) | (int(self.nr[c, a] >= 3) << 5) | (int(not self.rcom[c, a]) << 7)
        act = int(RULE[bits])
        if act == rl.LEARN:
            self.nr[c, a] += 1
            self.R[c, a] += (d - self.R[c, a]) / self.nr[c, a]
        elif act == rl.RECRUIT:
            self.R[c, a], self.nr[c, a], self.rcom[c, a] = d, 1, True

    def end_episode2(self, R, success):
        T, tail = self.t, self.t - self.K
        prev = self.returns[-50:]
        self.returns.append(R)
        if self.cur >= 0:
            self.wreturns.append(R)
            self.wsucc.append(bool(success))
            wd = self.worlds[self.cur]
            if wd["random_mean"] is None and len(self.wreturns) == 1:
                wd["random_mean"] = R                      # the world's first episode: the jar knew nothing yet
            if len(self.wreturns) >= 5:
                m5 = float(np.mean(self.wreturns[-5:]))
                wd["record"] = m5 if wd["record"] is None else max(wd["record"], m5)
            if len(self.wreturns) >= 20 and self.trial is None and self.probe is None:
                last = np.array(self.wreturns[-20:])
                mad = 1.4826 * float(np.median(np.abs(last - np.median(last)))) + 1e-9
                wd["band"] = (float(np.median(last)), max(mad, 0.05 * abs(float(np.median(last))) + 1.0))
        better = len(prev) >= 5 and R > np.mean(prev) and R >= np.mean(prev) + 0.5 * np.std(prev)
        ep_credit = success or better
        failure = not success
        # cell values: what followed each cell within K steps
        for t, c in enumerate(self.trace):
            if c >= 0 and t >= tail:
                if failure:
                    self.badn[c] += 1
                else:
                    self.goodn[c] += 1
        last = {}
        for t, k in enumerate(self.keys):
            last[k] = t
        survive = set(last.values())
        prot = self._protected()
        for i in np.flatnonzero(self.com).tolist():
            dm = bool(self.dormant[i])
            if dm:
                el = i in self.would
                fa, cr, ex = el and failure, False, False
                st = fa and len(self.watch[i]) == 2 and all(h == "F" for h in self.watch[i])
            else:
                ts = [t for t, _ in self.answered.get(i, [])]
                el = bool(ts)
                fa = el and failure and any(t >= tail for t in ts)
                cr = el and ep_credit and any(t in survive and not (failure and t >= tail) for t in ts)
                st = fa and len(self.hist[i]) == 2 and all(h == "F" for h in self.hist[i])
                ex = el and len(self.failed[i] | ({int(self.action[i])} if fa else set())) >= self.nA
            bits = int(el) | (int(cr) << 1) | (int(fa) << 2) | (int(st) << 3) | (int(ex) << 4) \
                | (int(self.verified[i]) << 5) | (int(dm) << 6) | (int(prot[i]) << 7)
            a = int(ul.ULT2[bits])
            self.acts[a] += 1
            if dm:
                if a == ul.WAKE:
                    self.dormant[i] = False
                    self.watch[i].clear()
                elif el:
                    self.watch[i].append("F" if fa else "N")
                continue
            if a == ul.PASS and el:
                self.hist[i].append("F" if fa else "C" if cr else "N")
                if fa:
                    self.fails[i] += 1
                    self.failed[i].add(int(self.action[i]))
            elif a == ul.REINFORCE:
                self.credit[i] += 1
                self.credit_w[i] = self.credit_w.get(i, 0) + 1
                self.hist[i].append("C")
                self.failed[i].clear()
            elif a == ul.SWITCH:
                old = int(self.action[i])
                self.failed[i].add(old)
                self.fails[i] += 1
                self.hist[i].append("F")
                self.action[i] = next((old + k) % self.nA for k in range(1, self.nA) if (old + k) % self.nA not in self.failed[i])
            elif a == ul.SHELVE:
                self.dormant[i] = True
                self.watch[i].clear()
            elif a == ul.RELEASE:
                self._born(i, self.P[i], self.U[i])
                self.com[i] = False
            if self.credit[i] >= 5 and 4 * self.fails[i] <= self.credit[i]:
                self.verified[i] = True
        if ep_credit:
            for i, moves in self.explored.items():
                if not self.com[i] or self.action[i] >= 0 or self.owner[i] >= 0:
                    continue
                for t, a in reversed(moves):
                    if t in survive and not (failure and t >= tail):
                        self.action[i] = a
                        break
        self.links.protect = torch.from_numpy(self._protected() | self.verified)[:, None].expand(-1, self.links.tgt.shape[1]).clone()
        for k in range(0, len(self.seq) - 1, 4):
            win = [c for c in self.seq[k:k + 5] if self.com[c]]
            if len(win) >= 2:
                self.links.window(win)
        # the jar's search, in imagination, then the controller for the next episode
        if self.cur >= 0 and len(self.buf) >= self.M:
            for _ in range(self.search_steps):
                self.search.step(self.imagined_loss)
            th = self.worlds[self.cur]["theta"]
            if th is None:
                self.controller = self.search.best()
            else:
                both = torch.stack([th, self.search.best()])
                self.controller = both[int(np.argmin(self.imagined_loss(both)))]
        self.new_episode()

    def stats(self):
        return {"cells": int(self.com.sum()), "dormant": int(self.dormant.sum()), "verified": int(self.verified.sum()),
                "owned_cells": int((self.owner >= 0).sum()), "worlds": len(self.worlds), "marks": self.marks, "recalls": self.recalls,
                "world_sequence_note": "ids of worlds opened in order", "rules_confirmed": int((self.rcom & (self.nr >= 3)).sum()),
                "links": int((self.links.tgt >= 0).sum()), "acts": dict(zip(ACTS, self.acts.tolist())),
                "memory_acts_FOLLOW_HOLD_CLEAR_TAKE_RELEASE": self.mem_acts.tolist(),
                "routing_acts_TUNE_KEEP_CLAIM_FREE": self.route_acts.tolist(),
                "chosen_agree_cell_ctl_ctlalone": self.chosen_by.tolist(),
                "search_when_RESTART_DRIFT_PREDICT_x_PROMOTE": (self.search.when.tolist() if self.search else None),
                "owned_controllers": sum(w["theta"] is not None for w in self.worlds), "world_events": self.events}
