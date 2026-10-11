"""The Blind Sandbox Grid with THE ULTIMATE LAW v2 (prompts/ultimate_law_v2_prompt.md; law dotlaw/originals/ultimate2.c;
predictions PREDICTIONS_ultimate2.md).   SEED=0 python3 ultimate2_test.py [control]   (SMOKE=1: short days)
Streams as v1 (ultimate_test.py): Days 1-5 of 20,000 steps (maze, arm, noisy arm, reversed maze, maze
again) or "control" (the maze alone, 80,000 steps). Q-learning and random run the same streams.

THE BODY, as the v2 prompt specifies it:
  outcome  the world reports how an episode ended: SUCCESS (maze: the goal; arm: alive at the step
           limit) or FAILURE (maze: the step limit without the goal; arm: a fall).
  acting   each step the winner among committed AWAKE cells answers if it resonates (cosine >= rho);
           otherwise the jar explores and keeps (reading, action) as a candidate. 10% of steps are
           random for every learner, as in the sandbox (then no cell answers). A dormant cell notes
           the steps at which it would have been the resonating winner (ties: lower index).
  facts    CREDIT (awake): SUCCESS, or R >= m + 0.5 s and R > m over the previous 50 episodes (at
           least 5), AND one of its moves survives loop erasure and lies outside the last K = 20
           moves of a FAILURE. FAILED: FAILURE, and the cell answered within its last K moves
           (dormant: would have answered anywhere in the episode). STREAK: this and its previous
           2 eligible evaluations FAILED. EXHAUSTED: all 4 actions have failed at the cell since
           its last credit (the current one included when it failed now). VERIFIED: a latch, set
           at credit >= 5 with 4 x failures <= credit, never cleared.
  dormant  HOLD leaves a dormant cell bit for bit, counters included, so its would-have outcomes
           (for STREAK) are kept by the body in a separate watch record, cleared on WAKE. The
           prompt needs them for W2, and the law forbids keeping them in the cell.
  acts     PASS: an eligible cell's counters update (FAILED: failure count +1, its action joins the
           failed set). REINFORCE: credit +1, failed set cleared, prototype toward its close readings
           (cosine >= 0.9). HOLD: nothing. SWITCH: the old action joins the failed set, failure
           count +1, action := the next action (cyclic) not failed. SHELVE / WAKE: the latch.
           RELEASE: the cell is emptied.
  recruit  after a CREDIT-giving episode: candidates outside the last K moves of a FAILURE that no
           awake cell resonates with, latest first (loops erased), the concept law's RECRUIT.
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
DAY = int(os.environ.get("DAY", 2000 if SMOKE else 20000))
EPS, RHO, CAP, K = sb.EPS, sb.RHO, sb.CAP, 20
STREAM = [(f"control_{k + 1}", "maze") for k in range(4)] if CONTROL else \
    [("d1_maze", "maze"), ("d2_arm", "arm"), ("d3_arm_noisy", "arm_noisy"), ("d4_maze_reversed", "maze_reversed"), ("d5_maze", "maze")]
ACTS = ("PASS", "REINFORCE", "HOLD", "SWITCH", "SHELVE", "WAKE", "RELEASE")


def success_of(day, end):
    """The world's report: SUCCESS or FAILURE."""
    return end == "goal" if day.startswith("maze") else end != "fell"


