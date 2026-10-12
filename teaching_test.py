"""MACHINE TEACHING, step 2: students learn ONLY from the teacher's answers (teacher_pool.json); scored against the truth.
   python3 teaching_test.py [seeds...]        (dev seed 129; test seeds 130 131 132)
Per seed the pool of each task is split at random: TRAIN questions (the student sees the question and the TEACHER's answer;
answers outside the task's answer range or missing are dropped for every student) and UNSEEN questions (scored against the
truth; the teacher's own answer on them is scored too).
  add     train 600 of 2,000 (6% of all 10,000 pairs)      answers 0..198
  mod17   train 145 of 289                                 answers 0..16
  dsum    train 1,000 of 2,000                             answers 0..36
Students:
  JAR        the combining jar (structure law v3 + combination law v1, robust body: a cell's residual is the median of its
             facts', facts far worse than the rest are set aside, flagged facts are set aside) learned by two TWINS from
             independent starts; it answers only when both twins answer the same (the twin guard), else abstains.
  JAR PLAIN  the same twins without the robust body (shows what the robust body does).
  BACKPROP   an MLP (one-hot of each part by position -> 256 -> 256 -> answers), AdamW lr 1e-3, weight decay 1.0, up to
             5,000 full-batch steps, the step picked on 10% of the TEACHER's answers (it never sees the truth); never abstains.
Symbols for the jar: add / mod17: one symbol per number (a part and an answer with the same value are one symbol: the jar
learns theta_a + theta_b = theta_(a+b)); dsum: one symbol per (position, digit) and one per answer.
Writes teaching_results.json."""
import json
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

from combination_jar import RelJar

torch.set_num_threads(4)
SPEC = {"add": (600, 199), "mod17": (145, 17), "dsum": (1000, 37)}
JAR_SECONDS = float(os.environ.get("JAR_SECONDS", 150))


def encode(task, parts, ans):
    """Jar symbols: (parts (N, L), wholes (N,), S, answer symbols)."""
    parts = np.asarray(parts)
    if task == "dsum":
        return 10 * np.arange(4)[None, :] + parts, 40 + np.asarray(ans), 77, 40 + np.arange(37)
    S = SPEC[task][1]
    return parts, np.asarray(ans), S, np.arange(S)


def jar_student(task, Ptr, Wtr, Pte, seed, robust):
    P, W, S, wholes = encode(task, Ptr, Wtr)
    Q = encode(task, Pte, np.zeros(len(Pte), int))[0]
    outs, rounds, secs = [], [], []
    for k in range(2):                                         # the twins: independent random starts, same facts
        J = RelJar(S, 16, seed * 1000 + 17 * k + 1, robust=robust)
        t0 = time.time()
        rounds.append(J.consolidate(P, W, max_seconds=JAR_SECONDS, max_rounds=10000))
        secs.append(time.time() - t0)
        outs.append(J.answer(Q, wholes))
    a, b = outs
    out = np.where((a >= 0) & (a == b), a, -1)
    if task == "dsum":
        out = np.where(out >= 0, out - 40, -1)
    return out, {"rounds": rounds, "seconds": secs, "twin_answered": [float((o >= 0).mean()) for o in outs],
                 "twins_disagree": float(((a >= 0) & (b >= 0) & (a != b)).mean())}


def onehot(task, parts):
    parts = torch.as_tensor(np.asarray(parts), dtype=torch.long)
    K = 10 if task == "dsum" else (100 if task == "add" else 17)
    X = torch.zeros(len(parts), parts.shape[1] * K)
    X.scatter_(1, parts + K * torch.arange(parts.shape[1])[None, :], 1.0)
    return X


