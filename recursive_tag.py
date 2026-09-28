"""Recursive tag: neural networks whose weights are players, whose players think
with neural networks, whose weights are players again.

Outer level: an ordinary small neural network takes the input and gives the
answer. Its weights are not nudged by gradients. They are players in a game of
tag that never stops: whoever is "it" makes a move (changes its value), keeps
the move if the network got better and turns back if it didn't, then passes the
tag to a player it is connected to. The endless passing settles the weights.

Inside every player is a brain: a tiny neural network that decides how big a
move to make and whom to pass the tag to. The brain's own weights are players in
the same kind of game, played with the same brain. Each level of recursion, the
brain replays the game on itself and comes out as the brain for the next level.
A fresh brain has random inner weights and a silent (all-zero) output, so it
plays the plain base rule until the game teaches it otherwise.
"""
import numpy as np


class MLP:
    """A plain neural network (tanh hidden layers). All weights live in one flat vector."""

    def __init__(self, sizes):
        self.sizes = sizes
        self.shapes = [s for a, b in zip(sizes[:-1], sizes[1:]) for s in ((a, b), (b,))]
        self.n = sum(int(np.prod(s)) for s in self.shapes)

    def unpack(self, theta):
        out, i = [], 0
        for s in self.shapes:
            k = int(np.prod(s))
            out.append(theta[i:i + k].reshape(s))
            i += k
        return out

    def init(self, rng):
        parts = []
        for s in self.shapes:
            parts.append(rng.normal(0, 1 / np.sqrt(s[0]), s).ravel() if len(s) == 2 else np.zeros(s))
        return np.concatenate(parts)

    def forward(self, theta, X):
        p = self.unpack(theta)
        h = X
        for j in range(0, len(p), 2):
            h = h @ p[j] + p[j + 1]
            if j + 2 < len(p):
                h = np.tanh(h)
        return h

    def loss(self, theta, X, y):
        z = self.forward(theta, X)
        z = z - z.max(1, keepdims=True)
        return float(np.mean(np.log(np.exp(z).sum(1)) - z[np.arange(len(y)), y]))

    def accuracy(self, theta, X, y):
        return float((self.forward(theta, X).argmax(1) == y).mean())

    def neighbors(self):
        """Players are connected when their weights touch the same neuron."""
        touch, offset = [], [0] + list(np.cumsum(self.sizes))
        for layer in range(len(self.sizes) - 1):
            a, b = self.sizes[layer], self.sizes[layer + 1]
            for i in range(a):
                for j in range(b):
                    touch.append({offset[layer] + i, offset[layer + 1] + j})
            touch.extend({offset[layer + 1] + j} for j in range(b))
        by_neuron = {}
        for k, ns in enumerate(touch):
            for n in ns:
                by_neuron.setdefault(n, set()).add(k)
        return [np.array(sorted(set().union(*(by_neuron[n] for n in ns)) - {k})) for k, ns in enumerate(touch)]


BRAIN = MLP([4, 6, 2])          # what's inside every player: features -> (move size, pass score)
BRAIN_NEIGHBORS = BRAIN.neighbors()


class TagGame:
    """Weights are players; the tag passes between them; the play settles them."""

    def __init__(self, n, neighbors, brain, seed, v0=0.1, logic=True):
        self.n, self.neighbors, self.brain, self.v0 = n, neighbors, brain, v0
        self.logic = logic              # False = pass the tag to anyone at random (ablation)
        self.rng = np.random.default_rng(seed)

    def _feel(self, idx):
        return np.stack([
            self.last[idx],                                               # did my last move help?
            np.clip(np.log(np.abs(self.v[idx]) / self.v0) / 5, -2, 2),    # how big my moves are now
            np.log1p(self.idle[idx]) / 5,                                 # how long since I had the tag
            np.full(len(idx), self.going - 0.5),                          # how the game is going lately
        ], 1)

    def _think(self, idx):
        return np.tanh(BRAIN.forward(self.brain, self._feel(idx)))

    def play(self, theta, loss, passes, curve_every=0):
        n = self.n
        self.v = self.v0 * self.rng.choice([-1.0, 1.0], n)
        self.last, self.idle, self.going = np.zeros(n), np.zeros(n), 0.5
        it, E, curve = int(self.rng.integers(n)), loss(theta), []
        for t in range(passes):
            cand = self.neighbors[it]
            mind = self._think(np.concatenate([[it], cand]))
            step = self.v[it] * np.exp(mind[0, 0])
            old = theta[it]
            theta[it] = old + step
            E2 = loss(theta)
            if E2 < E:
                E, self.v[it], self.last[it] = E2, 1.2 * step, 1.0
                self.going = 0.98 * self.going + 0.02
            else:
                theta[it], self.v[it], self.last[it] = old, -0.5 * step, -1.0
                self.going = 0.98 * self.going
            self.v[it] = np.sign(self.v[it]) * max(abs(self.v[it]), 1e-3 * self.v0)
            self.idle += 1
            self.idle[it] = 0
            if self.logic:
                score = 2 * np.log1p(self.idle[cand]) + 3 * mind[1:, 1]
                p = np.exp(score - score.max())
                it = int(cand[self.rng.choice(len(cand), p=p / p.sum())])
            else:
                it = int(self.rng.integers(n))
            if curve_every and t % curve_every == 0:
                curve.append(E)
        return theta, E, curve


def play_network(net, task, brain, passes, seed, logic=True, curve_every=0):
    X, y = task["Xtr"], task["ytr"]
    game = TagGame(net.n, task["neighbors"], brain, seed, logic=logic)
    return game.play(task["theta0"].copy(), lambda th: net.loss(th, X, y), passes, curve_every)


def brain_quality(brain, net, tasks, passes):
    """How well games played with this brain train fresh networks (lower is better)."""
    return float(np.mean([play_network(net, t, brain, passes, seed=t["seed"])[1] for t in tasks]))


def fresh_brain(seed=0):
    """Random inner weights, silent output: behaves exactly like the base rule, but any single
    output weight the game moves changes behaviour (an all-zero brain can never get started)."""
    W1, b1, W2, b2 = BRAIN.unpack(BRAIN.init(np.random.default_rng(seed)))
    b1[:] = np.random.default_rng(seed + 1).normal(0, 0.5, b1.shape)
    return np.concatenate([W1.ravel(), b1, np.zeros(W2.size), np.zeros(b2.size)])


def grow_brains(net, tasks, levels, inner_passes, outer_passes, log=print):
    """Level 0 is a fresh brain. Each level, the brain plays tag on its own weights."""
    brains = [fresh_brain()]
    log(f"level 0: quality {brain_quality(brains[0], net, tasks, outer_passes):.4f}")
    for level in range(1, levels + 1):
        game = TagGame(BRAIN.n, BRAIN_NEIGHBORS, brains[-1], seed=1000 + level, v0=0.3)
        phi, q, _ = game.play(brains[-1].copy(), lambda b: brain_quality(b, net, tasks, outer_passes), inner_passes)
        brains.append(phi)
        log(f"level {level}: quality {q:.4f}")
    return brains
