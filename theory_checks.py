"""Machine checks for THEORY.md (each check is named after the result it tests).   python3 theory_checks.py
Exact integer arithmetic for the lattice results; small numpy runs for the dynamics. About a minute on one core."""
import json
import time

import numpy as np

import combination_test as ct
from combination_law import TABLE, TABLE2
import lifetime_law as ll
from routed import ROUTE
from structure_law import TABLE3

TAU = 2 * np.pi


# ---------------- exact integer lattices (row lattices in echelon form) ----------------
class Lattice:
    """The Z-span of integer vectors, kept in echelon form with exact Python ints."""

    def __init__(self, S):
        self.S, self.rows = S, {}                     # pivot column -> row (list of ints), pivot entry > 0

    def reduce(self, v):
        v = list(map(int, v))
        for c in sorted(self.rows):
            if v[c]:
                r = self.rows[c]
                if v[c] % r[c]:
                    return v, False
                q = v[c] // r[c]
                v = [a - q * b for a, b in zip(v, r)]
        return v, not any(v)

    def contains(self, v):
        return self.reduce(v)[1]

    def add(self, v):
        v = list(map(int, v))
        while any(v):
            c = next(i for i, a in enumerate(v) if a)
            if c not in self.rows:
                self.rows[c] = v if v[c] > 0 else [-a for a in v]
                return
            r = self.rows[c]
            g, x, y = egcd(r[c], v[c])
            new = [x * a + y * b for a, b in zip(r, v)]                       # pivot g
            v = [(v[c] // g) * a - (r[c] // g) * b for a, b in zip(r, v)]      # zero at c
            self.rows[c] = new if new[c] > 0 else [-a for a in new]

    def rank(self):
        return len(self.rows)


def egcd(a, b):
    x0, y0, x1, y1 = 1, 0, 0, 1
    while b:
        q, a, b = a // b, b, a % b
        x0, x1 = x1, x0 - q * x1
        y0, y1 = y1, y0 - q * y1
    return a, x0, y0


def fact(parts, whole, S):
    v = [0] * S
    for s in parts:
        v[int(s)] += 1
    v[int(whole)] -= 1
    return v


def lattice_of(P, W, S):
    L = Lattice(S)
    for p, w in zip(P, W):
        L.add(fact(p, w, S))
    return L


def decided(L, Pq, Wq, S):
    return float(np.mean([L.contains(fact(p, w, S)) for p, w in zip(Pq, Wq)]))


out = {}
t0 = time.time()

# ---- Theorem 4 (parity lattice): the full table of n-bit parity spans {f_0, Delta_1..Delta_n, 2 delta} ----
for n in (3, 4, 5, 6):
    S = 2 * n + 2
    X = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    Lf = lattice_of(2 * np.arange(n)[None, :] + X, 2 * n + X.sum(1) % 2, S)
    gens = [fact(2 * np.arange(n), 2 * n, S)]
    for i in range(n):
        d = [0] * S; d[2 * i + 1], d[2 * i], d[2 * n + 1], d[2 * n] = 1, -1, -1, 1; gens.append(d)
    two_delta = [0] * S; two_delta[2 * n + 1], two_delta[2 * n] = 2, -2; gens.append(two_delta)
    Lg = Lattice(S)
    for g in gens:
        Lg.add(g)
    delta = [0] * S; delta[2 * n + 1], delta[2 * n] = 1, -1
    eq = all(Lf.contains(g) for g in gens) and all(Lg.contains(fact(2 * np.arange(n) + x, 2 * n + x.sum() % 2, S)) for x in X)
    out[f"parity_full_table_n{n}"] = {"rank": Lf.rank(), "equals_f0_Deltas_2delta": eq, "delta_in_L": Lf.contains(delta)}
print("Thm 4 parity full-table lattice:", {k: v for k, v in out.items()}, flush=True)

# ---- Theorem 1 + 4 applied: does 20-bit parity from N strings DECIDE the unseen strings? ----
dec = {}
for N in (15, 20, 21, 22, 23, 25, 30, 40, 1000):
    row = []
    for seed in (120, 121, 122):
        P, W, Pq, Wq, S, _ = ct.parity(20, N, seed)
        L = lattice_of(P, W, S)
        row.append({"rank": L.rank(), "decided": decided(L, Pq[:2000], Wq[:2000], S)})
    dec[N] = row
    print(f"20-bit parity from {N:4d} strings: rank (full = 22) {[r['rank'] for r in row]}, unseen strings decided by the "
          f"facts {[round(100 * r['decided'], 1) for r in row]}%", flush=True)
out["parity20_decided_by_N"] = dec

# ---- mod 97 from 30 p facts (the jar's data): decided? ----
P, W, Pq, Wq, S, _ = ct.modp(97, 120)
L = lattice_of(P, W, S)
out["mod97_30p"] = {"rank": L.rank(), "decided": decided(L, Pq[:2000], Wq[:2000], S)}
print("mod 97 from 30p facts:", out["mod97_30p"], flush=True)

# ---- mod 17 taught by the language model: what the teacher's CORRECT facts decide ----
pool = json.load(open("teacher_pool.json"))["pool"]["mod17"]
perm = np.random.default_rng(130).permutation(len(pool))
tr, te = [pool[i] for i in perm[:145]], [pool[i] for i in perm[145:]]
right = [it for it in tr if it["teacher"] == it["truth"]]
L = lattice_of([it["parts"] for it in right], [it["truth"] for it in right], 17)
wrap = [it for it in te if sum(it["parts"]) >= 17]
nowrap = [it for it in te if sum(it["parts"]) < 17]
out["mod17_teacher_correct_facts"] = {
    "n_correct": len(right), "n_correct_that_wrap": sum(sum(it["parts"]) >= 17 for it in right),
    "decided_no_wrap": decided(L, [it["parts"] for it in nowrap], [it["truth"] for it in nowrap], 17),
    "decided_wrap": decided(L, [it["parts"] for it in wrap], [it["truth"] for it in wrap], 17)}
print("mod 17, the teacher's correct facts (seed 130):", out["mod17_teacher_correct_facts"], flush=True)


# ---- the teacher's facts (section 68): what they decide, and whether they contradict themselves ----
nowrap_right = [it for it in right if sum(it["parts"]) < 17]
L0 = lattice_of([it["parts"] for it in nowrap_right], [it["truth"] for it in nowrap_right], 17)
out["mod17_correct_nowrap_only"] = {"n": len(nowrap_right),
    "decided_wrap": decided(L0, [it["parts"] for it in wrap], [it["truth"] for it in wrap], 17),
    "decided_no_wrap": decided(L0, [it["parts"] for it in nowrap], [it["truth"] for it in nowrap], 17)}
print("mod 17, only the correct facts that do not wrap:", out["mod17_correct_nowrap_only"], flush=True)
contra = {}
for task, n_tr, n_ans in (("mod17", 145, 17), ("dsum", 1000, 37)):
    items = json.load(open("teacher_pool.json"))["pool"][task]
    pm = np.random.default_rng(130).permutation(len(items))
    kept = [items[i] for i in pm[:n_tr] if items[i]["teacher"] is not None and 0 <= items[i]["teacher"] < n_ans]
    if task == "mod17":
        S, P_, W_ = 17, [it["parts"] for it in kept], [it["teacher"] for it in kept]
        wh = list(range(17))
    else:
        S = 77
        P_ = [[10 * j + d for j, d in enumerate(it["parts"])] for it in kept]
        W_ = [40 + it["teacher"] for it in kept]
        wh = list(range(40, 77))
    Lt = lattice_of(P_, W_, S)
    pairs = 0
    for a in wh:
        for b in wh:
            if a < b:
                v = [0] * S; v[a], v[b] = 1, -1
                pairs += Lt.contains(v)
    zero = [0] * S; zero[wh[1]] = 1
    contra[task] = {"facts": len(kept), "pairs_of_different_answers_forced_equal": pairs,
                    "of_pairs": len(wh) * (len(wh) - 1) // 2}
print("the teacher's own facts force different answers to be equal:", contra, flush=True)
out["teacher_contradictions"] = contra


# ---- Theorem 1 applied to section 68: do the TRUE answers of the taught questions decide the unseen ones? ----
info = {}
for task, n_tr in (("add", 600), ("dsum", 1000), ("mod17", 145)):
    items = json.load(open("teacher_pool.json"))["pool"][task]
    row = []
    for seed in (130, 131, 132):
        pm = np.random.default_rng(seed).permutation(len(items))
        tr_, te_ = [items[i] for i in pm[:n_tr]], [items[i] for i in pm[n_tr:]]
        if task == "dsum":
            S, enc = 77, lambda it, a: ([10 * j + d for j, d in enumerate(it["parts"])], 40 + a)
        else:
            S, enc = (199 if task == "add" else 17), lambda it, a: (it["parts"], a)
        Lx = lattice_of(*zip(*[enc(it, it["truth"]) for it in tr_]), S)
        row.append({"rank": Lx.rank(), "decided": decided(Lx, *zip(*[enc(it, it["truth"]) for it in te_[:1000]]), S)})
    info[task] = row
    print(f"{task}: the true answers of the taught questions decide {[round(100 * r['decided'], 1) for r in row]}% of the unseen "
          f"(rank {[r['rank'] for r in row]})", flush=True)
out["teaching_information"] = info

# ---- Theorem 5 (MOVE = damped Jacobi-Newton on the residual): stability needs eta * lambda < 2, lambda <= L ----
def move(th, sym, coef, eta_cell):
    comp = (coef[:, :, None] * th[sym]).sum(1)                     # (F, m)
    C = np.zeros_like(th); Sn = np.zeros_like(th)
    for j in range(sym.shape[1]):
        t = th[sym[:, j]] - coef[:, j, None] * comp
        np.add.at(C, sym[:, j], np.cos(t)); np.add.at(Sn, sym[:, j], np.sin(t))
    cons = np.arctan2(Sn, C)
    d = (cons - th + np.pi) % TAU - np.pi
    return (th + eta_cell[:, None] * d) % TAU


def residual(th, sym, coef):
    return float((1 - np.cos((coef[:, :, None] * th[sym]).sum(1))).mean())


stab = {}
for name, n_bits in (("parity 10", 10), ("parity 4", 4)):
    rng = np.random.default_rng(0)
    P, W, _, _, S, _ = ct.parity(n_bits, 50 * n_bits if n_bits > 4 else 16, 120)
    sym = np.concatenate([P, W[:, None]], 1); coef = np.concatenate([np.ones(P.shape), -np.ones((len(W), 1))], 1)
    Cm = np.zeros((len(W), S))
    for f in range(len(W)):
        for s, c in zip(sym[f], coef[f]):
            Cm[f, s] += c
    D = (Cm != 0).sum(0)
    lam = float(np.max(np.linalg.eigvals(np.diag(1 / D) @ Cm.T @ Cm).real))
    m = 16
    alpha = rng.uniform(0, TAU, (n_bits, m))
    th = np.zeros((S, m))
    th[0:2 * n_bits:2], th[1:2 * n_bits:2] = alpha, alpha + np.pi
    th[2 * n_bits], th[2 * n_bits + 1] = alpha.sum(0), alpha.sum(0) + np.pi
    th0 = (th + rng.normal(0, 0.05, th.shape)) % TAU
    L_f = sym.shape[1]
    res = {}
    for eta in (0.5, 0.5 / L_f, 2.5 / L_f):
        t = th0.copy()
        for _ in range(60):
            t = move(t, sym, coef, np.full(S, eta))
        res[f"eta={eta:.3f} (eta*lambda={eta * lam:.2f})"] = {"start": residual(th0, sym, coef), "after_60": residual(t, sym, coef)}
    stab[name] = {"cells_per_fact": L_f, "lambda_max(D^-1 C^T C)": lam, "runs": res}
    print(f"Thm 5 {name}: L = {L_f}, lambda_max = {lam:.2f} (bound L)", {k: f"{v['start']:.4f} -> {v['after_60']:.4g}" for k, v in res.items()}, flush=True)
out["stability"] = stab

# ---- Theorem 6 (averaging barrier): at a random start the parity-carrying part of the consensus has E|.|^2 = 2^-(n-1) ----
rng = np.random.default_rng(1)
bar = {}
for n in (4, 8, 10, 14, 20, 30):
    ph = rng.uniform(0, TAU, (200000, n - 1, 2))
    b = (np.exp(-1j * ph[:, :, 0]) - np.exp(-1j * ph[:, :, 1])) / 2
    e2 = float(np.mean(np.abs(np.prod(b, 1)) ** 2))
    N_s = 50 * n / 2                                               # facts touching one bit-value cell in the jar's data
    bar[n] = {"E|prod b|^2": e2, "2^-(n-1)": 2.0 ** -(n - 1), "signal_rms": e2 ** 0.5, "noise_rms_1/sqrt(N_s)": N_s ** -0.5,
              "signal_to_noise": (e2 * N_s) ** 0.5}
    print(f"Thm 6 n={n:2d}: E|prod b|^2 = {e2:.3g} vs 2^-(n-1) = {2.0 ** -(n - 1):.3g}; signal/noise with 50n strings = {(e2 * N_s) ** 0.5:.3g}", flush=True)
out["barrier"] = bar

# ---- Theorem 9 (non-forgetting is a property of the law tables) ----
prot = {"structure v3": sorted({TABLE3[x] for x in range(256) if x >> 7 & 1}),
        "combination v1": sorted({TABLE[x] for x in range(256) if x >> 7 & 1}),
        "combination v2": sorted({TABLE2[x] for x in range(256) if x >> 7 & 1}),
        "lifetime": sorted({ll.TABLE[x] for x in range(256) if x >> 7 & 1}),
        "routing (owned)": sorted({ROUTE[x] for x in range(256) if x & 1})}
out["protected_acts"] = prot
print("Thm 9 acts on protected/owned words (0 = FOLLOW, 1 = HOLD/KEEP):", prot, flush=True)


# ---- Proposition 12 (robust body: a cell locks at the truth only if most of its facts are right), mod 17, seed 130 ----
from combination_jar import RelJar
items17 = json.load(open("teacher_pool.json"))["pool"]["mod17"]
pm = np.random.default_rng(130).permutation(len(items17))
kept17 = [items17[i] for i in pm[:145] if items17[i]["teacher"] is not None and 0 <= items17[i]["teacher"] < 17]
share = []
for sym_ in range(17):
    touch = [it for it in kept17 if sym_ in it["parts"] or it["teacher"] == sym_]
    share.append(float(np.mean([it["teacher"] == it["truth"] for it in touch])))
P17 = np.array([it["parts"] for it in kept17]); W17 = np.array([it["teacher"] for it in kept17])
lk = np.zeros(17, int)
for js in (130001, 130018):
    J = RelJar(17, 16, js, robust=True); J.consolidate(P17, W17, max_rounds=10000, max_seconds=150); lk += J.locked
maj = np.array(share) > 0.5
out["robust_majority_mod17"] = {"share_right_per_symbol": share, "locked_twins_per_symbol": lk.tolist(),
                                "majority_right_locked": f"{int(lk[maj].sum())} of {2 * int(maj.sum())}",
                                "majority_wrong_locked": f"{int(lk[~maj].sum())} of {2 * int((~maj).sum())}"}
print("Prop 12 mod 17: symbols mostly taught right locked", out["robust_majority_mod17"]["majority_right_locked"],
      "twin-slots; mostly taught wrong locked", out["robust_majority_mod17"]["majority_wrong_locked"], flush=True)

json.dump(out, open("theory_checks.json", "w"), indent=1, default=str)
print(f"done in {time.time() - t0:.0f}s")
