"""Live tag: the learning rule is a tag network running on the real clock.

Rules, as given:
- A neural network only reads the inputs. It never learns and never steers;
  it grows (more units) when the inputs need more room.
- The core is the tag network, and it is the learning rule. Its players are
  the weights. It never stops learning, and new players keep joining.
- Every instant the ground changes (new data lands) and that change is
  calculated. The player it hits hardest becomes "it" (with `taggers` > 1,
  that many of the hardest-hit players are "it" at once and share the tags).
- Tags pass at infinite speed and can't be traced: nobody sees who tagged
  whom, only how many times each player got tagged. Tags travel between
  players close in space and in time, and slow players are easier to catch.
- A player's count sets how far it moves; the ground under it sets the
  direction. Hundreds move at once. The whole move is judged on the ground:
  if the game got worse, they pull back.
- Time is like space: every player has a place in time, and the clock only
  goes forward. Everything runs on real time: the longer an instant lasts, the
  more tags fly.
- New players join where tags keep piling up.
- The answer is the players' journey, averaged over real time.

No backpropagation and no gradients anywhere.
"""
import math
import time

import torch

DEV = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


class GrowingReader:
    """A fixed neural network that only reads inputs. It grows when the inputs need more room."""

    def __init__(self, n_in, width, seed=0):
        self.g = torch.Generator().manual_seed(seed)
        self.n_in = n_in
        self.W = torch.empty(n_in, 0, device=DEV)
        self.b = torch.empty(0, device=DEV)
        self.grow(width)

    def grow(self, extra):
        self.W = torch.cat([self.W, (torch.randn(self.n_in, extra, generator=self.g) / self.n_in ** 0.5).to(DEV)], 1)
        self.b = torch.cat([self.b, torch.randn(extra, generator=self.g).to(DEV)])

    @property
    def width(self):
        return self.W.shape[1]

    def __call__(self, X):
        return torch.tanh(X @ self.W + self.b)


