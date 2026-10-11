"""The drone wind tunnel (the user's continuous-state test; world drone_env.py; predictions PREDICTIONS_drone.md).
   SEED=0 python3 drone_test.py            (SMOKE=1: short days)
One never-reset stream at 100 Hz: Day 1 calm air, Day 2 crosswinds (different drag), Day 3 calm air
again, 30,000 steps each (5 minutes of flight); nobody tells the learner the day. Learners:
  jar     the main jar with THE ULTIMATE LAW v2, the body of ultimate2_test.py. It reads the 12 numbers
          through 5 overlapping bumps each (60 inputs, Gaussian, centres -1..1 of each number's scale,
          width 0.25), so no table of states is needed; rho 0.9, cap 4,000.
  qtable  tabular Q-learning on the binned readings (the nearest bump of each number: 5^12 states),
          alpha 0.5, gamma 0.99.
  dqn     a small DQN trained by backprop: MLP 12-64-64-9 on the scaled readings, Adam 1e-3, replay
          50,000, batch 64, gamma 0.99, Huber loss, target synced every 500 steps, one update every 2
          steps after 1,000.
  random  uniform random pushes.
All learners take a random action on 10% of steps.
"""
import json
import os
import time

import numpy as np
import torch

import drone_env as de
import ultimate2_test as u2

SMOKE = os.environ.get("SMOKE") == "1"
SEED = int(os.environ.get("SEED", 0))
DAY = int(os.environ.get("DAY", 3000 if SMOKE else 30000))
EPS = 0.1
torch.set_num_threads(1)
CENTRES = np.linspace(-1, 1, 5, dtype=np.float32)


def bumps(s):
    z = np.clip(s / de.LIM, -1.2, 1.2)
    return np.exp(-((z[:, None] - CENTRES[None, :]) ** 2) / (2 * 0.25 ** 2)).reshape(-1)


class Jar(u2.UltimateJar2):
    name = "jar_ultimate_v2"

    def __init__(self, rng):
        super().__init__(rng, D=de.D * 5, A=de.A, cap=4000, rho=0.9, code=bumps)


class QTable:
    name = "qtable"

    def __init__(self, rng):
        self.rng, self.Q = rng, {}

    def q(self, s):
        k = tuple(np.argmax(bumps(s).reshape(de.D, 5), 1).tolist())
        return self.Q.setdefault(k, np.zeros(de.A))

    def act(self, s, explore=True):
        if explore and self.rng.random() < EPS:
            return int(self.rng.integers(de.A))
        q = self.q(s)
        return int(self.rng.choice(np.flatnonzero(q == q.max())))

    def observe(self, s, a, r, s2, terminal):
        q = self.q(s)
        q[a] += 0.5 * (r + (0.0 if terminal else 0.99 * self.q(s2).max()) - q[a])

    def end_episode(self, *a):
        pass

    def stats(self):
        return {"states": len(self.Q)}


class DQN:
    name = "dqn"

    def __init__(self, rng):
        self.rng = rng
        torch.manual_seed(SEED)
        mk = lambda: torch.nn.Sequential(torch.nn.Linear(de.D, 64), torch.nn.ReLU(), torch.nn.Linear(64, 64), torch.nn.ReLU(), torch.nn.Linear(64, de.A))
        self.net, self.tgt = mk(), mk()
        self.tgt.load_state_dict(self.net.state_dict())
        self.opt = torch.optim.Adam(self.net.parameters(), lr=1e-3)
        self.buf = np.zeros((50000, 2 * de.D + 3), dtype=np.float32)
        self.nb = self.steps = self.updates = 0

    def act(self, s, explore=True):
        if explore and self.rng.random() < EPS:
            return int(self.rng.integers(de.A))
        with torch.no_grad():
            return int(self.net(torch.from_numpy(s / de.LIM)).argmax())

    def observe(self, s, a, r, s2, terminal):
        self.buf[self.nb % len(self.buf)] = np.concatenate([s / de.LIM, s2 / de.LIM, [a, r, float(terminal)]])
        self.nb += 1
        self.steps += 1
        if self.steps > 1000 and self.steps % 2 == 0:
            b = torch.from_numpy(self.buf[self.rng.integers(min(self.nb, len(self.buf)), size=64)])
            S, S2, A_, R, T = b[:, :de.D], b[:, de.D:2 * de.D], b[:, -3].long(), b[:, -2], b[:, -1]
            with torch.no_grad():
                y = R + 0.99 * (1 - T) * self.tgt(S2).max(1).values
            loss = torch.nn.functional.smooth_l1_loss(self.net(S).gather(1, A_[:, None]).squeeze(1), y)
            self.opt.zero_grad()
            loss.backward()
            self.opt.step()
            self.updates += 1
            if self.updates % 500 == 0:
                self.tgt.load_state_dict(self.net.state_dict())

    def end_episode(self, *a):
        pass

    def stats(self):
        return {"updates": self.updates}