class UltimateJar2:
    name = "ultimate_jar_v2"

    def __init__(self, rng, D=se.D, A=se.A, cap=CAP, rho=RHO, code=None):
        self.rng, self.nA, self.cap, self.rho, self.code = rng, A, cap, rho, code   # code: optional reading encoder
        CAP = cap
        self.P = np.zeros((CAP, D)); self.U = np.zeros((CAP, D), dtype=np.float32)
        self.action = np.full(CAP, -1); self.n = np.zeros(CAP); self.credit = np.zeros(CAP, dtype=int)
        self.fails = np.zeros(CAP, dtype=int); self.com = np.zeros(CAP, dtype=bool); self.dormant = np.zeros(CAP, dtype=bool)
        self.verified = np.zeros(CAP, dtype=bool); self.protected = np.zeros(CAP, dtype=bool)
        self.hist = [deque(maxlen=2) for _ in range(CAP)]
        self.watch = [deque(maxlen=2) for _ in range(CAP)]      # dormant cells: the body's record, not the cell's
        self.failed = [set() for _ in range(CAP)]
        self.returns, self.acts = [], np.zeros(7, dtype=int)
        self.new_episode()

    def new_episode(self):
        self.t = 0
        self.keys, self.answered, self.would, self.cand = [], {}, {}, []

    def act(self, s, explore=True):
        x = (self.code(s) if self.code else s).astype(np.float32)
        xn = x / (np.linalg.norm(x) + 1e-12)
        t = self.t
        self.t += 1
        self.keys.append(x.tobytes())
        CAP, RHO = self.cap, self.rho
        idx = np.flatnonzero(self.com)
        win = -1
        if len(idx):
            sims = self.U[idx] @ xn
            awake = ~self.dormant[idx]
            best, kidx = -np.inf, CAP
            if awake.any():
                k = int(np.flatnonzero(awake)[np.argmax(sims[awake])])
                best, kidx = sims[k], int(idx[k])
                if best >= RHO:
                    win = kidx
            dz = np.flatnonzero(~awake & (sims >= RHO) & ((sims > best) | ((sims == best) & (idx < kidx))))
            if len(dz):
                top = dz[sims[dz] == sims[dz].max()]
                self.would.setdefault(int(idx[top.min()]), []).append(t)
        if explore and self.rng.random() < EPS:
            a = int(self.rng.integers(self.nA))
            if win < 0:
                self.cand.append((t, x, a))
            return a
        if win >= 0:
            self.answered.setdefault(win, []).append((t, x))
            return int(self.action[win])
        a = int(self.rng.integers(self.nA))
        self.cand.append((t, x, a))
        return a

    def observe(self, *a):
        pass

    def end_episode2(self, R, success):
        T = self.t
        tail = T - K                                  # moves at index >= tail are the last K
        prev = self.returns[-50:]
        self.returns.append(R)
        better = len(prev) >= 5 and R > np.mean(prev) and R >= np.mean(prev) + 0.5 * np.std(prev)
        ep_credit = success or better
        last = {}
        for t, k in enumerate(self.keys):
            last[k] = t
        survive = set(last.values())                  # loop erasure: the last move at each reading
        failure = not success
        for i in np.flatnonzero(self.com).tolist():
            dm = bool(self.dormant[i])
            if dm:
                el = i in self.would
                fa = el and failure
                cr = ex = False
                st = fa and len(self.watch[i]) == 2 and all(h == "F" for h in self.watch[i])
            else:
                ts = [t for t, _ in self.answered.get(i, [])]
                el = bool(ts)
                fa = el and failure and any(t >= tail for t in ts)
                cr = el and ep_credit and any(t in survive and not (failure and t >= tail) for t in ts)
                st = fa and len(self.hist[i]) == 2 and all(h == "F" for h in self.hist[i])
                ex = el and len(self.failed[i] | ({int(self.action[i])} if fa else set())) >= self.nA
            bits = int(el) | (int(cr) << 1) | (int(fa) << 2) | (int(st) << 3) | (int(ex) << 4) \
                | (int(self.verified[i]) << 5) | (int(dm) << 6) | (int(self.protected[i]) << 7)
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
                self.hist[i].append("C")
                self.failed[i].clear()
                close = [x for _, x in self.answered[i] if float(self.U[i] @ (x / (np.linalg.norm(x) + 1e-12))) >= 0.9]
                if close:
                    self.n[i] += 1
                    self.P[i] += (np.mean(close, 0) - self.P[i]) / self.n[i]
                    self.U[i] = self.P[i] / (np.linalg.norm(self.P[i]) + 1e-12)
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
                self.com[i] = False
                self.P[i] = 0; self.U[i] = 0; self.action[i] = -1; self.n[i] = 0; self.credit[i] = self.fails[i] = 0
                self.hist[i].clear(); self.failed[i] = set(); self.verified[i] = False
            if self.credit[i] >= 5 and 4 * self.fails[i] <= self.credit[i]:
                self.verified[i] = True                   # the latch: never cleared
        if ep_credit:
            for t, x, a in reversed(self.cand):          # latest first: loops erased
                if failure and t >= tail:
                    continue
                aw = np.flatnonzero(self.com & ~self.dormant)
                xn = x / (np.linalg.norm(x) + 1e-12)
                if len(aw) and float((self.U[aw] @ xn).max()) >= self.rho:
                    continue
                free = np.flatnonzero(~self.com)
                if not len(free):
                    break
                j = int(free[0])
                self.P[j], self.U[j], self.action[j], self.n[j], self.com[j] = x, xn, a, 1, True
                self.credit[j] = self.fails[j] = 0; self.verified[j] = self.dormant[j] = False
                self.hist[j].clear(); self.watch[j].clear(); self.failed[j] = set()
        self.new_episode()

    def stats(self):
        return {"cells": int(self.com.sum()), "dormant": int(self.dormant.sum()), "verified": int(self.verified.sum()),
                "acts": dict(zip(ACTS, self.acts.tolist()))}


