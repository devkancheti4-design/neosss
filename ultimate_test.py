"""The Blind Sandbox Grid with THE ULTIMATE LAW (prompts/ultimate_law_prompt.md; law dotlaw/originals/ultimate.c;
predictions PREDICTIONS_ultimate.md).   SEED=0 python3 ultimate_test.py [control]   (SMOKE=1: short days)
Stream: the five days of the prompt's K1-K7 (Day 1 maze, Day 2 arm, Day 3 noisy arm, Day 4 reversed
maze, Day 5 the normal maze again), 20,000 steps each; "control": the Day 1 maze alone for 80,000 steps.
World: sandbox_env.py. Q-learning and random (sandbox_test.py) run the same streams.

THE BODY, as the prompt specifies it (the law decides; the body measures and applies):
  acting   each step the winner among committed, NON-DORMANT cells answers with its action if it
           resonates (cosine >= rho); otherwise the jar explores (random action) and keeps the
           (reading, action) as a candidate. As in the sandbox, 10% of steps are random for every
           learner (then no cell answers). A dormant cell is ELIGIBLE when it would have been the
           resonating winner had it not been dormant (ties: lower index, as for every winner).
  episode  R = the return. BETTER / WORSE against the previous 50 episodes (m, s; at least 5 needed).
  end      SHIFT: the mean of the last 10 returns (this one included) < the mean of the 100 before them
           by more than 3 standard errors (at least 20 of those 100 needed).
           STREAK: this and the cell's previous 2 eligible evaluations all WORSE.
           VERIFIED: success >= 5 and 4 x WORSE evaluations <= success.
  acts     PASS: an eligible cell's counters update (this evaluation; on WORSE its action joins the
           failed set and its WORSE count rises). REINFORCE: success += 1, failed set cleared, prototype
           moves (running mean) toward the mean of the readings it answered at cosine >= 0.9.
           HOLD: nothing. SWITCH: the old action joins the failed set, WORSE count rises, action :=
           the next action (cyclic) not failed (if all have failed, the set restarts from the old
           action), last 3 evaluations cleared. SHELVE: dormant. WAKE: awake.
  recruit  after a BETTER episode each candidate that no awake cell resonates with is recruited (the
           concept law's RECRUIT on the lowest free cell: p = reading, action, n = 1), latest candidate
           first, so a reading visited twice keeps the move that left it (loops erased, as the sandbox
           jar did; the prompt does not fix the order). Dormant cells do not block it: shelving frees
           their readings for exploration, as the law states.
PROPOSALS=1 applies the two measurement changes the law's own text proposes but did not apply (its
risks a and b): STREAK counts only evaluations with R <= m - 1 s (WORSE itself unchanged), and SHIFT is
two-sided (|mean of the last 10 - mean of the 100 before| > 3 standard errors). The law is unchanged.
"""
import json
import os
import sys
import time
from collections import deque

import numpy as np

import sandbox_env as se
import sandbox_test as sb
import ultimate_law as ul

SMOKE = os.environ.get("SMOKE") == "1"
SEED = int(os.environ.get("SEED", 0))
CONTROL = len(sys.argv) > 1 and sys.argv[1] == "control"
PROPOSALS = os.environ.get("PROPOSALS") == "1"     # the law's own risk proposals a and b (measurements only)
DAY = int(os.environ.get("DAY", 2000 if SMOKE else 20000))
EPS, RHO, CAP = sb.EPS, sb.RHO, sb.CAP
STREAM = [("d1_maze", "maze")] * 4 if CONTROL else \
    [("d1_maze", "maze"), ("d2_arm", "arm"), ("d3_arm_noisy", "arm_noisy"), ("d4_maze_reversed", "maze_reversed"), ("d5_maze", "maze")]
if CONTROL:
    STREAM = [(f"control_{k + 1}", "maze") for k in range(4)]
ACTS = ("PASS", "REINFORCE", "HOLD", "SWITCH", "SHELVE", "WAKE")


