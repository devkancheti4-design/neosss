import sys, time, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from combination_jar import RelJar
from derivation_test import modp_deg, add600
from derivation_investigation import is_table_fact
name = sys.argv[1]
P, W, Pq, Wq, S, wh = modp_deg(307, 12, 119) if name == "mod307" else add600(119)
J = RelJar(S, 16, 119, law_version=4); J.reduced_len = "median"
t0 = time.time(); R = J.consolidate(P, W, max_rounds=3000, max_seconds=600)
o = J.answer(Pq, wh)
tab = sum(is_table_fact(r, 307) for r in J.derived) if name == "mod307" else sum(len(r) == 3 for r in J.derived)
print(f"DIAGNOSTIC {name} dev seed 119, law v2 with REDUCED = no longer than the TYPICAL original (3): right {100 * np.mean(o == Wq):.1f}% "
      f"wrong {100 * np.mean((o >= 0) & (o != Wq)):.1f}% | derived {len(J.derived)} (3-symbol {tab}) steps {len(J.steps)} rounds {R} {time.time() - t0:.0f}s", flush=True)
