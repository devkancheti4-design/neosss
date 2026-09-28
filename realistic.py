"""Two realistic small-scale tests of the memory jar (jar + dot law + direction law v2 + memory law).

TEST 1, MIXED NOISE. No separate noise line: Gaussian noise of strength sigma is added to every
input line at every step, including the symbol lines and the "remember" / "recall" flags. The
body still reads the flags by the same rule (above one half), so noise can raise false flags.

TEST 2, CATASTROPHIC FORGETTING. Skill A: recall symbols arriving on input lines 0-7. Skill B:
recall symbols arriving on 8 new lines (8-15). Train on A, fit A's readout, then keep training
on B. Re-test A with A's ORIGINAL readout (forgetting), and with a refitted readout (whether A
is still decodable at all).

Rivals: an LSTM trained by backprop through time, a standard reservoir, and (test 1) the jar
without the memory law. Delay 50. Training protocol for every jar: grow the delay (40 rounds at
20, then 40 at 50), step 3.0, practice batch 1024; settings fixed in advance.
"""
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
import torch

D = 50
SIGMAS = (0.0, 0.1, 0.3, 0.6)
OUT = "realistic"


# ---------------------------------------------------------------- shared helpers

def setup(lines):
    """Configure the task modules for `lines` symbol lines (8 for test 1, 16 for test 2)."""
    import recall_optout as ro
    import recall_test as rt
    rt.K, rt.DIM = lines, lines + 3
    ro.NOISE = lines + 2
    return ro, rt


def train(Task, episodes, seed, stages=((20, 40), (D, 40)), start=None):
    import finetune as ft
    import jar_dir2 as j2
    import recall_optout as ro
    import recall_test as rt
    rt.make_episodes = episodes
    theta = ro.theta0() if start is None else start
    if os.environ.get("SMOKE"):
        stages = ((20, 2), (D, 2))
    for delay, rounds in stages:
        task = Task(delay, seed)
        task.theta0 = theta.clone()
        ft.BUDGET, ft.BATCH = 16 * rounds, 1024
        kept = {}
        practice = torch.arange(10 ** 6) * 7 + 1_000_003 * seed + 17 + delay
        j2.run_jar_dir2(task, practice, practice, lambda runs, th: kept.update(theta=th.clone()), 3.0, seed)
        theta = kept["theta"]
    return theta


def jar_features(Jar, theta, X, seed):
    import recall_optout as ro
    import recall_test as rt
    s = [v.expand(rt.GAMES, ro.N) for v in ro.settings(theta[None])]
    jar = Jar(s, ro.RecallTask(D, seed).W_in, seed=seed)
    return rt.stream_features(X, None, lambda h: jar.step(h).numpy())


def fit(F, y):
    """Closed-form readout fit on the training split, strength picked on validation."""
    import recall_test as rt
    tr, va = slice(0, rt.TRAIN), slice(rt.TRAIN, rt.TRAIN + rt.VAL)
    mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-6
    Z = np.hstack([(F - mu) / sd, np.ones((len(F), 1))])
    Y = np.eye(8)[y[tr]]
    best = None
    for lam in (1e-2, 1, 100, 1e4):
        W = np.linalg.solve(Z[tr].T @ Z[tr] + lam * np.eye(Z.shape[1]), Z[tr].T @ Y)
        va_acc = ((Z[va] @ W).argmax(1) == y[va]).mean()
        if best is None or va_acc > best[0]:
            best = (va_acc, (mu, sd, W))
    return best[1]


def test_acc(readout, F, y):
    import recall_test as rt
    mu, sd, W = readout
    te = slice(rt.TRAIN + rt.VAL, None)
    Z = np.hstack([(F[te] - mu) / sd, np.ones((len(F[te]), 1))])
    return float(((Z @ W).argmax(1) == y[te]).mean())


# ---------------------------------------------------------------- test 1: mixed noise

def mixed_episodes(sigma):
    import recall_test as rt
    base = rt.make_episodes.__wrapped__ if hasattr(rt.make_episodes, "__wrapped__") else rt.make_episodes

    def make(n, delay, seed):
        X, y = base(n, delay, seed)
        X = X.copy()
        X[..., rt.K + 2] = 0.0                                     # no separate noise line
        rng = np.random.default_rng(seed + 424242)
        X[..., :rt.K + 2] += rng.normal(0, sigma, X[..., :rt.K + 2].shape).astype(np.float32)
        return X, y
    make.__wrapped__ = base
    return make


