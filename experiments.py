"""Tag network vs. a backprop neural network on a few small datasets."""
import time
import warnings

import numpy as np
from sklearn.datasets import load_digits, make_circles, make_moons
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from tagnet import TagNetwork

warnings.filterwarnings("ignore", category=ConvergenceWarning)


def spirals(n, noise, seed):
    rng = np.random.default_rng(seed)
    t = np.sqrt(rng.uniform(0, 1, n)) * 3 * np.pi
    y = rng.integers(0, 2, n)
    a = t + y * np.pi
    X = np.c_[t * np.cos(a), t * np.sin(a)] + noise * rng.normal(size=(n, 2))
    return X, y


DATASETS = {
    "moons": (lambda s: make_moons(800, noise=0.2, random_state=s), 40),
    "circles": (lambda s: make_circles(800, noise=0.1, factor=0.5, random_state=s), 40),
    "spirals": (lambda s: spirals(1000, 0.3, s), 80),
    "digits": (lambda s: load_digits(return_X_y=True), 150),
}


def tag(n_nodes, n_classes, seed, **kw):
    return TagNetwork(n_nodes, n_classes, seed=seed, **kw)


def fit_tag(net, Xtr, ytr, steps=3000):
    net.init_from(Xtr)
    loop = net.live(Xtr, ytr)
    for _ in range(steps):
        next(loop)
    return net


MODELS = {
    "tag network": lambda n, k, s: tag(n, k, s),
    "play carries over": lambda n, k, s: tag(n, k, s, carry=1.0),
    "no playing along": lambda n, k, s: tag(n, k, s, play_along=0.0),
    "endpoint only": lambda n, k, s: tag(n, k, s, readout="end"),
    "players frozen": lambda n, k, s: tag(n, k, s, moving=False),
    "MLP (backprop)": lambda n, k, s: MLPClassifier((64,), max_iter=2000, random_state=s),
    "kNN (k=5)": lambda n, k, s: KNeighborsClassifier(5),
}


def run(seeds=(0, 1, 2)):
    results = {}
    for dname, (make, n_nodes) in DATASETS.items():
        for mname, build in MODELS.items():
            accs, secs = [], []
            for s in seeds:
                X, y = make(s)
                X = StandardScaler().fit_transform(X)
                Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=s, stratify=y)
                model = build(n_nodes, len(np.unique(y)), s)
                t = time.time()
                if isinstance(model, TagNetwork):
                    fit_tag(model, Xtr, ytr)
                else:
                    model.fit(Xtr, ytr)
                secs.append(time.time() - t)
                accs.append((model.predict(Xte) == yte).mean())
            results[dname, mname] = (np.mean(accs), np.std(accs), np.mean(secs))
            print(f"{dname:8s} {mname:20s} {100*np.mean(accs):5.1f}% ± {100*np.std(accs):3.1f}  {np.mean(secs):5.2f}s", flush=True)
    return results


if __name__ == "__main__":
    run()
