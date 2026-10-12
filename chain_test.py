"""MACHINES TEACHING MACHINES, a chain (predictions: PREDICTIONS_chain.md).   python3 chain_test.py <seed>
Task: the digit sum of a 4-digit number (1000..9999).
Generation 0, the TEACHER: Qwen2.5-7B-Instruct (cached answers, teacher_pool.json; 66% right).
Generation 1 learns from 1,000 of Qwen's answers. Generation k+1 learns ONLY from generation k's answers to 1,000 FRESH
questions, never from the truth and never from Qwen:
  - a JAR teaches only what it answers (it abstains on the rest);
  - a BACKPROP network answers everything.
Two chains, each machine the same design at every generation:
  JAR CHAIN       the robust jar with twins (teaching_test.jar_student, robust=True)
  BACKPROP CHAIN  the MLP of section 68 (teaching_test.backprop_student)
Each generation is scored against the truth on the same 2,000 held-out numbers, used by no one for teaching.
Generations 1-4. Writes chain_results_s<seed>.json."""
import json
import sys
import time

import numpy as np

import teaching_test as tt

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 140
GENS, N_TEACH, N_TEST = 4, 1000, 2000
rng = np.random.default_rng(seed)
pool = json.load(open("teacher_pool.json"))["pool"]["dsum"]
pool_n = {int("".join(map(str, it["parts"]))): it["teacher"] for it in pool}
digits = lambda ns: [[int(c) for c in str(n)] for n in ns]
dsum = lambda ns: [sum(d) for d in digits(ns)]

others = np.array(sorted(set(range(1000, 10000)) - set(pool_n)))
order = rng.permutation(others)
test = order[:N_TEST]                                    # held out from every machine
fresh = list(order[N_TEST:])                             # questions for generations 2..4
gen1_q = rng.choice(np.array(sorted(pool_n)), N_TEACH, replace=False)
qwen_rest = np.array(sorted(set(pool_n) - set(gen1_q.tolist())))
res = {"seed": seed, "qwen_right_on_its_other_pool_questions": float(np.mean([pool_n[n] == s for n, s in zip(qwen_rest, dsum(qwen_rest))])),
       "qwen_right_on_taught": float(np.mean([pool_n[n] == s for n, s in zip(gen1_q, dsum(gen1_q))]))}
truth_test = np.array(dsum(test))
print(f"seed {seed}: Qwen (generation 0) right on the 1,000 it taught {100 * res['qwen_right_on_taught']:.0f}%, on its other pool "
      f"questions {100 * res['qwen_right_on_its_other_pool_questions']:.0f}%", flush=True)

for chain in ("jar", "backprop"):
    taught_q = list(gen1_q)
    taught_a = [pool_n[n] for n in gen1_q]
    rows = []
    for g in range(1, GENS + 1):
        keep = [i for i, a in enumerate(taught_a) if a is not None and 0 <= a <= 36]
        Ptr = digits([taught_q[i] for i in keep]); Wtr = [taught_a[i] for i in keep]
        next_q = fresh[(g - 1) * N_TEACH: g * N_TEACH]
        ask = np.concatenate([test, next_q])
        t0 = time.time()
        if chain == "jar":
            out, _ = tt.jar_student("dsum", Ptr, Wtr, digits(ask), seed * 10 + g, robust=True)
        else:
            out, _ = tt.backprop_student("dsum", Ptr, Wtr, digits(ask), seed * 10 + g)
        out = np.asarray(out)
        o_test, o_next = out[:N_TEST], out[N_TEST:]
        taught_right = float(np.mean(np.array(Wtr) == np.array(dsum([taught_q[i] for i in keep])))) if keep else 0.0
        row = {"generation": g, "taught_facts": len(keep), "taught_facts_right": taught_right,
               "right": float(np.mean(o_test == truth_test)), "wrong": float(np.mean((o_test >= 0) & (o_test != truth_test))),
               "abstain": float(np.mean(o_test < 0)), "seconds": time.time() - t0}
        rows.append(row)
        print(f"seed {seed} {chain:8s} generation {g}: taught {len(keep):4d} facts ({100 * taught_right:5.1f}% of them right) -> "
              f"right {100 * row['right']:5.1f}% wrong {100 * row['wrong']:5.1f}% abstain {100 * row['abstain']:5.1f}% | {row['seconds']:.0f}s", flush=True)
        taught_q = list(next_q)
        taught_a = [int(a) if a >= 0 else None for a in o_next]      # a jar teaches only what it answers
    res[chain] = rows
    json.dump(res, open(f"chain_results_s{seed}.json", "w"), indent=1)