class UltimateJar:
    name = "ultimate_jar"

    def __init__(self, rng):
        self.rng = rng
        self.P = np.zeros((CAP, se.D)); self.U = np.zeros((CAP, se.D), dtype=np.float32)
        self.action = np.full(CAP, -1); self.n = np.zeros(CAP); self.success = np.zeros(CAP, dtype=int)
        self.worse = np.zeros(CAP, dtype=int); self.com = np.zeros(CAP, dtype=bool); self.dormant = np.zeros(CAP, dtype=bool)
        self.protected = np.zeros(CAP, dtype=bool)
        self.hist = [deque(maxlen=2) for _ in range(CAP)]           # previous eligible evaluations: "B", "W", "N"
        self.failed = [set() for _ in range(CAP)]
        self.returns = []
        self.acts = np.zeros(6, dtype=int)
        self.new_episode()

    def new_episode(self):
        self.eligible = np.zeros(CAP, dtype=bool)
        self.answered = {}
        self.cand = []

    def act(self, s, explore=True):
        x = s.astype(np.float32)
        xn = x / (np.linalg.norm(x) + 1e-12)
        idx = np.flatnonzero(self.com)
        win = -1
        if len(idx):
            sims = self.U[idx] @ xn
            awake = ~self.dormant[idx]
            if awake.any():
                k = int(np.flatnonzero(awake)[np.argmax(sims[awake])])
                if sims[k] >= RHO:
                    win = int(idx[k])
                best = sims[k]
                kidx = int(idx[k])
            else:
                best, kidx = -np.inf, CAP
            # dormant cells that would have been the resonating winner
            dz = np.flatnonzero(~awake & (sims >= RHO) & ((sims > best) | ((sims == best) & (idx < kidx))))
            if len(dz):
                top = dz[sims[dz] == sims[dz].max()]
                self.eligible[int(idx[top.min()])] = True
        if explore and self.rng.random() < EPS:
            a = int(self.rng.integers(se.A))
            if win < 0:
                self.cand.append((x, a))
            return a
        if win >= 0:
            self.eligible[win] = True
            self.answered.setdefault(win, []).append(x)
            return int(self.action[win])
        a = int(self.rng.integers(se.A))
        self.cand.append((x, a))
        return a

    def observe(self, *a):
        pass

    def end_episode(self, moves, R, fell):
        prev = self.returns[-50:]
        self.returns.append(R)
        better = worse = False
        if len(prev) >= 5:
            m, s = float(np.mean(prev)), float(np.std(prev))
            better = R > m and R >= m + 0.25 * s
            worse = R < m and R <= m - 0.25 * s
        last10, before = self.returns[-10:], self.returns[-110:-10]
        strong = len(prev) >= 5 and R < float(np.mean(prev)) and R <= float(np.mean(prev)) - float(np.std(prev))
        gap = float(np.mean(last10)) - float(np.mean(before)) if len(before) >= 20 else 0.0
        se_ = float(np.std(before)) / np.sqrt(10) if len(before) >= 20 else 0.0
        shift = len(before) >= 20 and ((abs(gap) > 3 * se_) if PROPOSALS else (gap < -3 * se_))
        mark = ("S" if strong else "W") if worse else None
        idx = np.flatnonzero(self.com)
        verified = (self.success >= 5) & (4 * self.worse <= self.success)
        for i in idx.tolist():
            el = bool(self.eligible[i])
            if PROPOSALS:
                streak = el and strong and len(self.hist[i]) == 2 and all(h == "S" for h in self.hist[i])
            else:
                streak = el and worse and len(self.hist[i]) == 2 and all(h in ("W", "S") for h in self.hist[i])
            bits = int(el) | (int(el and better) << 1) | (int(el and worse) << 2) | (int(streak) << 3) | (int(verified[i]) << 4) \
                | (int(shift) << 5) | (int(self.dormant[i]) << 6) | (int(self.protected[i]) << 7)
            a = int(ul.ULT[bits])
            self.acts[a] += 1
            if a == ul.PASS and el:
                self.hist[i].append("B" if better else mark if worse else "N")
                if worse:
                    self.failed[i].add(int(self.action[i]))
                    self.worse[i] += 1
            elif a == ul.REINFORCE:
                self.success[i] += 1
                self.hist[i].append("B")
                self.failed[i].clear()
                close = [r for r in self.answered.get(i, []) if float(self.U[i] @ (r / (np.linalg.norm(r) + 1e-12))) >= 0.9]
                if close:
                    self.n[i] += 1
                    self.P[i] += (np.mean(close, 0) - self.P[i]) / self.n[i]
                    self.U[i] = self.P[i] / (np.linalg.norm(self.P[i]) + 1e-12)
            elif a == ul.SWITCH:
                old = int(self.action[i])
                self.failed[i].add(old)
                self.worse[i] += 1
                nxt = [(old + k) % se.A for k in range(1, se.A) if (old + k) % se.A not in self.failed[i]]
                if not nxt:
                    self.failed[i] = {old}
                    nxt = [(old + 1) % se.A]
                self.action[i] = nxt[0]
                self.hist[i].clear()
            elif a == ul.SHELVE:
                self.dormant[i] = True
            elif a == ul.WAKE:
                self.dormant[i] = False
        if better:
            for x, a in reversed(self.cand):          # latest first: a reading keeps the move that LEFT it (loops erased)
                aw = np.flatnonzero(self.com & ~self.dormant)
                xn = x / (np.linalg.norm(x) + 1e-12)
                if len(aw) and float((self.U[aw] @ xn).max()) >= RHO:
                    continue
                free = np.flatnonzero(~self.com)
                if not len(free):
                    break
                j = int(free[0])
                self.P[j], self.U[j], self.action[j], self.n[j], self.com[j] = x, xn, a, 1, True
                self.success[j] = self.worse[j] = 0
                self.hist[j].clear(); self.failed[j] = set(); self.dormant[j] = False
        self.new_episode()

    def verified_snapshot(self):
        v = np.flatnonzero(self.com & (self.success >= 5) & (4 * self.worse <= self.success))
        return v, self.P[v].copy(), self.action[v].copy()

    def stats(self):
        return {"cells": int(self.com.sum()), "dormant": int(self.dormant.sum()),
                "acts": dict(zip(ACTS, self.acts.tolist()))}


