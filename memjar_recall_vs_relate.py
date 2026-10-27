"""One-off: memjar RecallJar engine vs neosss relate_jar.Links (torch, every slot of every cell), own fade."""
import sys
import numpy as np
import torch
sys.path.insert(0, "/Users/kanchetidevieswar/memjar"); sys.path.insert(0, "/Users/kanchetidevieswar/neosss")
from memjar.recall import RecallJar
import relate_jar as rj

for seed, (ncell, nwin, fade, wlen) in enumerate([(30, 4000, 3, 2), (12, 4000, 2, 3), (200, 6000, 5, 2), (8, 3000, 50, 4), (40, 5000, 1000, 2), (25, 5000, 30, 3)]):
    rng = np.random.default_rng(seed)
    J = RecallJar(capacity=4, fade=fade)               # small capacity: also exercises growth
    for c in range(ncell):
        J.cell(c, create=True)
    R = rj.Links(ncell, fade=fade, fade_mode="own")
    bad = 0
    for t in range(nwin):
        seq = [int(x) for x in rng.integers(0, ncell, rng.integers(1, wlen + 1))]
        if t == nwin // 2:                              # seal some links half way
            keys = list(range(0, ncell, 3)); J.protect(keys)
            for k in keys: R.protect[k] |= R.tgt[k] >= 0
        J.window(seq); R.window(seq)
        same = (np.array_equal(J.tgt[:ncell], R.tgt.numpy()) and np.array_equal(J.w[:ncell], R.w.numpy())
                and np.array_equal(J.unused[:ncell], R.unused.numpy().astype(np.int64)))
        bad += not same
        if not same and bad == 1:
            print("first mismatch at window", t, seq)
    print(f"case {seed}: cells {ncell} windows {nwin} fade {fade}: mismatched windows {bad}; acts "
          f"jar {J.acts[1:].tolist()} ref {R.acts[1:].tolist()}; follow equal "
          f"{all(J.follow(i) == R.follow(i) for i in range(ncell))}")
