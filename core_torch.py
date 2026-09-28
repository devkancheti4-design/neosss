"""The reader + core from core_tag.py, on the GPU for full-size datasets. Same rules."""
import torch

DEV = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


def sqdist(a, b):
    return ((a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T).clamp_min(0)


class Reader:
    """A fixed neural network that turns an input into a reading."""

    def __init__(self, n_in, n_out, scale=1.0, seed=0):
        g = torch.Generator().manual_seed(seed)
        self.W = (torch.randn(n_in, n_out, generator=g) * scale / n_in ** 0.5).to(DEV)
        self.b = torch.randn(n_out, generator=g).to(DEV)

    def __call__(self, X):
        return torch.tanh(X @ self.W + self.b)


class Core:
    def __init__(self, n_players, n_classes, reach=8.0, passes=10, agree=4.0, pull=0.5,
                 absorb=0.3, spread=0.05, friction=0.8, dt=0.5, seed=0):
        self.n, self.k = n_players, n_classes
        self.reach, self.passes, self.agree = reach, passes, agree
        self.pull, self.absorb, self.spread = pull, absorb, spread
        self.friction, self.dt = friction, dt
        self.g = torch.Generator().manual_seed(seed)

    def init_from(self, H):
        """Drop the players onto random readings. They know nothing yet."""
        idx = torch.randperm(len(H), generator=self.g)[: self.n]
        self.pos = H[idx.to(H.device)].clone()
        self.vel = torch.zeros_like(self.pos)
        self.val = torch.full((self.n, self.k), 1.0 / self.k, device=DEV)
        d2 = sqdist(H[:500], self.pos)
        lo, hi = -10.0, 10.0
        for _ in range(50):
            mid = (lo + hi) / 2
            t = torch.softmax(-d2 / (2 * torch.exp(torch.tensor(mid)) ** 2), 1)
            n = torch.exp(-(t * torch.log(t + 1e-30)).sum(1)).mean().item()
            lo, hi = (lo, mid) if n > self.reach else (mid, hi)
        self.sigma = float(torch.exp(torch.tensor((lo + hi) / 2)))
        return self

    def settle(self, H):
        """Where the tag spends its time, averaged over the settling (B x N)."""
        d2 = sqdist(H, self.pos)
        r = torch.exp(-(d2 - d2.min(1, keepdim=True).values) / (2 * self.sigma ** 2))
        where = r / r.sum(1, keepdim=True)
        if not self.passes:
            return where
        A = torch.exp(self.agree * self.val @ self.val.T)
        out = r @ A.T
        total = where.clone()
        for _ in range(self.passes):
            where = r * ((where / out) @ A)
            total += where
        return total / (self.passes + 1)

    @torch.no_grad()
    def predict(self, H, chunk=1024):
        return torch.cat([(self.settle(H[i:i + chunk]) @ self.val).argmax(1) for i in range(0, len(H), chunk)])

    def _crowding(self):
        k = torch.exp(-sqdist(self.pos, self.pos) / (2 * self.sigma ** 2))
        k.fill_diagonal_(0)
        return self.pos * k.sum(1, keepdim=True) - k @ self.pos

    @torch.no_grad()
    def learn(self, H, y):
        Y = torch.nn.functional.one_hot(y, self.k).float()
        tags = self.settle(H)
        pred = tags @ self.val
        err = Y - pred
        got = tags.sum(0)
        strength = torch.clamp(got / (len(H) / self.n), max=1.0)[:, None]
        share = tags.T / (got[:, None] + 1e-12)
        helps = self.val @ err.T - (pred * err).sum(1)[None, :]
        w = share * helps
        force = self.pull * strength * (w @ H - w.sum(1, keepdim=True) * self.pos) + self.spread * self._crowding()
        self.vel = self.friction * self.vel + self.dt * force
        self.pos = self.pos + self.dt * self.vel
        self.val += self.absorb * strength * (share @ Y - self.val)
