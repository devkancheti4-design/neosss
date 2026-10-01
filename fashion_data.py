"""Fashion-MNIST in the same format as bench_real.load: global normalization (unlabelled training
statistics), 5,000 training images held out for validation with the same seeded permutation."""
import gzip

import numpy as np
import torch


def _read(path, offset):
    with gzip.open(path, "rb") as f:
        return np.frombuffer(f.read(), np.uint8, offset=offset)


def load():
    d = "data/fashion/"
    Xtr = _read(d + "train-images-idx3-ubyte.gz", 16).reshape(-1, 784).astype(np.float32)
    ytr = _read(d + "train-labels-idx1-ubyte.gz", 8).astype(np.int64)
    Xte = _read(d + "t10k-images-idx3-ubyte.gz", 16).reshape(-1, 784).astype(np.float32)
    yte = _read(d + "t10k-labels-idx1-ubyte.gz", 8).astype(np.int64)
    X = torch.tensor(np.concatenate([Xtr, Xte]))
    mu, sd = X[:60000].mean(), X[:60000].std()
    X = (X - mu) / sd
    y = torch.tensor(np.concatenate([ytr, yte]))
    perm = torch.randperm(60000, generator=torch.Generator().manual_seed(0))
    tr, va = perm[5000:], perm[:5000]
    return (X[tr], y[tr]), (X[va], y[va]), (X[60000:], y[60000:])
