"""A small character-level language model with the jar at its core.

Real text (20 Newsgroups posts) is read one character at a time. Each character
shakes the jar through a fixed input network; the jar plays on through the whole
text and is never reset; a closed-form linear readout predicts the next character
from the energy of the movement and where the players are. The stacked version
feeds the first jar's energy into a second jar and reads both.

Rivals: an LSTM language model trained by backprop through time, a standard
reservoir with the same readout, and the same readout seeing only the current
character (anything better than that is memory of earlier text).

Scores on held-out test text: bits per character (lower is better) and
next-character accuracy. Readout strength is picked on validation text.
"""
import re
import sys
import time

import numpy as np
import torch
from sklearn.datasets import fetch_20newsgroups

from chase_game import ChaseGame

KEEP = "abcdefghijklmnopqrstuvwxyz0123456789 .,;:'\"!?-()\n"
TRAIN, VAL, TEST, STREAMS = 300_000, 30_000, 60_000, 64


def load_text():
    def clean(docs):
        s = "\n".join(docs).lower()
        s = "".join(c if c in KEEP else " " for c in s)
        return re.sub(r" +", " ", re.sub(r"\n\s*\n+", "\n", s))
    tr = clean(fetch_20newsgroups(subset="train", remove=("headers", "footers", "quotes"), download_if_missing=False).data)
    te = clean(fetch_20newsgroups(subset="test", remove=("headers", "footers", "quotes"), download_if_missing=False).data)
    idx = {c: i for i, c in enumerate(KEEP)}
    enc = lambda s: np.array([idx[c] for c in s], dtype=np.int64)
    return enc(tr[:TRAIN]), enc(tr[TRAIN:TRAIN + VAL]), enc(te[:TEST])


def streams(ids):
    """Cut a text into STREAMS contiguous pieces, one per parallel game, same length each."""
    n = len(ids) // STREAMS
    return ids[: n * STREAMS].reshape(STREAMS, n)


class Readout:
    """Closed-form linear readout, accumulated as the text streams past."""

    def __init__(self):
        self.n, self.S1, self.S2, self.XY, self.Y1 = 0, 0, 0, 0, 0

    def add(self, F, y):
        Y = np.eye(len(KEEP))[y]
        self.n += len(F)
        self.S1 = self.S1 + F.sum(0)
        self.S2 = self.S2 + F.T @ F
        self.XY = self.XY + F.T @ Y
        self.Y1 = self.Y1 + Y.sum(0)

    def fit(self, Fva, yva):
        mu, ybar = self.S1 / self.n, self.Y1 / self.n
        C = self.S2 / self.n - np.outer(mu, mu)
        sd = np.sqrt(np.clip(np.diag(C), 1e-8, None))
        G = C / np.outer(sd, sd)
        B = (self.XY / self.n - np.outer(mu, ybar)) / sd[:, None]
        self.mu, self.sd, self.ybar = mu, sd, ybar
        best = None
        for lam in (1e-5, 1e-4, 1e-3, 1e-2, 1e-1):
            W = np.linalg.solve(G + lam * np.eye(len(G)), B)
            for beta in (5, 10, 20, 40, 80):
                bpc, acc = self.score(Fva, yva, W, beta)
                if best is None or bpc < best[0]:
                    best = (bpc, W, beta)
        self.W, self.beta = best[1], best[2]

    def score(self, F, y, W=None, beta=None):
        W = self.W if W is None else W
        beta = self.beta if beta is None else beta
        s = ((F - self.mu) / self.sd) @ W + self.ybar
        z = beta * s
        z -= z.max(1, keepdims=True)
        logp = z - np.log(np.exp(z).sum(1, keepdims=True))
        return -logp[np.arange(len(y)), y].mean() / np.log(2), (s.argmax(1) == y).mean()


def run_core(make_features, parts):
    """Stream train, then validation, then test through the same cores (never reset)."""
    (tr, va, te) = [streams(p) for p in parts]
    ro, keep = Readout(), {}
    for name, S in (("train", tr), ("val", va), ("test", te)):
        feats, ys = [], []
        for t in range(S.shape[1] - 1):
            F = make_features(S[:, t])
            if name == "train":
                ro.add(F, S[:, t + 1])
            else:
                feats.append(F.astype(np.float32))
                ys.append(S[:, t + 1])
        if name != "train":
            keep[name] = (np.concatenate(feats), np.concatenate(ys))
    ro.fit(*keep["val"])
    return ro.score(*keep["test"])


