"""Why does the structure law not learn parity beyond 10 bits? (the user: "investigate why not on parity")
E1 data: 14-bit parity with 4% / 25% / 50% of all strings (flat jar, structure law v3, 3,000 rounds).
E2 head start: 14 bits, 4% data, but a fraction of the bits start AT the solution (bit=1 is bit=0 + pi on every coordinate).
E3 is the information there? GF(2) Gaussian elimination on the same 4% of strings (an exact, non-averaging method).
Seeds 90-91 (fresh). Writes parity_investigation.json."""
import json, time
import numpy as np
import structure3_test as s3

def data(n, n_tr, seed):
    rng = np.random.default_rng(seed)
    codes = rng.choice(2 ** n, min(2 ** n, n_tr + 4000), replace=False)
    X = ((codes[:, None] >> np.arange(n)) & 1)
    return X[:n_tr], X[n_tr:]

def jar_run(n, Xtr, Xte, seed, head=0.0, rounds=3000):
    P = 2 * np.arange(n)[None, :] + Xtr; W = 2 * n + Xtr.sum(1) % 2
    J = s3.Jar(2 * n + 2, 16, seed)
    k = int(round(head * n))
    for i in range(k):                                           # head start: these bits already at the solution
        J.theta[2 * i + 1] = (J.theta[2 * i] + np.pi) % (2 * np.pi)
    J.consolidate(P, W, max_rounds=rounds)
    Pq = 2 * np.arange(n)[None, :] + Xte; Wq = 2 * n + Xte.sum(1) % 2
    pred = J.answer(Pq, np.array([2 * n, 2 * n + 1]))
    d = (J.theta[1:2 * n:2] - J.theta[0:2 * n:2]) % (2 * np.pi)
    flips = (np.abs(np.cos(d) + 1) < 0.1)                       # (bits, coords) at the parity solution
    th = J.theta; r = 1 - np.cos(th[P].sum(1) - th[W]).mean(1)
    return {"right": float((pred == Wq).mean()), "wrong": float(((pred >= 0) & (pred != Wq)).mean()),
            "locked": int(J.locked.sum()), "coords_all_bits_flip": int(flips.all(0).sum()),
            "bits_flipping_on_coord_mean": float(flips.mean()), "residual": float(r.mean())}

def gf2(n, Xtr, Xte):
    """Solve parity = sum_i w_i x_i + c (mod 2) exactly by elimination; answer only if the system determines it."""
    A = np.concatenate([Xtr, np.ones((len(Xtr), 1), int)], 1) % 2
    y = Xtr.sum(1) % 2
    M = np.concatenate([A, y[:, None]], 1).astype(np.uint8)
    rows, cols = M.shape; r = 0; piv = []
    for c in range(cols - 1):
        p = next((i for i in range(r, rows) if M[i, c]), None)
        if p is None:
            continue
        M[[r, p]] = M[[p, r]]
        for i in range(rows):
            if i != r and M[i, c]:
                M[i] ^= M[r]
        piv.append(c); r += 1
        if r == rows:
            break
    if len(piv) < cols - 1:
        return {"determined": False, "examples_used": len(Xtr)}
    w = np.zeros(cols - 1, int)
    for i, c in enumerate(piv):
        w[c] = M[i, -1]
    Aq = np.concatenate([Xte, np.ones((len(Xte), 1), int)], 1)
    return {"determined": True, "right": float(((Aq @ w) % 2 == Xte.sum(1) % 2).mean()), "examples_used": len(Xtr)}

if __name__ == "__main__":
    out = {"E1": [], "E2": [], "E3": []}
    n = 14
    for frac in (0.043, 0.25, 0.5):
        for seed in (90, 91):
            Xtr, Xte = data(n, int(frac * 2 ** n), seed)
            t0 = time.time(); r = jar_run(n, Xtr, Xte, seed)
            out["E1"].append({"share": frac, "strings": len(Xtr), "seed": seed, **r, "seconds": time.time() - t0})
            print(f"E1 14 bits, {len(Xtr):5d} strings ({100 * frac:4.1f}%) seed {seed}: right {100 * r['right']:5.1f}% wrong {100 * r['wrong']:.1f}% "
                  f"locked {r['locked']}/30, coords where all bits flip {r['coords_all_bits_flip']}/16, residual {r['residual']:.3f}", flush=True)
    for head in (0.0, 0.5, 0.79, 0.93):
        Xtr, Xte = data(n, 700, 90)
        r = jar_run(n, Xtr, Xte, 90, head=head)
        out["E2"].append({"head": head, **r})
        print(f"E2 14 bits, 700 strings, {int(round(head * n)):2d} of 14 bits start at the solution: right {100 * r['right']:5.1f}% "
              f"locked {r['locked']}/30, coords where all bits flip {r['coords_all_bits_flip']}/16, residual {r['residual']:.3f}", flush=True)
    for nn in (10, 14, 20, 30):
        for m in (nn + 5, 50 * nn):
            Xtr, Xte = data(nn, m, 90)
            r = gf2(nn, Xtr, Xte)
            out["E3"].append({"bits": nn, **r})
            print(f"E3 GF(2) elimination, {nn} bits from {m} strings: {'right ' + str(round(100 * r['right'], 1)) + '%' if r['determined'] else 'not determined'}", flush=True)
    json.dump(out, open("parity_investigation.json", "w"), indent=1)
