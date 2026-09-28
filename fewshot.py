"""Learning from very few examples: the jar vs backprop on MNIST.

Every model sees only k labelled examples per digit (k = 1, 5, 10, 50) and is
scored on the full 10,000-image test set. The jar never learns: its features are
computed once for every image (one continuous run, never reset); only a small
closed-form readout is fit to the few examples. Feature scaling may use the
unlabelled training images, the same for every model.

Each model picks its settings on 3 practice draws scored on the validation set,
then is scored on 10 fresh draws of the few examples; mean and spread reported.
"""
import time
import warnings

import numpy as np
import torch
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPClassifier

import bench_real as br
from bench_chase import game_features
from core_torch import Reader

SHOTS = (1, 5, 10, 50)
PRACTICE, DRAWS = (100, 101, 102), range(10)
warnings.filterwarnings("ignore", category=ConvergenceWarning)


def draw(y, k, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.choice(np.flatnonzero(y == c), k, replace=False) for c in range(10)])


def ridge(Ftr, ytr, Fev, lam):
    """Closed-form linear readout (dual form: cheap when examples are few)."""
    Y = np.eye(10)[ytr] - 0.1
    A = Ftr @ Ftr.T + lam * np.eye(len(Ftr))
    return (Fev @ (Ftr.T @ np.linalg.solve(A, Y))).argmax(1)


def nearest(Ftr, ytr, Fev):
    d = (Fev ** 2).sum(1)[:, None] + (Ftr ** 2).sum(1)[None] - 2 * Fev @ Ftr.T
    return ytr[d.argmin(1)]


def mlp(Xtr, ytr, Xev, alpha, seed):
    return MLPClassifier((256,), alpha=alpha, solver="lbfgs", max_iter=500, random_state=seed).fit(Xtr, ytr).predict(Xev)


class CNN(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.f = torch.nn.Sequential(torch.nn.Conv2d(1, 16, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Conv2d(16, 32, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
                                     torch.nn.Flatten(), torch.nn.Linear(32 * 5 * 5, 10))

    def forward(self, x):
        return self.f(x.view(-1, 1, 28, 28))


def cnn(Xtr, ytr, Xev, wd, seed):
    torch.manual_seed(seed)
    net = CNN()
    opt = torch.optim.Adam(net.parameters(), lr=1e-3, weight_decay=wd)
    X, y = torch.from_numpy(np.asarray(Xtr, np.float32)), torch.from_numpy(np.asarray(ytr, np.int64))
    for _ in range(150):
        loss = torch.nn.functional.cross_entropy(net(X), y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return torch.cat([net(torch.from_numpy(np.asarray(Xev[i:i + 2000], np.float32))).argmax(1) for i in range(0, len(Xev), 2000)]).numpy()


if __name__ == "__main__":
    torch.set_num_threads(4)
    t0 = time.time()
    data = tuple((X.cpu(), y.cpu()) for X, y in br.load("mnist"))
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    ytr, yva, yte = ytr.numpy(), yva.numpy(), yte.numpy()
    raw = [X.numpy() for X, _ in data]
    read = Reader(784, 2048, seed=0)
    read.W, read.b = read.W.cpu(), read.b.cpu()

    def scaled(F):
        mu, sd = F[0].mean(0), F[0].std(0) + 1e-6
        return [((f - mu) / sd).astype(np.float32) for f in F]

    feats = {"raw": raw}
    g = torch.Generator().manual_seed(1)
    Wr, br_ = torch.randn(784, 5000, generator=g) / 28, torch.randn(5000, generator=g)
    feats["random"] = scaled([torch.tanh(X @ Wr + br_).numpy() for X, _ in data])
    for name, read_as in (("jar energy", "energy"), ("jar both", "both")):
        F, tags = game_features(data, read, bowl=0.05, one_free=True, read=read_as)
        feats[name] = scaled([f.numpy() for f in F])
        print(f"  computed {name} features for all images ({time.time() - t0:.0f}s, {tags} catches)", flush=True)

    lams = (1e-2, 1, 100, 1e4)
    METHODS = {
        "jar, energy output (your model)": ([dict(lam=l) for l in lams], lambda tr, ev, c, s: ridge(feats["jar energy"][0][tr], ytr[tr], ev("jar energy"), c["lam"])),
        "jar, energy + positions output": ([dict(lam=l) for l in lams], lambda tr, ev, c, s: ridge(feats["jar both"][0][tr], ytr[tr], ev("jar both"), c["lam"])),
        "backprop neural network": ([dict(alpha=a) for a in (1e-4, 1e-2, 1.0)], lambda tr, ev, c, s: mlp(raw[0][tr], ytr[tr], ev("raw"), c["alpha"], s)),
        "backprop conv network": ([dict(wd=w) for w in (1e-4, 1e-2)], lambda tr, ev, c, s: cnn(raw[0][tr], ytr[tr], ev("raw"), c["wd"], s)),
        "nearest neighbour (pixels)": ([dict()], lambda tr, ev, c, s: nearest(raw[0][tr], ytr[tr], ev("raw"))),
        "linear on pixels": ([dict(lam=l) for l in lams], lambda tr, ev, c, s: ridge(raw[0][tr], ytr[tr], ev("raw"), c["lam"])),
        "random features, same readout": ([dict(lam=l) for l in lams], lambda tr, ev, c, s: ridge(feats["random"][0][tr], ytr[tr], ev("random"), c["lam"])),
    }
    print(f"\ntest accuracy with k labelled examples per digit, mean ± spread over {len(DRAWS)} draws\n")
    print(f"{'model':34s}" + "".join(f"{f'k = {k}':>18s}" for k in SHOTS), flush=True)
    for name, (grid, fit) in METHODS.items():
        cells = []
        for k in SHOTS:
            val = lambda key: feats[key][1]
            test = lambda key: feats[key][2]
            best = max(grid, key=lambda c: np.mean([(fit(draw(ytr, k, s), val, c, s) == yva).mean() for s in PRACTICE]))
            accs = np.array([(fit(draw(ytr, k, s), test, best, s) == yte).mean() for s in DRAWS])
            cells.append(f"{100 * accs.mean():5.1f}% ± {100 * accs.std():3.1f}")
        print(f"{name:34s}" + "".join(f"{c:>18s}" for c in cells), flush=True)
    print(f"\n({time.time() - t0:.0f}s)")