def onehot(c):
    return np.eye(len(KEEP), dtype=np.float32)[c]


def jar_maker(players, stacked=False, chase=True, seed=0):
    g = torch.Generator().manual_seed(seed)
    emb = torch.randn(len(KEEP), 24, generator=g)
    one = ChaseGame(players, STREAMS, 24, ticks=4, push=0.05, one_free=True, chase=chase, read="both", seed=seed)
    two = ChaseGame(players, STREAMS, 5 * players, ticks=4, push=0.05, one_free=True, read="both", seed=seed + 1) if stacked else None

    def make(c):
        f1 = one.present(emb[torch.from_numpy(c)])
        parts = [f1.numpy()]
        if two is not None:
            e = f1[:, : 5 * players]
            parts.append(two.present((e - e.mean(1, keepdim=True)) / (e.std(1, keepdim=True) + 1e-6)).numpy())
        return np.hstack(parts + [onehot(c)])
    return make


def esn_maker(n=1024, radius=0.95, seed=0):
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((n, n)) * (rng.random((n, n)) < 0.02)
    W = torch.tensor(W * radius / np.max(np.abs(np.linalg.eigvals(W))), dtype=torch.float32)
    Win = torch.tensor(rng.uniform(-1, 1, (len(KEEP), n)), dtype=torch.float32)
    state = {"x": torch.zeros(STREAMS, n)}

    def make(c):
        x = state["x"]
        state["x"] = x = 0.5 * x + 0.5 * torch.tanh(x @ W.T + Win[torch.from_numpy(c)])
        return np.hstack([x.numpy(), onehot(c)])
    return make


def lstm_score(parts, hidden=256, steps=3000, seed=0):
    torch.manual_seed(seed)
    tr, va, te = [torch.from_numpy(p) for p in parts]
    emb, net, head = torch.nn.Embedding(len(KEEP), 32), torch.nn.LSTM(32, hidden, batch_first=True), torch.nn.Linear(hidden, len(KEEP))
    params = list(emb.parameters()) + list(net.parameters()) + list(head.parameters())
    opt = torch.optim.Adam(params, lr=2e-3)
    rng = np.random.default_rng(seed)

    def evaluate(x):
        with torch.no_grad():
            logits = head(net(emb(x[None, :-1]))[0])[0]
            logp = torch.log_softmax(logits, 1)
            y = x[1:]
            return (-logp[torch.arange(len(y)), y].mean() / np.log(2)).item(), (logits.argmax(1) == y).float().mean().item()

    best = (np.inf, None)
    for step in range(1, steps + 1):
        s = rng.integers(0, len(tr) - 129, 64)
        xb = torch.stack([tr[i:i + 129] for i in s])
        loss = torch.nn.functional.cross_entropy(head(net(emb(xb[:, :-1]))[0]).reshape(-1, len(KEEP)), xb[:, 1:].reshape(-1))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        if step % 250 == 0:
            vb, _ = evaluate(va)
            if vb < best[0]:
                best = (vb, evaluate(te))
    return best[1]


if __name__ == "__main__":
    torch.set_num_threads(4)
    parts = load_text()
    print(f"text: train {len(parts[0]):,} chars, val {len(parts[1]):,}, test {len(parts[2]):,}; {len(KEEP)} symbols", flush=True)
    rows = [("current character only (no memory)", lambda: run_core(lambda c: onehot(c), parts)),
            ("jar, chase switched off", lambda: run_core(jar_maker(192, chase=False), parts)),
            ("jar core (your model)", lambda: run_core(jar_maker(192), parts)),
            ("two jars stacked (recursive)", lambda: run_core(jar_maker(128, stacked=True), parts)),
            ("standard reservoir, same readout", lambda: run_core(esn_maker(), parts)),
            ("LSTM, backprop through time", lambda: lstm_score(parts))]
    pick = sys.argv[1:]
    for label, fn in rows:
        if pick and not any(p in label for p in pick):
            continue
        t0 = time.time()
        bpc, acc = fn()
        print(f"  {label:38s} bits/char {bpc:.3f}   next-char accuracy {100 * acc:5.1f}%   ({time.time() - t0:.0f}s)", flush=True)
