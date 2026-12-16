"""The flagship jar (structure v3 + derivation v2 with the corrected body, RESEARCH 76; search in C, bit-for-bit the same result) with
twins.   python3 run_jar.py <p> <degrees> <seeds> [workers] [max_rounds]    resumable; CPU cost is recorded, never a stop."""
import sys
import time
from multiprocessing import Pool

import numpy as np

import common as cm
sys.path.insert(0, cm.HERE + "/..")


def job(a):
    p, d, seed, cap = a
    from combination_jar import RelJar
    A, B, C = cm.facts(p, d, seed); qa, qb, qc = cm.questions(p)
    P, Q = np.stack([A, B], 1), np.stack([qa, qb], 1)
    t0 = time.time(); outs, info = [], []
    for s in (seed, seed + 7919):
        J = RelJar(p, 16, s, law_version=4)
        J.reduced_len, J.stop_when_locked, J.fast_search = "median", True, True
        r = J.consolidate(P, C, max_rounds=cap)
        o = J.answer(Q, np.arange(p))
        snap = J.theta.copy()                                     # what keeps changing after it has learned?
        hist = np.full((p, 201), np.nan, np.float32); gh = []
        for k in range(50):
            J.round(J.grouped(J.originals(P, C) + J.derived), np.zeros(p, bool), hist, gh, k)
        o2 = J.answer(Q, np.arange(p))
        outs += [o, o2]; info.append(dict(rounds=r, locked=float(J.locked.mean()), derived=len(J.derived), moved=bool((snap != J.theta).any())))
    tw = np.where(outs[0] == outs[2], outs[0], -1); tw2 = np.where(outs[1] == outs[3], outs[1], -1)
    rec = dict(learner="jar", p=p, d=d, seed=seed, facts=len(C), share=len(C) / p / p, right=float((tw == qc).mean()),
               wrong=float(((tw >= 0) & (tw != qc)).mean()), one_right=float((outs[0] == qc).mean()),
               one_wrong=float(((outs[0] >= 0) & (outs[0] != qc)).mean()), later_changed=float((tw != tw2).mean()),
               twins=info, params=32 * p, seconds=time.time() - t0)
    return rec, dict(twin=tw, one=outs[0], other=outs[2])


if __name__ == "__main__":
    p = int(sys.argv[1]); ds = [float(x) for x in sys.argv[2].split(",")]; seeds = [int(x) for x in sys.argv[3].split(",")]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 3; cap = int(sys.argv[5]) if len(sys.argv) > 5 else 3000
    have = cm.done(); jobs = [(p, d, s, cap) for d in ds for s in seeds if ("jar", p, d, s) not in have]
    with Pool(workers, maxtasksperchild=1) as pool:
        for rec, ans in pool.imap_unordered(job, jobs):
            cm.save(rec, ans)
            print(f"jar p={p} degree {rec['d']:5.1f} ({100*rec['share']:.2f}%) seed {rec['seed']}: right {100*rec['right']:5.1f}% wrong {100*rec['wrong']:.1f}% "
                  f"rounds {[t['rounds'] for t in rec['twins']]} locked {[round(t['locked'], 2) for t in rec['twins']]} {rec['seconds']:.0f}s", flush=True)