def run(make, phases=None):
    rng = np.random.default_rng(SEED)
    learner = make(rng)
    env = se.Sandbox(SEED)
    eps, out, steps, t0 = [], {}, 0, time.time()
    if phases:
        print(f"PHASE {learner.name} START {time.time():.3f}", file=phases, flush=True)
    snap = None
    for label, day in STREAM:
        env.day, today = day, 0
        a0 = learner.acts.copy() if hasattr(learner, "acts") else None
        if label == "d5_maze" and snap is not None:
            v, P, A = snap
            out["K2_verified_day1_cells"] = int(len(v))
            out["K2_unchanged_bit_for_bit"] = bool(np.array_equal(learner.P[v], P) and np.array_equal(learner.action[v], A))
            out["K2_of_them_dormant_at_day5_start"] = int(learner.dormant[v].sum())
        while today < DAY:
            s, over, moves, ret = env.reset(), False, [], 0.0
            while not over:
                a = learner.act(s)
                s2, r, over, end = env.step(a)
                learner.observe(s, a, r, s2, end is not None)
                moves.append((s, a))
                ret += r
                s = s2
                today += 1
            learner.end_episode(moves, ret, end == "fell")
            eps.append({"day": label, "len": len(moves), "end": end, "t": steps + today})
        steps += today
        if a0 is not None:
            out.setdefault("acts_by_day", {})[label] = dict(zip(ACTS, (learner.acts - a0).tolist()))
        if label == "d1_maze" and hasattr(learner, "verified_snapshot"):
            snap = learner.verified_snapshot()
    wall = time.time() - t0
    if phases:
        print(f"PHASE {learner.name} END {time.time():.3f} steps {steps} seconds {wall:.3f}", file=phases, flush=True)
    days = {}
    for label, day in STREAM:
        E = [e for e in eps if e["day"] == label]
        q = max(1, len(E) // 4)
        d = {"episodes": len(E)}
        for name, part in (("first_quarter", E[:q]), ("last_quarter", E[-q:])):
            L = np.array([e["len"] for e in part])
            d[name] = ({"reached_goal": float(np.mean([e["end"] == "goal" for e in part])), "mean_steps": float(L.mean())}
                       if day.startswith("maze") else {"mean_steps_balanced": float(L.mean()), "share_full_200": float(np.mean(L == 200))})
        days[label] = d
    res = {"days": days, **out, **learner.stats(), "steps": steps, "seconds": wall, "us_per_step": wall / steps * 1e6}
    if CONTROL:                                        # K5: success rate per quarter-day (5,000 steps)
        seg = []
        for k in range(4 * len(STREAM)):
            part = [e for e in eps if k * DAY // 4 < e["t"] <= (k + 1) * DAY // 4]
            seg.append(float(np.mean([e["end"] == "goal" for e in part])) if part else None)
        res["control_success_by_quarter_day"] = seg
        first = next((k for k, v in enumerate(seg) if v is not None and v >= 0.9), None)
        res["K5_reached_90_at_quarter"] = first
        res["K5_never_below_80_after"] = bool(first is not None and all(v is None or v >= 0.8 for v in seg[first:]))
        if hasattr(learner, "acts"):
            res["K5_switch_plus_shelve_share_of_cells"] = float((learner.acts[ul.SWITCH] + learner.acts[ul.SHELVE]) / max(learner.com.sum(), 1))
    return res


if __name__ == "__main__":
    t0 = time.time()
    phases = open(os.environ["PHASES"], "a") if os.environ.get("PHASES") else None
    res = {"seed": SEED, "control": CONTROL, "proposals": PROPOSALS, "day_steps": DAY, "shortest_maze_path": se.Sandbox(SEED).best}
    for make in (UltimateJar, sb.QLearn, sb.Random):
        res[make.name] = run(make, phases)
        print(f"[ultimate s{SEED}{' control' if CONTROL else ''}{' proposals' if PROPOSALS else ''}] {make.name}: {json.dumps(res[make.name])}  ({time.time() - t0:.0f}s)", flush=True)
    if not SMOKE and not phases:
        json.dump(res, open(f"ultimate_results_s{SEED}{'_control' if CONTROL else ''}{'_proposals' if PROPOSALS else ''}.json", "w"), indent=1)
    print(f"[ultimate s{SEED}{' control' if CONTROL else ''}{' proposals' if PROPOSALS else ''}] done  ({time.time() - t0:.0f}s)", flush=True)
