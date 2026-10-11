"""The living jar on the Blind Sandbox (Days 1-5 and the maze control) and in the drone wind tunnel.
   SEED=0 python3 living_test.py sandbox|control|drone      (SMOKE=1: short days)
Same worlds, streams, measures and rivals' numbers as ultimate2_test.py (sections 44) and drone_test.py
(section 45); only the jar changes: living_jar.LivingJar, every cell carrying the concept, rule,
relate and ultimate (v2) laws. Settings as before: sandbox rho 0.75, cap 2,000; drone bumps, rho 0.9,
cap 4,000; 10% random steps.
"""
import json
import os
import sys
import time

import numpy as np

import living_jar as lj

MODE = sys.argv[1] if len(sys.argv) > 1 else "sandbox"
SEED = int(os.environ.get("SEED", 0))
SMOKE = os.environ.get("SMOKE") == "1"
t0 = time.time()
if MODE in ("sandbox", "control"):
    sys.argv = [sys.argv[0]] + (["control"] if MODE == "control" else [])
    import sandbox_env as se
    import ultimate2_test as u2

    class Living(lj.LivingJar):
        def __init__(self, rng):
            super().__init__(rng, D=se.D, A=se.A, cap=2000, rho=0.75)
    res = {"seed": SEED, "mode": MODE, "day_steps": u2.DAY, "living_jar": u2.run(Living)}
else:
    import drone_env as de
    import drone_test as dt

    class Living(lj.LivingJar):
        def __init__(self, rng):
            super().__init__(rng, D=de.D * 5, A=de.A, cap=4000, rho=0.9, code=dt.bumps)
    res = {"seed": SEED, "mode": MODE, "day_steps": dt.DAY, "living_jar": dt.run(Living)}
print(f"[living {MODE} s{SEED}] living_jar: {json.dumps(res['living_jar'])}  ({time.time() - t0:.0f}s)", flush=True)
if not SMOKE:
    json.dump(res, open(f"living_results_{MODE}_s{SEED}.json", "w"), indent=1)
print(f"[living {MODE} s{SEED}] done  ({time.time() - t0:.0f}s)", flush=True)