class LiveTag:
    def __init__(self, reader, n_classes, players=64, max_players=4096, max_width=4096,
                 tag_rate=4000.0, carry=0.95, reach=0.1, reach_time=2.0, pace=0.1,
                 ridge=1e-2, memory=5.0, pile=4.0, stall=20.0, taggers=1, seed=0):
        self.read, self.K = reader, n_classes
        self.max_players, self.max_width = max_players, max_width
        self.tag_rate = tag_rate        # tags launched per real second
        self.carry = carry              # chance a tag keeps going after each hop
        self.reach = reach              # how close in space a player must be to get tagged
        self.reach_time = reach_time    # how close in time (seconds)
        self.pace = pace                # how far one tag moves a player
        self.ridge = ridge              # how far a player can go in one move
        self.memory = memory            # seconds: how long the journey and piled-up tags are remembered
        self.pile = pile                # tags piling this far above average bring in a new player
        self.stall = stall              # seconds without progress before the reader grows
        self.taggers = taggers          # how many players are "it" at once (they share the tags);
                                        # 0 or less counts back from everyone: -1 = all but one
        self.g = torch.Generator().manual_seed(seed)
        self.n0 = players

    def start(self, stream):
        self.stream = stream
        D, N = self.read.width, self.n0
        self.A = (torch.randn(N, D, generator=self.g) / D ** 0.5).to(DEV)
        self.c = (0.5 * torch.randn(N, generator=self.g)).to(DEV)
        self.B = torch.zeros(N, self.K, device=DEV)
        self.b0 = torch.zeros(self.K, device=DEV)
        self.when = torch.zeros(N, device=DEV)       # each player's place in time
        self.speed = torch.zeros(N, device=DEV)
        self.heat = torch.zeros(N, device=DEV)       # piled-up tags, fading with time
        self.mA, self.mc, self.mB, self.mb0 = self.A.clone(), self.c.clone(), self.B.clone(), self.b0.clone()
        self.t0 = time.monotonic()
        self.now = 0.0
        self.ground = None
        self.last_check, self.last_ground = 0.0, None
        self.instants = self.moved = 0
        return self

    @property
    def players(self):
        return self.A.shape[0]

    # ---- the cascade: instant, untraceable, only counts come out ----

    def _cascade(self, its):
        a = self.A / (self.A.norm(dim=1, keepdim=True) + 1e-8)
        space = torch.exp(-(1 - a @ a.T) / self.reach)
        gap = (self.when[:, None] - self.when[None, :]).abs()
        timing = torch.exp(-gap / self.reach_time)
        catch = torch.exp(-self.speed / (self.speed.mean() + 1e-8))
        P = space * timing * catch[None, :]
        P.fill_diagonal_(0)
        P = P / (P.sum(1, keepdim=True) + 1e-12)
        v = torch.zeros(self.players, device=DEV)
        v[its] = 1.0 / len(its)
        total = v.clone()
        for _ in range(60):
            v = self.carry * (v @ P)
            total += v
        return total

    def _decide(self, its, dt):
        """The tags fly at infinite speed; only how many times each player got tagged comes out."""
        return torch.poisson((self._cascade(its) * self.tag_rate * dt).cpu(), generator=self.g).to(DEV)

    # ---- one real instant ----

    def instant(self):
        now = time.monotonic() - self.t0
        dt, self.now = now - self.now, now
        X, Y = next(self.stream)                                   # the ground changes
        H = self.read(X)
        n = float(len(H))
        Phi = torch.tanh(H @ self.A.T + self.c)
        self.b0 += (Y - Phi @ self.B - self.b0).mean(0)
        Out = Phi @ self.B + self.b0
        R = Y - Out
        before = (R ** 2).mean()
        self.ground = before.item() if self.ground is None else 0.9 * self.ground + 0.1 * before.item()

        hit = (Phi.T @ R).norm(dim=1)
        k = self.taggers if self.taggers > 0 else self.players + self.taggers
        its = hit.topk(max(1, min(k, self.players))).indices      # hit hardest by the change
        counts = self._decide(its, dt)
        M = counts.nonzero()[:, 0]
        if len(M):
            self._move(M, counts[M], H, Phi, Y, R, Out, before, n)
        fade = math.exp(-dt / self.memory)
        self.heat = self.heat * fade + counts
        k = 1 - fade
        self.mA += k * (self.A - self.mA)
        self.mc += k * (self.c - self.mc)
        self.mB += k * (self.B - self.mB)
        self.mb0 += k * (self.b0 - self.mb0)
        self._join()
        self._grow_reader()
        self.instants += 1
        return len(M)

    def _move(self, M, cnt, H, Phi, Y, R, Out, before, n):
        """Each tagged player: the ground under it sets the direction, its count sets how far."""
        PhiM, BM = Phi[:, M], self.B[M]
        d = (PhiM ** 2).mean(0)
        Bstar = ((PhiM.T @ R) / n + d[:, None] * BM) / (d[:, None] + 1e-3)
        want = (R @ Bstar.T + PhiM * (BM * Bstar).sum(1)[None, :]) / ((Bstar ** 2).sum(1)[None, :] + 1e-6)
        Z = torch.atanh(want.clamp(-0.9, 0.9))
        Minv = torch.linalg.inv((H @ H.T).cpu() + self.ridge * n * torch.eye(len(H))).to(DEV)
        Astar = self.A[M] + (H.T @ (Minv @ (Z - self.c[M] - H @ self.A[M].T))).T
        cstar = (Z - H @ Astar.T).mean(0)
        step = (1 - torch.exp(-self.pace * cnt))[:, None]
        for _ in range(16):                                         # pull back until the game is better
            A_new = self.A[M] + step * (Astar - self.A[M])
            c_new = self.c[M] + step[:, 0] * (cstar - self.c[M])
            B_new = BM + step * (Bstar - BM)
            Phi_new = torch.tanh(H @ A_new.T + c_new)
            Out_new = Out + Phi_new @ B_new - PhiM @ BM
            if ((Y - Out_new) ** 2).mean() < before:
                self.speed[M] = (A_new - self.A[M]).norm(dim=1) + (B_new - BM).norm(dim=1)
                self.A[M], self.c[M], self.B[M] = A_new, c_new, B_new
                self.when[M] = self.now
                self.moved += len(M)
                return
            step = step / 2                                          # the game got worse: pull back

    def _join(self):
        """New players join where tags keep piling up."""
        if self.players >= self.max_players:
            return
        k = int(self.heat.argmax())
        if self.heat[k] < self.pile * (self.heat.mean() + 1e-8):
            return
        D = self.A.shape[1]
        a = self.A[k] + 0.1 * self.A[k].norm() / D ** 0.5 * torch.randn(D, generator=self.g).to(DEV)
        grow = lambda T, v: torch.cat([T, v[None]])
        self.A, self.mA = grow(self.A, a), grow(self.mA, a)
        self.c, self.mc = grow(self.c, self.c[k]), grow(self.mc, self.c[k])
        zero = torch.zeros(self.K, device=DEV)
        self.B, self.mB = grow(self.B, zero), grow(self.mB, zero)
        self.when = grow(self.when, torch.tensor(self.now, device=DEV))
        self.speed = grow(self.speed, torch.tensor(0.0, device=DEV))
        self.heat[k] /= 2
        self.heat = grow(self.heat, torch.tensor(0.0, device=DEV))

    def _grow_reader(self):
        """When progress stalls, the reader grows to give the inputs more room."""
        if self.now - self.last_check < self.stall:
            return
        stalled = self.last_ground is not None and self.ground > 0.99 * self.last_ground
        self.last_check, self.last_ground = self.now, self.ground
        if stalled and self.read.width < self.max_width:
            extra = min(256, self.max_width - self.read.width)
            self.read.grow(extra)
            pad = torch.zeros(self.players, extra, device=DEV)
            self.A, self.mA = torch.cat([self.A, pad], 1), torch.cat([self.mA, pad.clone()], 1)

    @torch.no_grad()
    def predict(self, X, chunk=2048):
        out = []
        for i in range(0, len(X), chunk):
            H = self.read(X[i:i + chunk])
            out.append((torch.tanh(H @ self.mA.T + self.mc) @ self.mB + self.mb0).argmax(1))
        return torch.cat(out)