def run(make, phases=None):
    rng = np.random.default_rng(SEED)
    learner = make(rng)
    env = se.Sandbox(SEED)
    eps, out, steps, t0, snap = [], {}, 0, time.time(), None
    jar = hasattr(learner, "end_episode2")
    if phases:
        print(f"PHASE {learner.name} START {time.time():.3f}", file=phases, flush=True)
    acts_at = []
    for label, day in STREAM:
        env.day, today = day, 0
        a0 = learner.acts.copy() if jar else None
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
            if jar:
                learner.end_episode2(ret, success_of(day, end))
                acts_at.append((steps + today, learner.acts.copy()))
            else:
                learner.end_episode(moves, ret, end == "fell")
            eps.append({"day": label, "len": len(moves), "end": end, "t": steps + today})
        steps += today
        if jar:
            out.setdefault("acts_by_day", {})[label] = dict(zip(ACTS, (learner.acts - a0).tolist()))
        if label == "d1_maze" and jar:
            v = np.flatnonzero(learner.com & learner.verified)
            snap = (v, learner.P[v].copy(), learner.action[v].copy())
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
    if CONTROL:                                       # K5, per quarter-day (DAY / 4 steps)
        qd = DAY // 4
        seg = []
        for k in range(4 * len(STREAM)):
            part = [e for e in eps if k * qd < e["t"] <= (k + 1) * qd]
            seg.append(float(np.mean([e["end"] == "goal" for e in part])) if part else None)
        res["control_success_by_quarter_day"] = seg
        first = next((k for k, v in enumerate(seg) if v is not None and v >= 0.9), None)
        res["K5_reached_90_at_quarter"] = first
        res["K5_never_below_80_after"] = bool(first is not None and all(v is None or v >= 0.8 for v in seg[first + 1:]))
        if jar and first is not None:
            t90 = (first + 1) * qd
            base = next((a for t, a in acts_at if t >= t90), learner.acts)
            after = learner.acts - base
            res["K5_switch_shelve_release_after_90"] = int(after[ul.SWITCH] + after[ul.SHELVE] + after[ul.RELEASE])
            res["K5_share_of_cells"] = res["K5_switch_shelve_release_after_90"] / max(int(learner.com.sum()), 1)
    return res


if __name__ == "__main__":
    t0 = time.time()
    phases = open(os.environ["PHASES"], "a") if os.environ.get("PHASES") else None
    res = {"seed": SEED, "control": CONTROL, "day_steps": DAY, "shortest_maze_path": se.Sandbox(SEED).best}
    for make in (UltimateJar2, sb.QLearn, sb.Random):
        res[make.name] = run(make, phases)
        print(f"[ultimate2 s{SEED}{' control' if CONTROL else ''}] {make.name}: {json.dumps(res[make.name])}  ({time.time() - t0:.0f}s)", flush=True)
    if not SMOKE and not phases:
        json.dump(res, open(f"ultimate2_results_s{SEED}{'_control' if CONTROL else ''}.json", "w"), indent=1)
    print(f"[ultimate2 s{SEED}{' control' if CONTROL else ''}] done  ({time.time() - t0:.0f}s)", flush=True)