def backprop_student(task, Ptr, Wtr, Pte, seed):
    torch.manual_seed(seed)
    n_out = SPEC[task][1]
    X, y = onehot(task, Ptr), torch.as_tensor(np.asarray(Wtr), dtype=torch.long)
    perm = np.random.default_rng(seed).permutation(len(X)); nv = max(1, len(X) // 10)
    va, tr = perm[:nv], perm[nv:]
    net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], 256), torch.nn.ReLU(), torch.nn.Linear(256, 256), torch.nn.ReLU(),
                              torch.nn.Linear(256, n_out))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1.0)
    best, state = -1.0, None
    t0 = time.time()
    for s in range(1, 5001):
        loss = F.cross_entropy(net(X[tr]), y[tr]); opt.zero_grad(); loss.backward(); opt.step()
        if s % 100 == 0:
            with torch.no_grad():
                v = float((net(X[va]).argmax(1) == y[va]).float().mean())
            if v > best:
                best, state = v, {k: t.clone() for k, t in net.state_dict().items()}
    net.load_state_dict(state)
    with torch.no_grad():
        out = net(onehot(task, Pte)).argmax(1).numpy()
    return out, {"val_agree_with_teacher": best, "seconds": time.time() - t0}


def score(out, truth, teacher):
    out, truth = np.asarray(out), np.asarray(truth)
    tw = np.array([t != g for t, g in zip(teacher, truth)])                     # questions the teacher gets wrong
    ans = out >= 0
    d = {"right": float((ans & (out == truth)).mean()), "wrong": float((ans & (out != truth)).mean()),
         "abstain": float((~ans).mean())}
    if tw.any():
        tw_ans = np.array([t if t is not None else -2 for t in teacher])
        d["on_teacher_wrong"] = {"n": int(tw.sum()), "right": float((ans & (out == truth))[tw].mean()),
                                 "copied_teacher_error": float((ans & (out == tw_ans))[tw].mean()),
                                 "abstain": float((~ans)[tw].mean())}
    return d


def run(seed, pool):
    res = {"seed": seed}
    for task, (n_tr, n_ans) in SPEC.items():
        items = pool[task]
        perm = np.random.default_rng(seed).permutation(len(items))
        tr = [items[i] for i in perm[:n_tr]]
        te = [items[i] for i in perm[n_tr:]]
        tr_ok = [it for it in tr if it["teacher"] is not None and 0 <= it["teacher"] < n_ans]
        Ptr, Wtr = [it["parts"] for it in tr_ok], [it["teacher"] for it in tr_ok]
        Pte, truth, teach = [it["parts"] for it in te], [it["truth"] for it in te], [it["teacher"] for it in te]
        r = {"train_asked": len(tr), "train_kept": len(tr_ok),
             "train_teacher_right": float(np.mean([it["teacher"] == it["truth"] for it in tr_ok])), "unseen": len(te),
             "teacher": {"right": float(np.mean([t == g for t, g in zip(teach, truth)]))}}
        out, info = jar_student(task, Ptr, Wtr, Pte, seed, robust=True)
        r["jar"] = {**score(out, truth, teach), **info}
        out, info = jar_student(task, Ptr, Wtr, Pte, seed, robust=False)
        r["jar_plain"] = {**score(out, truth, teach), **info}
        out, info = backprop_student(task, Ptr, Wtr, Pte, seed)
        r["backprop"] = {**score(out, truth, teach), **info}
        res[task] = r
        f = lambda d: f"{100 * d['right']:.0f}/{100 * d['wrong']:.0f}/{100 * d['abstain']:.0f}"
        g = lambda d: (f" | on teacher-wrong ({d['on_teacher_wrong']['n']}): right {100 * d['on_teacher_wrong']['right']:.0f}%"
                       f" copied {100 * d['on_teacher_wrong']['copied_teacher_error']:.0f}%") if "on_teacher_wrong" in d else ""
        print(f"seed {seed} {task:6s} teacher {100 * r['teacher']['right']:.0f}% right (train kept {len(tr_ok)}/{len(tr)}, "
              f"{100 * r['train_teacher_right']:.0f}% right) | right/wrong/abstain: JAR {f(r['jar'])}{g(r['jar'])} | "
              f"JAR PLAIN {f(r['jar_plain'])} | BACKPROP {f(r['backprop'])}{g(r['backprop'])} | "
              f"jar {sum(r['jar']['seconds']):.0f}s", flush=True)
    return res


if __name__ == "__main__":
    pool = json.load(open("teacher_pool.json"))["pool"]
    seeds = [int(a) for a in sys.argv[1:]] or [130, 131, 132]
    out = []
    for seed in seeds:
        out.append(run(seed, pool))
        json.dump(out, open(os.environ.get("OUT", "teaching_results.json"), "w"), indent=1)
