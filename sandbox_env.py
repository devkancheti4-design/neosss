"""The Blind Sandbox Grid, small (the user's test, 2026-10-11).

One stream that never resets. The world changes its mechanics without warning; the learner only ever
sees a 20-number sensor reading, picks one of 4 actions, and gets a reward. It is never told the day.
  Day 1  maze: an 8x8 grid maze, start (0,0), goal (7,7); actions N, E, S, W; walls block.
         Sensors: x one-hot (8) + y one-hot (8) + walls N, E, S, W (4). Reward -1 per step;
         an episode ends at the goal or after 200 steps.
  Day 2  arm: a 2-joint arm balanced upright, each joint an inverted pendulum coupled to the other
         (theta'' = 10 sin theta + 3 (other - theta) - 0.1 theta' + u, dt 0.02); actions push each joint
         +-15 (4 combinations). Sensors: theta1, theta2 (5 bins over +-0.5 rad) and omega1, omega2
         (5 bins over +-2 rad/s), one-hot each. Reward +1 per step upright; an episode ends when a joint
         passes 0.5 rad, or after 200 steps.
  Day 3  the arm with unpredictable sensory noise and broken inputs: Gaussian noise (0.15 rad, 0.6 rad/s)
         on every reading before binning, and each of the 4 readings dead (all zeros) with probability
         0.2 at every step.
  Day 4  the Day 1 maze with reversed controls (N <-> S, E <-> W).
"""
import numpy as np

D, A = 20, 4
DAYS = ("maze", "arm", "arm_noisy", "maze_reversed")


def make_maze(rng, n=8, extra=0.25):
    """A random depth-first maze, then a quarter of the remaining inner walls knocked out (loops)."""
    walls = np.ones((n, n, 4), dtype=bool)                  # N E S W
    step = ((0, -1), (1, 0), (0, 1), (-1, 0))
    seen = np.zeros((n, n), dtype=bool)
    stack = [(0, 0)]
    seen[0, 0] = True
    while stack:
        x, y = stack[-1]
        nb = [(d, x + dx, y + dy) for d, (dx, dy) in enumerate(step) if 0 <= x + dx < n and 0 <= y + dy < n and not seen[x + dx, y + dy]]
        if not nb:
            stack.pop()
            continue
        d, nx, ny = nb[rng.integers(len(nb))]
        walls[x, y, d] = walls[nx, ny, (d + 2) % 4] = False
        seen[nx, ny] = True
        stack.append((nx, ny))
    for x in range(n):
        for y in range(n):
            for d in (1, 2):
                dx, dy = step[d]
                if x + dx < n and y + dy < n and walls[x, y, d] and rng.random() < extra:
                    walls[x, y, d] = walls[x + dx, y + dy, (d + 2) % 4] = False
    return walls


def shortest(walls, n=8):
    step = ((0, -1), (1, 0), (0, 1), (-1, 0))
    dist = {(0, 0): 0}
    q = [(0, 0)]
    for x, y in q:
        for d, (dx, dy) in enumerate(step):
            if not walls[x, y, d] and (x + dx, y + dy) not in dist:
                dist[(x + dx, y + dy)] = dist[(x, y)] + 1
                q.append((x + dx, y + dy))
    return dist[(n - 1, n - 1)]


class Sandbox:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.walls = make_maze(np.random.default_rng(1000 + seed))
        self.best = shortest(self.walls)
        self.day = "maze"

    def reset(self):
        self.t = 0
        if self.day.startswith("maze"):
            self.pos = (0, 0)
        else:
            self.th = self.rng.uniform(-0.05, 0.05, 2)
            self.om = np.zeros(2)
        return self.sense()

    def sense(self):
        s = np.zeros(D, dtype=np.float32)
        if self.day.startswith("maze"):
            x, y = self.pos
            s[x], s[8 + y] = 1, 1
            s[16:20] = self.walls[x, y]
            return s
        th, om = self.th.copy(), self.om.copy()
        if self.day == "arm_noisy":
            th += self.rng.normal(0, 0.15, 2)
            om += self.rng.normal(0, 0.6, 2)
        vals = (th[0], th[1], om[0], om[1])
        lims = (0.5, 0.5, 2.0, 2.0)
        for g, (v, lim) in enumerate(zip(vals, lims)):
            if self.day == "arm_noisy" and self.rng.random() < 0.2:
                continue                                    # a dead input: all zeros
            b = int(np.clip((v + lim) / (2 * lim) * 5, 0, 4))
            s[5 * g + b] = 1
        return s

    def step(self, a):
        """Returns (sensors, reward, episode over, end): end is "goal", "fell" or None (still going, or timed out)."""
        self.t += 1
        if self.day.startswith("maze"):
            if self.day == "maze_reversed":
                a = (a + 2) % 4
            x, y = self.pos
            if not self.walls[x, y, a]:
                dx, dy = ((0, -1), (1, 0), (0, 1), (-1, 0))[a]
                self.pos = (x + dx, y + dy)
            goal = self.pos == (7, 7)
            return self.sense(), -1.0, goal or self.t >= 200, ("goal" if goal else None)
        u = 15.0 * np.array((1 if a in (0, 1) else -1, 1 if a in (0, 2) else -1))
        for _ in range(2):                                  # two half steps of 0.01 s
            acc = 10 * np.sin(self.th) + 3 * (self.th[::-1] - self.th) - 0.1 * self.om + u
            self.om = self.om + 0.01 * acc
            self.th = self.th + 0.01 * self.om
        fell = bool(np.any(np.abs(self.th) > 0.5))
        return self.sense(), (0.0 if fell else 1.0), fell or self.t >= 200, ("fell" if fell else None)