class Random:
    name = "random"

    def __init__(self, rng):
        self.rng = rng

    def act(self, s, explore=True):
        return int(self.rng.integers(de.A))

    def observe(self, *a):
        pass

    def end_episode(self, *a):
        pass

    def stats(self):
        return {}


def run(make):
    rng = np.random.default_rng(SEED)
    learner = make(rng)
    env = de.Drone(SEED)
    jar = hasattr(learner, "end_episode2")
    eps, out, steps, t0, snap = [], {}, 0, time.time(), None
    for d, day in enumerate(de.DAYS):
        label = f"d{d + 1}_{day}"
        env.day, today = day, 0
        a0 = learner.acts.copy() if jar else None
        if d == 2 and snap is not None:
            v, P, A = snap
            out["day1_verified_cells"] = int(len(v))
            out["day1_verified_unchanged_bit_for_bit"] = bool(np.array_equal(learner.P[v], P) and np.array_equal(learner.action[v], A))
            out["day1_verified_dormant_at_day3_start"] = int(learner.dormant[v].sum())
        while today < DAY:
            s, over, ret = env.reset(), False, 0.0
            while not over:
                a = learner.act(s)
                s2, r, over, end = env.step(a)
                learner.observe(s, a, r, s2, end is not None)
                ret += r
                s = s2
                today += 1
            if jar:
                learner.end_episode2(ret, end is None)          # SUCCESS: still flying at the limit
            else:
                learner.end_episode()
            eps.append({"day": label, "len": env.t})
        steps += today
        if jar:
            out.setdefault("acts_by_day", {})[label] = dict(zip(u2.ACTS, (learner.acts - a0).tolist()))
            if d == 0:
                v = np.flatnonzero(learner.com & learner.verified)
                snap = (v, learner.P[v].copy(), learner.action[v].copy())
    wall = time.time() - t0
    days = {}
    for d, day in enumerate(de.DAYS):
        label = f"d{d + 1}_{day}"
        L = np.array([e["len"] for e in eps if e["day"] == label])
        q = max(1, len(L) // 4)
        days[label] = {"episodes": int(len(L)), "first_10_mean_flight": float(L[:10].mean()),
                       "first_quarter_mean_flight": float(L[:q].mean()), "last_quarter_mean_flight": float(L[-q:].mean()),
                       "last_quarter_full_1000": float(np.mean(L[-q:] == 1000))}
    return {"days": days, **out, **learner.stats(), "steps": steps, "seconds": wall, "us_per_step": wall / steps * 1e6}


if __name__ == "__main__":
    t0 = time.time()
    res = {"seed": SEED, "day_steps": DAY}
    for make in (Jar, QTable, DQN, Random):
        res[make.name] = run(make)
        print(f"[drone s{SEED}] {make.name}: {json.dumps(res[make.name])}  ({time.time() - t0:.0f}s)", flush=True)
    if not SMOKE:
        json.dump(res, open(f"drone_results_s{SEED}.json", "w"), indent=1)
    print(f"[drone s{SEED}] done  ({time.time() - t0:.0f}s)", flush=True)
