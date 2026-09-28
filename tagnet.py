"""Tag network prototype.

The ground is the data space. The weights are players on it: each has a
position, a velocity and a value (what it knows about the answer).

An input joins as a player and goes on a journey. Nobody is an opponent and
nobody wins. Every tick the input player
  - keeps with the group it is playing with,
  - matches how it has seen them move (it watches, it is not told),
while the players near it play along and move with it. The answer is read
from the whole journey: everyone it played with, on every tick, not just where
it ended up.

The players keep playing, and that is what shapes the journeys. Training is a
loop that never stops. After each round of journeys:
  - with `carry` > 0, the way players moved while playing along carries over into
    their momentum, so past journeys shape the ground the next ones play on
    (off by default: so far it makes players clump together and costs accuracy),
  - players move toward inputs they helped and away from inputs they misled,
  - they take on the labels of the inputs they played with,
  - crowded players push apart and nobody leaves the ground,
  - everything drifts on its own momentum, slowed by friction.

No backpropagation and no loss gradient are computed anywhere.
"""
import numpy as np


def sqdist(a, b):
    d = (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T
    return np.maximum(d, 0.0)


def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


class TagNetwork:
    def __init__(self, n_nodes, n_classes, reach=5.0, ticks=6, together=0.5, match=0.5,
                 play_along=0.5, carry=0.0, pull=0.5, absorb=0.3, spread=0.05,
                 friction=0.8, dt=0.5, moving=True, readout="journey", seed=0):
        self.n_nodes = n_nodes
        self.n_classes = n_classes
        self.reach = reach              # roughly how many players an input plays with at once
        self.ticks = ticks              # how long each journey lasts
        self.together = together        # how much it keeps with its group
        self.match = match              # how much it matches the moves it has seen
        self.play_along = play_along    # how much nearby players move with it
        self.carry = carry              # how much of that play carries over to the next rounds
        self.pull = pull                # how hard players react to the inputs they met
        self.absorb = absorb            # how fast players take on labels
        self.spread = spread            # how hard crowded players push apart
        self.friction = friction        # keeps the endless loop from blowing up
        self.dt = dt
        self.moving = moving            # False = players never change position (ablation)
        self.readout = readout          # "journey" = whole path, "end" = last tick only
        self.rng = np.random.default_rng(seed)

    def init_from(self, X):
        """Drop the players onto random data points. They know nothing yet."""
        idx = self.rng.choice(len(X), self.n_nodes, replace=len(X) < self.n_nodes)
        self.pos = X[idx] + 0.01 * self.rng.normal(size=(self.n_nodes, X.shape[1]))
        self.vel = np.zeros_like(self.pos)
        self.val = np.full((self.n_nodes, self.n_classes), 1.0 / self.n_classes)
        self.center = X.mean(0)
        self.radius = float(np.quantile(np.linalg.norm(X - self.center, axis=1), 0.95))
        self.sigma = self._calibrate(X[self.rng.choice(len(X), min(len(X), 500), replace=False)])
        return self

    def _calibrate(self, X):
        """Pick the playing distance so each input plays with about `reach` players, in any dimension."""
        d2 = sqdist(X, self.pos)
        lo, hi = -10.0, 10.0
        for _ in range(50):
            mid = (lo + hi) / 2
            t = softmax(-d2 / (2 * np.exp(mid) ** 2))
            n = np.exp(-(t * np.log(t + 1e-300)).sum(1)).mean()
            lo, hi = (lo, mid) if n > self.reach else (mid, hi)
        return float(np.exp((lo + hi) / 2))

    def journey(self, X):
        """One journey per input. Returns who it played with on each tick (T x B x N),
        its path (B x T+1 x D), and how far the play moved each player (N x D, batch mean)."""
        pos = np.repeat(self.pos[None], len(X), 0)   # every journey plays on its own copy
        drift = self.dt * self.vel
        seen = np.zeros_like(pos)
        moved = np.zeros_like(pos)
        p, u = X.copy(), np.zeros_like(X)
        ticks, path = [], [p.copy()]
        for _ in range(self.ticks):
            near = softmax(-((pos - p[:, None, :]) ** 2).sum(-1) / (2 * self.sigma ** 2))
            ticks.append(near)
            group = np.einsum("bn,bnd->bd", near, pos)
            watched = np.einsum("bn,bnd->bd", near, seen)
            u = self.friction * u + self.dt * (self.together * (group - p) + self.match * (watched - u))
            p = p + self.dt * u
            along = self.play_along * near[:, :, None] * (self.dt * u)[:, None, :]
            seen = drift[None] + along
            pos = pos + seen
            moved += along
            path.append(p.copy())
        return np.stack(ticks), np.stack(path, 1), moved.mean(0)

    def _tags(self, ticks):
        return ticks.mean(0) if self.readout == "journey" else ticks[-1]

    def predict_proba(self, X, chunk=256):
        return np.concatenate([self._tags(self.journey(X[i:i + chunk])[0]) @ self.val
                               for i in range(0, len(X), chunk)])

    def predict(self, X):
        return self.predict_proba(X).argmax(1)

    def _crowding(self):
        k = np.exp(-sqdist(self.pos, self.pos) / (2 * self.sigma ** 2))
        np.fill_diagonal(k, 0.0)
        return self.pos * k.sum(1, keepdims=True) - k @ self.pos

    def _wall(self):
        """Players that leave the ground get pushed back on."""
        out = self.pos - self.center
        r = np.linalg.norm(out, axis=1, keepdims=True)
        return -np.maximum(0.0, r - self.radius) * out / (r + 1e-12)

    def step(self, X, y):
        """One round of journeys on a batch of inputs."""
        Y = np.eye(self.n_classes)[y]
        ticks, _, moved = self.journey(X)
        tags = self._tags(ticks)
        pred = tags @ self.val
        err = Y - pred

        got = tags.sum(0)                                   # how much each player was played with
        typical = len(X) / self.n_nodes
        strength = np.minimum(1.0, got / typical)[:, None]  # rarely-met players react less
        share = tags.T / (got[:, None] + 1e-12)             # N x B: who it played with

        if self.moving:
            # >0 when this player's value pulls the input's answer toward the truth
            helps = self.val @ err.T - (pred * err).sum(1)[None, :]
            w = share * helps
            toward = w @ X - w.sum(1, keepdims=True) * self.pos
            force = self.pull * strength * toward + self.spread * self._crowding() + self._wall()
            force = force + self.carry * moved / (self.ticks * self.dt)   # the play carries over
            self.vel = self.friction * self.vel + self.dt * force
            self.pos = self.pos + self.dt * self.vel

        self.val += self.absorb * strength * (share @ Y - self.val)
        return float((pred.argmax(1) == y).mean())

    def live(self, X, y, batch=32):
        """The endless loop: keep playing rounds of journeys on random batches forever."""
        while True:
            idx = self.rng.integers(0, len(X), batch)
            yield self.step(X[idx], y[idx])

    def speed(self):
        return float(np.sqrt((self.vel ** 2).sum(1)).mean())
