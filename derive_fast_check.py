"""The C search against the original engine (git c8ab92d's combination_jar.py, path in argv[1]): every angle, lock, derived fact,
step, age and act must be identical after a full run."""
import importlib.util, sys, time
import numpy as np
import combination_jar as new
from derivation_test import TESTS, modp_deg
spec = importlib.util.spec_from_file_location("orig_jar", sys.argv[1]); orig = importlib.util.module_from_spec(spec); spec.loader.exec_module(orig)
def run(M, P, W, S, rounds, fast):
    J = M.RelJar(S, 16, 199, law_version=4); J.reduced_len, J.stop_when_locked, J.fast_search = "median", True, fast
    t = time.time(); r = J.consolidate(P, W, max_rounds=rounds); return J, r, time.time() - t
rng = np.random.default_rng(5); n = 900; Xr = rng.integers(0, 2, (n, 14))
noise = (np.stack([2 * i + Xr[:, i] for i in range(14)], 1), 28 + rng.integers(0, 2, n), None, None, 30, None)          # random labels: FLAG acts
cases = [("mod97 d6", modp_deg(97, 6, 199), 3000), ("mod97 d9", modp_deg(97, 9, 199), 3000), ("mod307 d12", modp_deg(307, 12, 199), 3000),
         ("add600", TESTS["add600"](199), 1500), ("parity14", TESTS["par14"](199), 3000), ("parity20", TESTS["par20"](199), 600),
         ("random labels", noise, 200), ("mod997 d24", modp_deg(997, 24, 199), 600)]
for name, (P, W, _, _, S, _), rounds in cases:
    a, ra, ta = run(orig, P, W, S, rounds, False); b, rb, tb = run(new, P, W, S, rounds, True)
    same = (ra == rb and np.array_equal(a.theta, b.theta) and np.array_equal(a.locked, b.locked) and [list(x.items()) for x in a.derived] == [list(x.items()) for x in b.derived]
            and [list(x.items()) for x in a.steps] == [list(x.items()) for x in b.steps] and a.step_age == b.step_age and a.flagged == b.flagged and np.array_equal(a.comb_acts3, b.comb_acts3))
    print(f"{name:14s} identical {same} | rounds {ra} | acts {b.comb_acts3.tolist()} | {ta:.1f}s -> {tb:.1f}s", flush=True)
