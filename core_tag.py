"""Reader and core.

The reader is a plain neural network with fixed weights. It only reads the
input; it never learns and never steers anything.

The core is in control. Its players stand on the ground the reader lays out
(the reader's output space), each carrying a value (what it believes the answer
is). The tag passes between them continuously, by the players' own logic:
whoever is "it" passes to players the input involves and to teammates who
agree with it. Nobody follows single passes; the core works with where the tag
spends its time over endless passes, and that settles. The answer is where the
tag keeps ending up, gathered over the whole settling.

The core learns by its own rules, with no gradients: players where the tag
settled take on the label, move toward inputs they helped and away from inputs
they misled, keep drifting on momentum, and push apart when crowded. The game
never restarts; every batch builds on the last.
"""
import numpy as np


def sqdist(a, b):
    d = (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T
    return np.maximum(d, 0.0)


def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


class Reader:
    """A fixed neural network that turns an input into a reading."""

    def __init__(self, n_in, n_out, scale=1.5, seed=0):
        rng = np.random.default_rng(seed)
        self.W = rng.normal(0, scale / np.sqrt(n_in), (n_in, n_out))
        self.b = rng.normal(0, 1.0, n_out)

    def __call__(self, X):
        return np.tanh(X @ self.W + self.b)


class Core:
    def __init__(self, n_players, n_classes, reach=8.0, passes=20, agree=4.0, pull=0.5,
                 absorb=0.3, spread=0.05, friction=0.8, dt=0.5, seed=0):
        self.n, self.k = n_players, n_classes
        self.reach = reach          # roughly how many players an input involves
        self.passes = passes        # passes per settling (0 = no passing, ablation)
        self.agree = agree          # how strongly "it" prefers teammates that agree with it
        self.pull, self.absorb, self.spread = pull, absorb, spread
        self.friction, self.dt = friction, dt
        self.rng = np.random.default_rng(seed)

    def init_from(self, H):
        """Drop the players onto random readings. They know nothing yet."""
        self.pos = H[self.rng.choice(len(H), self.n, replace=len(H) < self.n)].copy()
        self.vel = np.zeros_like(self.pos)
        self.val = np.full((self.n, self.k), 1.0 / self.k)
        d2 = sqdist(H[:500], self.pos)
        lo, hi = -10.0, 10.0
        for _ in range(50):
            mid = (lo + hi) / 2
            t = softmax(-d2 / (2 * np.exp(mid) ** 2))
            n = np.exp(-(t * np.log(t + 1e-300)).sum(1)).mean()
            lo, hi = (lo, mid) if n > self.reach else (mid, hi)
        self.sigma = float(np.exp((lo + hi) / 2))
        return self

    def settle(self, H):
        """Where the tag spends its time, averaged over the settling (B x N)."""
        d2 = sqdist(H, self.pos)
        r = np.exp(-(d2 - d2.min(1, keepdims=True)) / (2 * self.sigma ** 2))   # who the input involves
        where = r / r.sum(1, keepdims=True)                                     # the tag starts there
        if not self.passes:
            return where
        A = np.exp(self.agree * self.val @ self.val.T)                           # who agrees with whom
        out = r @ A.T                                                            # everyone "it" could pass to
        total = where.copy()
        for _ in range(self.passes):
            where = r * ((where / out) @ A)       # "it" passes to involved players that agree with it
            total += where
        return total / (self.passes + 1)

    def predict_proba(self, H):
        return self.settle(H) @ self.val

    def predict(self, H):
        return self.predict_proba(H).argmax(1)

    def _crowding(self):
        k = np.exp(-sqdist(self.pos, self.pos) / (2 * self.sigma ** 2))
        np.fill_diagonal(k, 0.0)
        return self.pos * k.sum(1, keepdims=True) - k @ self.pos

    def learn(self, H, y):
        Y = np.eye(self.k)[y]
        tags = self.settle(H)
        pred = tags @ self.val
        err = Y - pred
        got = tags.sum(0)
        strength = np.minimum(1.0, got / (len(H) / self.n))[:, None]
        share = tags.T / (got[:, None] + 1e-12)
        helps = self.val @ err.T - (pred * err).sum(1)[None, :]
        w = share * helps
        force = self.pull * strength * (w @ H - w.sum(1, keepdims=True) * self.pos) + self.spread * self._crowding()
        self.vel = self.friction * self.vel + self.dt * force
        self.pos = self.pos + self.dt * self.vel
        self.val += self.absorb * strength * (share @ Y - self.val)
