"""Tag core, built to the design as given.

- The neural network is only for inputs: a fixed network reads each input. It
  never learns and never steers.
- The core is in control, and its weights are the players. Each player is one
  unit of the core: a position in the vector space the reader lays out, plus
  what it adds to the answer.
- One player is "it" at a time and the tag passes continuously. Whoever is "it"
  isn't nudged: it calculates where it should be, given where everyone else is
  and where they're heading (it reads their moves), then runs there at its own
  speed: part of the way at once, and its momentum carries it the rest.
- The other players are never static: they keep drifting on their last move
  while the tag is elsewhere.
- A move is judged by whether the whole game got better. Kept moves speed a
  player up; bad ones turn it back and slow it down. Nobody wins; they all work
  on the same answer.
- The tag passes by logic, from distance and speed in the vector space: to a
  nearby, catchable player that still has far to go.
- The game never restarts. Data streams through a window that keeps changing,
  so the ground keeps moving and nothing repeats.
- The answer comes from the players' whole journey (their positions averaged
  along the way), not only where they are at the end.
"""
import torch

DEV = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


class Reader:
    """A fixed neural network that turns an input into a reading. Only for inputs."""

    def __init__(self, n_in, n_out, seed=0):
        g = torch.Generator().manual_seed(seed)
        self.W = (torch.randn(n_in, n_out, generator=g) / n_in ** 0.5).to(DEV)
        self.b = torch.randn(n_out, generator=g).to(DEV)

    def __call__(self, X):
        return torch.tanh(X @ self.W + self.b)