def job_mixed(args):
    kind, sigma, seed = args
    torch.set_num_threads(1)
    ro, rt = setup(8)
    import memory_jar as mj
    make = mixed_episodes(sigma)
    X, y = make(rt.TRAIN + rt.VAL + rt.TEST, D, 10 ** 7 + 1000 * seed + D)
    t0 = time.time()
    if kind in ("memory jar", "jar, no memory law"):
        Task, Jar = (mj.MemoryTask, mj.MemoryJar) if kind == "memory jar" else (ro.RecallTask, ro.OptOutJar)
        theta = train(Task, make, seed)
        rt.make_episodes = make
        F = jar_features(Jar, theta, X, seed)
        acc = test_acc(fit(F, y), F, y)
    elif kind == "LSTM":
        acc = rt.run_lstm(X, y, seed)[1]
    else:
        acc = max((rt.run_esn(X, y, r, a, seed) for r in (0.95, 0.99) for a in (0.1, 0.5)), key=lambda v: v[0])[1]
    return dict(test="mixed", kind=kind, sigma=sigma, seed=seed, acc=acc, secs=round(time.time() - t0))


# ---------------------------------------------------------------- test 2: forgetting

def skill_episodes(skill):
    """Skill A: symbols on lines 0-7; skill B: symbols on lines 8-15. Answers are 0-7 in both."""
    def make(n, delay, seed):
        import recall_test as rt
        rng = np.random.default_rng(seed + (0 if skill == "A" else 777))
        y = rng.integers(0, 8, n)
        X = np.zeros((n, delay + 2, rt.DIM), dtype=np.float32)
        X[np.arange(n), 0, y + (0 if skill == "A" else 8)] = 1.0
        X[:, 0, rt.K] = 1.0
        X[:, 1:delay + 1, rt.K + 2] = rng.normal(0, 1.0, (n, delay))
        X[:, delay + 1, rt.K + 1] = 1.0
        return X, y
    return make


def lstm_forgetting(XA, yA, XB, yB, seed, hidden=128, epochs=30):
    import recall_test as rt
    torch.manual_seed(seed)
    net = torch.nn.LSTM(rt.DIM, hidden, batch_first=True)
    heads = {"A": torch.nn.Linear(hidden, 8), "B": torch.nn.Linear(hidden, 8)}
    tr, va, te = slice(0, rt.TRAIN), slice(rt.TRAIN, rt.TRAIN + rt.VAL), slice(rt.TRAIN + rt.VAL, None)
    last = lambda X: net(torch.from_numpy(X))[0][:, -1]

    def learn(X, y, head):
        opt = torch.optim.Adam(list(net.parameters()) + list(heads[head].parameters()), lr=3e-3)
        g = torch.Generator().manual_seed(seed)
        best, state = -1, None
        for _ in range(epochs):
            perm = torch.randperm(rt.TRAIN, generator=g)
            for i in range(0, rt.TRAIN, 64):
                idx = perm[i:i + 64].numpy()
                loss = torch.nn.functional.cross_entropy(heads[head](last(X[idx])), torch.from_numpy(y[idx]))
                opt.zero_grad()
                loss.backward()
                opt.step()
            with torch.no_grad():
                v = (heads[head](last(X[va])).argmax(1).numpy() == y[va]).mean()
            if v > best:
                best = v
                state = ({k: t.clone() for k, t in net.state_dict().items()},
                         {k: t.clone() for k, t in heads[head].state_dict().items()})
        net.load_state_dict(state[0])
        heads[head].load_state_dict(state[1])

    acc = lambda X, y, head: float((heads[head](last(X[te])).argmax(1).numpy() == y[te]).mean())
    learn(XA, yA, "A")
    with torch.no_grad():
        a_before = acc(XA, yA, "A")
    learn(XB, yB, "B")
    with torch.no_grad():
        a_after, b_after = acc(XA, yA, "A"), acc(XB, yB, "B")
        H = last(XA).numpy()
    return a_before, a_after, b_after, test_acc(fit(H, yA), H, yA)


