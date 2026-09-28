"""Progressive tag: one game that never restarts.

The core is an ordinary small neural network whose weights are players. The tag
keeps passing between them; whoever is "it" makes a move, keeps it if the
network did better on the data arriving right now and turns back if not, then
passes the tag on.

The players think with a brain, a tiny neural network whose weights are players
too, and that brain's players think with a brain of their own, up to the top,
which thinks with itself. Every level plays at the same time, in the same game.
A brain player's move is judged live: while it's on trial, the level below
plays half its passes with the old brain and half with the new one, and the move
stays only if it clearly did better. Nothing is restarted or replayed; each
moment builds on the last.
"""
import numpy as np

from recursive_tag import BRAIN, BRAIN_NEIGHBORS, fresh_brain


class Players:
    """The weight-players of one level and the tag passing between them."""

    def __init__(self, values, neighbors, v0, rng):
        n = len(values)
        self.values, self.neighbors, self.v0, self.rng = values, neighbors, v0, rng
        self.v = v0 * rng.choice([-1.0, 1.0], n)
        self.last, self.idle, self.going = np.zeros(n), np.zeros(n), 0.5
        self.it = int(rng.integers(n))
        self.passes = self.kept = 0

    def _feel(self, idx):
        return np.stack([
            self.last[idx],
            np.clip(np.log(np.abs(self.v[idx]) / self.v0) / 5, -2, 2),
            np.log1p(self.idle[idx]) / 5,
            np.full(len(idx), self.going - 0.5),
        ], 1)

    def propose(self, brain):
        """Whoever is "it" decides its move with the brain it's given."""
        self._cand = self.neighbors[self.it]
        self._mind = np.tanh(BRAIN.forward(brain, self._feel(np.concatenate([[self.it], self._cand]))))
        self._step = self.v[self.it] * np.exp(self._mind[0, 0])
        return self.it, self.values[self.it] + self._step

    def settle(self, kept):
        """The move has been judged: keep it or turn back, then pass the tag on."""
        j = self.it
        if kept:
            self.values[j] += self._step
            self.v[j], self.last[j] = 1.2 * self._step, 1.0
            self.going = 0.98 * self.going + 0.02
            self.kept += 1
        else:
            self.v[j], self.last[j] = -0.5 * self._step, -1.0
            self.going *= 0.98
        self.v[j] = np.sign(self.v[j]) * max(abs(self.v[j]), 1e-3 * self.v0)
        self.idle += 1
        self.idle[j] = 0
        score = 2 * np.log1p(self.idle[self._cand]) + 3 * self._mind[1:, 1]
        p = np.exp(score - score.max())
        self.it = int(self._cand[self.rng.choice(len(self._cand), p=p / p.sum())])
        self.passes += 1


class BrainLevel:
    """A brain whose weights are players, judging its own moves while the game goes on."""

    def __init__(self, rng, window, sure, upper=None, seed=0):
        self.p = Players(fresh_brain(seed), BRAIN_NEIGHBORS, 0.3, rng)
        self.window, self.sure, self.upper = window, sure, upper
        self.trial = None

    def pick(self):
        """Called by the level below before each of its passes: which brain to play with."""
        if self.trial is None:
            self._start()
        new = bool(self.p.rng.random() < 0.5)
        return (self.challenger if new else self.p.values), new

    def _start(self):
        brain, self._upper_new = self.upper.pick() if self.upper else (self.p.values, None)
        j, value = self.p.propose(brain)
        self.challenger = self.p.values.copy()
        self.challenger[j] = value
        self.trial = ([], [])

    def report(self, new, outcome):
        """The level below tells how its pass went; decide once both sides have played enough."""
        self.trial[new].append(outcome)
        old, fresh = map(np.array, self.trial)
        if min(len(old), len(fresh)) < self.window // 2:
            return
        diff = fresh.mean() - old.mean()
        se = np.sqrt(old.var() / len(old) + fresh.var() / len(fresh)) + 1e-12
        kept = diff > self.sure * se
        self.p.settle(kept)
        if self.upper:
            self.upper.report(self._upper_new, diff if kept else 0.0)
        self.trial = None


class ProgressiveTag:
    """The whole game: a core network plus a stack of brains, all playing at once."""

    def __init__(self, net, theta, levels=2, windows=(200, 20), sure=1.0, seed=0):
        self.net, self.rng = net, np.random.default_rng(seed)
        self.core = Players(theta, net.neighbors(), 0.1, self.rng)
        self.brains, upper = [], None
        for k in reversed(range(levels)):
            upper = BrainLevel(self.rng, windows[min(k, len(windows) - 1)], sure, upper, seed=seed + k)
            self.brains.insert(0, upper)
        self.base = fresh_brain(seed)

    def play(self, X, y):
        """One pass of the core on the data arriving right now."""
        top = self.brains[0] if self.brains else None
        brain, new = top.pick() if top else (self.base, None)
        j, value = self.core.propose(brain)
        th = self.core.values
        before = self.net.loss(th, X, y)
        old = th[j]
        th[j] = value
        after = self.net.loss(th, X, y)
        th[j] = old
        kept = after < before
        self.core.settle(kept)
        if top:
            top.report(new, (before - after) / before if kept else 0.0)

    @property
    def theta(self):
        return self.core.values