class TagCore:
    def __init__(self, n_players, n_classes, window=4096, refresh=64, fresh=256, ridge=1e-2,
                 friction=0.5, journey=0.999, read_moves=True, logic=True, seed=0):
        self.P, self.K = n_players, n_classes
        self.window, self.refresh, self.fresh = window, refresh, fresh
        self.ridge = ridge              # how far "it" can go in one move (bigger = shorter moves)
        self.friction = friction        # how long players keep drifting on their last move
        self.journey = journey          # how much of the journey the answer remembers
        self.read_moves = read_moves    # False = "it" ignores where the others are heading (ablation)
        self.logic = logic              # False = the tag goes to anyone at random (ablation)
        self.g = torch.Generator().manual_seed(seed)
        self.passes = 0

    # ---- the ground: a window of recent data that keeps sliding ----

    def start(self, stream):
        self.stream = stream
        H, Y = next(stream)
        while len(H) < self.window:
            h, y = next(stream)
            H, Y = torch.cat([H, h]), torch.cat([Y, y])
        self.H, self.Y = H[: self.window], Y[: self.window]
        D = self.H.shape[1]
        self.A = torch.randn(self.P, D, generator=self.g).to(DEV) / D ** 0.5
        self.c = (0.5 * torch.randn(self.P, generator=self.g)).to(DEV)
        self.B = torch.zeros(self.P, self.K, device=DEV)
        self.b0 = self.Y.mean(0)
        self.Va, self.Vb = torch.zeros_like(self.A), torch.zeros_like(self.B)
        self.speed = torch.full((self.P,), 0.5, device=DEV)
        self.idle = torch.zeros(self.P, device=DEV)
        self.it = int(torch.randint(self.P, (1,), generator=self.g))
        self.oldest = 0
        self._rebuild()
        self.mA, self.mc, self.mB, self.mb0 = self.A.clone(), self.c.clone(), self.B.clone(), self.b0.clone()
        return self

    def _rebuild(self):
        self.Phi = torch.tanh(self.H @ self.A.T + self.c)
        self.Out = self.Phi @ self.B + self.b0
        self.R = self.Y - self.Out
        G = (self.H.T @ self.H / self.window).cpu() + self.ridge * torch.eye(self.H.shape[1])
        self.Ginv = torch.cholesky_inverse(torch.linalg.cholesky(G)).to(DEV)

    def _slide(self):
        """New data flows onto the ground; the oldest leaves."""
        h, y = next(self.stream)
        n = min(len(h), self.fresh)
        idx = (torch.arange(n) + self.oldest) % self.window
        self.oldest = int((self.oldest + n) % self.window)
        self.H[idx.to(DEV)], self.Y[idx.to(DEV)] = h[:n], y[:n]
        self._rebuild()

    # ---- one pass of the tag ----

    def play(self):
        j = self.it
        # everyone keeps running on their last move
        drift = self.Vb.clone()
        self.B += drift
        self.Out += self.Phi @ drift
        self.Vb *= self.friction
        self.b0 = self.b0 + (self.Y - self.Out).mean(0)
        self.Out = self.Phi @ self.B + self.b0
        self.R = self.Y - self.Out

        phi, b = self.Phi[:, j], self.B[j]
        # what j should cover: the residual, plus its own share, minus where the others are heading
        Rj = self.R + phi[:, None] * b[None, :]
        if self.read_moves:
            Rj = Rj - (self.Phi @ self.Vb - phi[:, None] * self.Vb[j][None, :])
        n = float(self.window)

        # calculate, don't nudge: where j's weights should be
        bstar = (phi @ Rj / n) / (phi @ phi / n + 1e-3)
        want = (Rj @ bstar) / (bstar @ bstar + 1e-6)
        z = torch.atanh(want.clamp(-0.9, 0.9))
        rhs = self.H.T @ (z - self.c[j]) / n + self.ridge * self.A[j]
        astar = self.Ginv @ rhs
        cstar = (z - self.H @ astar).mean()
        s = self.speed[j]
        a_new = self.A[j] + s * (astar - self.A[j])
        c_new = self.c[j] + s * (cstar - self.c[j])
        phi_new = torch.tanh(self.H @ a_new + c_new)
        b_fit = (phi_new @ Rj / n) / (phi_new @ phi_new / n + 1e-3)
        run = s * (b_fit - b)                      # the whole way it means to go
        f = self.friction
        b_new = b + (1 - f) * run                  # part now; momentum carries the rest

        # judge: did the whole game get better?
        Out_new = self.Out + phi_new[:, None] * b_new[None, :] - phi[:, None] * b[None, :]
        if ((self.Y - Out_new) ** 2).mean() < (self.R ** 2).mean():
            self.Va[j], self.Vb[j] = a_new - self.A[j], f * (1 - f) * run
            self.A[j], self.c[j], self.B[j] = a_new, c_new, b_new
            self.Phi[:, j], self.Out = phi_new, Out_new
            self.R = self.Y - self.Out
            self.speed[j] = torch.clamp(s * 1.25, max=1.0)
        else:
            self.Va[j].zero_()
            self.Vb[j].zero_()
            self.speed[j] = torch.clamp(s * 0.5, min=0.02)

        # the answer remembers the journey
        k = 1 - self.journey
        self.mA += k * (self.A - self.mA)
        self.mc += k * (self.c - self.mc)
        self.mB += k * (self.B - self.mB)
        self.mb0 += k * (self.b0 - self.mb0)

        self._pass_tag(j)
        self.passes += 1
        if self.passes % self.refresh == 0:
            self._slide()

    def _pass_tag(self, j):
        self.idle += 1
        self.idle[j] = 0
        if not self.logic:
            self.it = int(torch.randint(self.P, (1,), generator=self.g))
            return
        # distance in the vector space
        a = self.A / (self.A.norm(dim=1, keepdim=True) + 1e-8)
        dist = 1 - a @ a[j]
        # how far each player still has to go to cover the residual
        gap = ((self.Phi.T @ self.R) / (self.Phi.pow(2).sum(0)[:, None] + 1e-3)).norm(dim=1)
        # fast players are harder to catch
        run = self.Va.norm(dim=1) + self.Vb.norm(dim=1)
        score = torch.log(gap + 1e-12) - dist / 0.1 - run / (run.mean() + 1e-12) + torch.log1p(self.idle)
        score = torch.nan_to_num(score, nan=-1e9, posinf=1e9, neginf=-1e9)
        score[j] = -1e9
        p = torch.softmax(score, 0).cpu()
        self.it = int(torch.multinomial(p, 1, generator=self.g))

    # ---- answers ----

    @torch.no_grad()
    def predict(self, H, journey=True, chunk=2048):
        A, c, B, b0 = (self.mA, self.mc, self.mB, self.mb0) if journey else (self.A, self.c, self.B, self.b0)
        return torch.cat([(torch.tanh(H[i:i + chunk] @ A.T + c) @ B + b0).argmax(1) for i in range(0, len(H), chunk)])