def job_forget(args):
    kind, seed = args
    torch.set_num_threads(1)
    ro, rt = setup(16)
    import memory_jar as mj
    A, B = skill_episodes("A"), skill_episodes("B")
    XA, yA = A(rt.TRAIN + rt.VAL + rt.TEST, D, 10 ** 7 + 1000 * seed + D)
    XB, yB = B(rt.TRAIN + rt.VAL + rt.TEST, D, 10 ** 7 + 1000 * seed + D)
    t0 = time.time()
    if kind == "memory jar":
        thA = train(mj.MemoryTask, A, seed)
        FA = jar_features(mj.MemoryJar, thA, XA, seed)
        rA = fit(FA, yA)
        a_before = test_acc(rA, FA, yA)
        thB = train(mj.MemoryTask, B, seed, start=thA)
        FA2, FB = jar_features(mj.MemoryJar, thB, XA, seed), jar_features(mj.MemoryJar, thB, XB, seed)
        a_after, b_after = test_acc(rA, FA2, yA), test_acc(fit(FB, yB), FB, yB)
        a_refit = test_acc(fit(FA2, yA), FA2, yA)
    elif kind == "LSTM":
        a_before, a_after, b_after, a_refit = lstm_forgetting(XA, yA, XB, yB, seed)
    else:
        r = rt.run_esn                                               # the reservoir's body never trains
        FA = None
        a_before = max((r(XA, yA, rr, a, seed) for rr in (0.95, 0.99) for a in (0.1, 0.5)), key=lambda v: v[0])[1]
        b_after = max((r(XB, yB, rr, a, seed) for rr in (0.95, 0.99) for a in (0.1, 0.5)), key=lambda v: v[0])[1]
        a_after = a_refit = a_before
    return dict(test="forget", kind=kind, seed=seed, a_before=a_before, a_after=a_after, b_after=b_after,
                a_refit=a_refit, secs=round(time.time() - t0))


def job(args):
    return job_mixed(args[1:]) if args[0] == "mixed" else job_forget(args[1:])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    jobs = [("forget", "memory jar", s) for s in (1, 2, 3)]
    jobs += [("mixed", "memory jar", sg, s) for sg in SIGMAS for s in (1, 2)]
    jobs += [("mixed", "jar, no memory law", sg, 1) for sg in SIGMAS]
    jobs += [("forget", k, s) for k in ("LSTM", "reservoir") for s in (1, 2, 3)]
    jobs += [("mixed", k, sg, s) for k in ("LSTM", "reservoir") for sg in SIGMAS for s in (1, 2)]
    rows = []
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 10) as pool:
        for r in pool.imap_unordered(job, jobs):
            rows.append(r)
            json.dump(rows, open(f"{OUT}/results.json", "w"))
            print("  done", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    print(f"\n({time.time() - t0:.0f}s)")
    print("\nTEST 1, noise mixed into every line (recall at delay 50, test episodes; mean over seeds)")
    kinds = ["memory jar", "jar, no memory law", "LSTM", "reservoir"]
    print(f"{'noise strength':22s}" + "".join(f"{s:>9.1f}" for s in SIGMAS))
    for k in kinds:
        cells = [np.mean([r["acc"] for r in rows if r["test"] == "mixed" and r["kind"] == k and r["sigma"] == s] or [np.nan])
                 for s in SIGMAS]
        print(f"{k:22s}" + "".join(f"{100 * c:8.1f}%" for c in cells))
    print("\nTEST 2, catastrophic forgetting (mean over 3 seeds)")
    print(f"{'':14s}{'A after A':>11s}{'A after B':>11s}{'B after B':>11s}{'A, refit':>11s}")
    for k in ("memory jar", "LSTM", "reservoir"):
        rs = [r for r in rows if r["test"] == "forget" and r["kind"] == k]
        m = lambda key: 100 * np.mean([r[key] for r in rs])
        print(f"{k:14s}{m('a_before'):10.1f}%{m('a_after'):10.1f}%{m('b_after'):10.1f}%{m('a_refit'):10.1f}%")
