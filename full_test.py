"""The full jar on the Blind Sandbox (Days 1-5 and the maze control) and in the drone wind tunnel.
   SEED=0 [VERSION=2] python3 full_test.py sandbox|control|drone      (SMOKE=1: short days; VERSION=2: full_jar_v2)
Same worlds, streams and measures as ultimate2_test.py, drone_test.py and living_test.py; only the
jar changes: full_jar.FullJar (jar laws at jar level, cell laws in the cells). Settings fixed before
the full runs: sandbox rho 0.75, cap 2,000 (readings are the raw input); drone bumps, rho 0.9,
cap 4,000, raw = readings / scale; world cells rho_w 0.9; imagination H 10 steps from 8 recent
readings; 3 search steps (16 dots each) per episode; base step 0.3; 10% random steps.
"""
import json
import os
import sys
import time

import numpy as np

import full_jar as fj
import full_jar_v2 as fj2

VERSION = os.environ.get("VERSION", "1")
BASE = fj2.FullJar2 if VERSION == "2" else fj.FullJar
EXTRA = {"ctl_mode": "off"} if VERSION == "2" else {}     # version 2: the controller does not act

MODE = sys.argv[1] if len(sys.argv) > 1 else "sandbox"
SEED = int(os.environ.get("SEED", 0))
SMOKE = os.environ.get("SMOKE") == "1"
t0 = time.time()
if MODE in ("sandbox", "control"):
    sys.argv = [sys.argv[0]] + (["control"] if MODE == "control" else [])
    import sandbox_env as se
    import ultimate2_test as u2

    class Full(BASE):
        def __init__(self, rng):
            super().__init__(rng, D=se.D, A=se.A, cap=2000, rho=0.75, seed=SEED, ablate=os.environ.get("ABLATE", "").split(","), **EXTRA)
    res = {"seed": SEED, "mode": MODE, "version": VERSION, "day_steps": u2.DAY, "full_jar": u2.run(Full)}
else:
    import drone_env as de
    import drone_test as dt

    def bumps_batch(S):
        Z = np.clip(S / de.LIM, -1.2, 1.2)
        return np.exp(-((Z[:, :, None] - dt.CENTRES[None, None, :]) ** 2) / (2 * 0.25 ** 2)).reshape(len(S), -1)

    class Full(BASE):
        def __init__(self, rng):
            super().__init__(rng, D=de.D * 5, A=de.A, cap=4000, rho=0.9, code=dt.bumps, raw=lambda s: s / de.LIM,
                             Draw=de.D, code_batch=bumps_batch, scale=de.LIM, seed=SEED,
                             ablate=os.environ.get("ABLATE", "").split(","), **EXTRA)
    res = {"seed": SEED, "mode": MODE, "version": VERSION, "day_steps": dt.DAY, "full_jar": dt.run(Full)}
print(f"[full v{VERSION} {MODE} s{SEED}] full_jar: {json.dumps(res['full_jar'])}  ({time.time() - t0:.0f}s)", flush=True)
if not SMOKE:
    json.dump(res, open(f"full{'' if VERSION == '1' else VERSION}_results_{MODE}_s{SEED}.json", "w"), indent=1)
print(f"[full v{VERSION} {MODE} s{SEED}] done  ({time.time() - t0:.0f}s)", flush=True)
