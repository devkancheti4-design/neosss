"""The Blind Sandbox Grid, small (the user's test; world in sandbox_env.py; predictions PREDICTIONS_sandbox.md).
   SEED=0 python3 sandbox_test.py            (SMOKE=1: short days)
One stream, never reset, one core: Day 1 maze, Day 2 arm, Day 3 noisy / broken arm, Day 4 maze with
reversed controls, 20,000 steps each; nobody tells the learner the day. Learners:
  jar     the main jar, concept law only, no pre-training. It acts with the label (an action) of the
          committed cell that resonates with the sensor reading (cosine >= rho), and explores at random
          when none does (and on 10% of steps). It learns by KEEPING WHAT WORKED: when an episode
          scores better than the mean of the previous 20, its moves are taught to the concept law
          (sensor reading -> action taken), except the last 10 moves before a fall; when a reading
          recurs within an episode only its last move is kept (loops erased). No reward law exists yet.
  qlearn  tabular Q-learning on the exact sensor reading (alpha 0.5, gamma 0.95, epsilon 0.1).
  random  uniform random actions.
Probes (no learning, no exploration): 20 episodes of the normal Day 1 maze after Day 1 and after Day 3,
to see whether Day 1 is kept through the arm days.
"""
import json
import os
import time

import numpy as np
import torch

import concept_jar as cj
import sandbox_env as se

SMOKE = os.environ.get("SMOKE") == "1"
SEED = int(os.environ.get("SEED", 0))
DAY = int(os.environ.get("DAY", 2000 if SMOKE else 20000))          # DAY=...: longer days, for the power run only
EPS, RHO, CAP, KEEP_WINDOW, FALL_DROP = 0.1, 0.75, 2000, 20, 10
torch.set_num_threads(1)


def kept_moves(moves, score, history, fell):
    """KEEP WHAT WORKED: the moves of an episode that beat the mean of the previous 20 episodes."""
    past = history[-KEEP_WINDOW:]
    history.append(score)
    if not past or score <= sum(past) / len(past):
        return []
    if fell:
        moves = moves[:-FALL_DROP]
    out, seen = [], set()
    for s, a in reversed(moves):                       # loops erased: a recurring reading keeps its last move
        k = s.tobytes()
        if k not in seen:
            seen.add(k)
            out.append((s, a))
    return out[::-1]


class Jar:
    name = "jar"

    def __init__(self, rng):
        self.rng, self.pool, self.scores, self.taught = rng, cj.ConceptPool(CAP, se.D, RHO), [], 0

    def winner(self, x):
        idx = self.pool.com.nonzero().flatten()
        if not len(idx):
            return -1, float("-inf")
        s = self.pool.U[idx] @ (x / (x.norm() + 1e-12))
        k = int(torch.argmax(s))
        return int(idx[k]), float(s[k])

    def act(self, s, explore=True):
        if explore and self.rng.random() < EPS:
            return int(self.rng.integers(se.A))
        w, c = self.winner(torch.from_numpy(s))
        return int(self.pool.label[w]) if w >= 0 and c >= RHO else int(self.rng.integers(se.A))

    def observe(self, s, a, r, s2, terminal):
        pass                                            # the jar learns only from kept episodes

    def teach(self, x, y):
        self.pool.present(x, y)

    def end_episode(self, moves, score, fell):
        for s, a in kept_moves(moves, score, self.scores, fell):
            self.teach(torch.from_numpy(s), a)
            self.taught += 1

    def stats(self):
        return {"cells": int(self.pool.com.sum()), "taught": self.taught}


class QLearn:
    name = "qlearn"

    def __init__(self, rng):
        self.rng, self.Q = rng, {}

    def q(self, s):
        return self.Q.setdefault(s.tobytes(), np.zeros(se.A))

    def act(self, s, explore=True):
        if explore and self.rng.random() < EPS:
            return int(self.rng.integers(se.A))
        q = self.q(s)
        return int(self.rng.choice(np.flatnonzero(q == q.max())))

    def observe(self, s, a, r, s2, terminal):
        q = self.q(s)
        q[a] += 0.5 * (r + (0.0 if terminal else 0.95 * self.q(s2).max()) - q[a])

    def end_episode(self, moves, score, fell):
        pass

    def stats(self):
        return {"states": len(self.Q)}


class Random:
    name = "random"

    def __init__(self, rng):
        self.rng = rng

    def act(self, s, explore=True):
        return int(self.rng.integers(se.A))

    def observe(self, *a):
        pass

    def end_episode(self, *a):
        pass

    def stats(self):
        return {}


def probe(learner, n=20):
    env = se.Sandbox(SEED)
    env.day = "maze"
    lens = []
    for _ in range(n):
        s, over = env.reset(), False
        while not over:
            s, r, over, end = env.step(learner.act(s, explore=False))
        lens.append(env.t if end == "goal" else None)
    ok = [x for x in lens if x is not None]
    return {"reached_goal": len(ok) / n, "mean_steps_when_reached": float(np.mean(ok)) if ok else None}


def summary(eps, day):
    E = [e for e in eps if e["day"] == day]
    q = max(1, len(E) // 4)
    out = {"episodes": len(E)}
    for name, part in (("first_quarter", E[:q]), ("last_quarter", E[-q:])):
        L = np.array([e["len"] for e in part])
        if day.startswith("maze"):
            out[name] = {"reached_goal": float(np.mean([e["end"] == "goal" for e in part])), "mean_steps": float(L.mean())}
        else:
            out[name] = {"mean_steps_balanced": float(L.mean()), "share_full_200": float(np.mean(L == 200))}
    return out


def run(make, phases=None):
    rng = np.random.default_rng(SEED)
    learner = make(rng)
    env = se.Sandbox(SEED)
    eps, probes, steps = [], {}, 0
    t0 = time.time()
    if phases:
        print(f"PHASE {learner.name} START {time.time():.3f}", file=phases, flush=True)
    for day in se.DAYS:
        env.day, today = day, 0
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
            eps.append({"day": day, "len": len(moves), "end": end})
        steps += today
        if day in ("maze", "arm_noisy"):
            probes[f"maze_probe_after_{day}"] = probe(learner)
    wall = time.time() - t0
    if phases:
        print(f"PHASE {learner.name} END {time.time():.3f} steps {steps} seconds {wall:.3f}", file=phases, flush=True)
    return {"days": {d: summary(eps, d) for d in se.DAYS}, **probes, **learner.stats(),
            "steps": steps, "seconds": wall, "us_per_step": wall / steps * 1e6}


if __name__ == "__main__":
    t0 = time.time()
    phases = open(os.environ["PHASES"], "a") if os.environ.get("PHASES") else None
    res = {"seed": SEED, "day_steps": DAY, "shortest_maze_path": se.Sandbox(SEED).best}
    for make in (Jar, QLearn, Random):
        res[make.name] = run(make, phases)
        print(f"[sandbox s{SEED}] {make.name}: {json.dumps(res[make.name])}  ({time.time() - t0:.0f}s)", flush=True)
    if not SMOKE and not phases:
        json.dump(res, open(f"sandbox_results_s{SEED}.json", "w"), indent=1)
    print(f"[sandbox s{SEED}] done  ({time.time() - t0:.0f}s)", flush=True)
