"""Long-delay recall: does the jar's recall stay flat as the delay grows, while backprop's decays?

Each episode: one of 8 symbols appears with a "remember this" flag, then D steps of random
noise, then a "recall now" flag; the answer is the symbol (chance 12.5%). Episodes run back
to back in one continuous stream for the jar and the reservoir (never reset). The LSTM is
trained by backprop through time on the same 2,000 training episodes. 500 validation
episodes pick settings; 500 test episodes are scored once.
"""
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch

from chase_game import ChaseGame

K = int(os.environ.get("SYMBOLS", 8))       # number of symbols (default 8)
DIM = K + 3                                 # symbol one-hot, remember flag, recall flag, noise
TRAIN, VAL, TEST = 2000, 500, 500
DELAYS = (5, 20, 100, 500, 1000)
GAMES = 200


def make_episodes(n, D, seed):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, K, n)
    X = np.zeros((n, D + 2, DIM), dtype=np.float32)
    X[np.arange(n), 0, y] = 1.0
    X[:, 0, K] = 1.0
    X[:, 1:D + 1, K + 2] = rng.normal(0, 1.0, (n, D))
    X[:, D + 1, K + 1] = 1.0
    return X, y


def ridge_classify(F, y):
    """Closed-form readout; strength picked on validation. Returns (val, test) accuracy."""
    tr, va, te = slice(0, TRAIN), slice(TRAIN, TRAIN + VAL), slice(TRAIN + VAL, None)
    mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-6
    Z = np.hstack([(F - mu) / sd, np.ones((len(F), 1))])
    Y = np.eye(K)[y[tr]]
    G, b = Z[tr].T @ Z[tr], Z[tr].T @ Y
    best = None
    for lam in (1e-2, 1, 100, 1e4):
        W = np.linalg.solve(G + lam * np.eye(len(G)), b)
        va_, te_ = ((Z[va] @ W).argmax(1) == y[va]).mean(), ((Z[te] @ W).argmax(1) == y[te]).mean()
        if best is None or va_ > best[0]:
            best = (va_, te_)
    return best


def stream_features(X, y, step_fn):
    """Run episodes back to back through GAMES parallel streams; keep the state at each recall step."""
    n, T, _ = X.shape
    per = n // GAMES
    order = np.arange(n).reshape(per, GAMES)              # round r: one episode per stream
    feats = np.zeros((n, 0), dtype=np.float32)
    rows = []
    for r in range(per):
        ep = order[r]
        for t in range(T):
            f = step_fn(torch.from_numpy(X[ep, t]))
        rows.append((ep, f))
    F = np.zeros((n, rows[0][1].shape[1]), dtype=np.float32)
    for ep, f in rows:
        F[ep] = f
    return F


def run_jar(X, y, hunt, seed):
    game = ChaseGame(300, GAMES, DIM, ticks=3, push=0.05, one_free=True, read="both", hunt=hunt, seed=seed)
    return ridge_classify(stream_features(X, y, lambda h: game.present(h).numpy()), y)


def run_esn(X, y, radius, leak, seed, n=500):
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((n, n)) * (rng.random((n, n)) < 0.05)
    W = torch.tensor(W * radius / np.max(np.abs(np.linalg.eigvals(W))), dtype=torch.float32)
    Win = torch.tensor(rng.uniform(-1, 1, (DIM, n)), dtype=torch.float32)
    s = {"x": torch.zeros(GAMES, n)}

    def step(h):
        s["x"] = (1 - leak) * s["x"] + leak * torch.tanh(s["x"] @ W.T + h @ Win)
        return s["x"].numpy()
    return ridge_classify(stream_features(X, y, step), y)


def run_lstm(X, y, seed, hidden=128, epochs=30):
    torch.manual_seed(seed)
    Xt, yt = torch.from_numpy(X), torch.from_numpy(y)
    net, head = torch.nn.LSTM(DIM, hidden, batch_first=True), torch.nn.Linear(hidden, K)
    opt = torch.optim.Adam(list(net.parameters()) + list(head.parameters()), lr=3e-3)
    tr, va, te = slice(0, TRAIN), slice(TRAIN, TRAIN + VAL), slice(TRAIN + VAL, None)
    g = torch.Generator().manual_seed(seed)
    acc = lambda s: (head(net(Xt[s])[0][:, -1]).argmax(1) == yt[s]).float().mean().item()
    best = (-1, -1)
    for _ in range(epochs):
        perm = torch.randperm(TRAIN, generator=g)
        for i in range(0, TRAIN, 64):
            idx = perm[i:i + 64]
            loss = torch.nn.functional.cross_entropy(head(net(Xt[idx])[0][:, -1]), yt[idx])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(list(net.parameters()) + list(head.parameters()), 1.0)
            opt.step()
        with torch.no_grad():
            v = acc(va)
            if v > best[0]:
                best = (v, acc(te))
    return best


def job(args):
    model, D, cfg = args
    torch.set_num_threads(2)
    X, y = make_episodes(TRAIN + VAL + TEST, D, seed=D)
    t0 = time.time()
    if model == "jar":
        res = run_jar(X, y, cfg, seed=0)
    elif model == "reservoir":
        res = run_esn(X, y, *cfg, seed=0)
    else:
        res = run_lstm(X, y, seed=0)
    return model, D, cfg, res, time.time() - t0


if __name__ == "__main__":
    t0 = time.time()
    jobs = [("lstm", D, None) for D in DELAYS]
    jobs += [("jar", D, h) for D in DELAYS for h in (0.005, 0.02, 0.04)]
    jobs += [("reservoir", D, (r, a)) for D in DELAYS for r in (0.95, 0.99) for a in (0.1, 0.5)]
    best = {}
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as pool:
        for model, D, cfg, (va, te), secs in pool.imap_unordered(job, jobs):
            print(f"  done {model:9s} delay {D:5d} setting {cfg}  val {100 * va:5.1f}%  test {100 * te:5.1f}%  ({secs:.0f}s)", flush=True)
            if (model, D) not in best or va > best[(model, D)][0]:
                best[(model, D)] = (va, te, cfg)
    names = {"jar": "jar (your model)", "reservoir": "standard reservoir", "lstm": "LSTM, backprop through time"}
    print(f"\nrecall accuracy on test episodes (chance 12.5%), settings picked on validation; {time.time() - t0:.0f}s")
    print(f"{'delay (steps)':30s}" + "".join(f"{D:>9d}" for D in DELAYS))
    for m in ("jar", "reservoir", "lstm"):
        print(f"{names[m]:30s}" + "".join(f"{100 * best[(m, D)][1]:8.1f}%" for D in DELAYS))
