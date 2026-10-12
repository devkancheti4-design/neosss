"""THE JAR AS A TRAINING METHOD THAT TRAINS OTHER MACHINES (predictions: PREDICTIONS_trainer.md).   python3 trainer_test.py <seed>
Task: the digit sum of a 4-digit number.

The jar learns (the jar method: robust twins, section 68) from 1,000 of Qwen's answers, then trains a backprop student by
answering fresh questions. The student learns only from the jar's answers; the jar teaches only what it answers.

Students (each the MLP of section 68, AdamW, step picked on 10% of ITS OWN teacher's answers):
  A1  trained by Qwen directly      Qwen's answers to the same 1,000 questions the jar learned from
  A2  trained by Qwen directly      all 2,000 of Qwen's cached answers
  B1  trained by the jar            the jar's answers to 1,000 fresh questions
  B2  trained by the jar            the jar's answers to 5,000 fresh questions (the jar can answer as many as asked)
  T1  reference: the truth          true answers to 1,000 fresh questions
  T2  reference: the truth          true answers to 5,000 fresh questions

All are scored against the truth on the same 2,000 held-out numbers, used by no one for training.
Writes trainer_results_s<seed>.json."""
import json
import sys
import time

import numpy as np

import teaching_test as tt

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 160
rng = np.random.default_rng(seed)
pool = json.load(open("teacher_pool.json"))["pool"]["dsum"]
qwen = {int("".join(map(str, it["parts"]))): it["teacher"] for it in pool}
digits = lambda ns: [[int(c) for c in str(n)] for n in ns]
dsum = lambda ns: [sum(d) for d in digits(ns)]

others = rng.permutation(np.array(sorted(set(range(1000, 10000)) - set(qwen))))
test, fresh = others[:2000], others[2000:7000]
truth_test = np.array(dsum(test))
pool_n = np.array(sorted(qwen))
taught = rng.choice(pool_n, 1000, replace=False)
ok = lambda ns: [n for n in ns if qwen[n] is not None and 0 <= qwen[n] <= 36]

res = {"seed": seed, "qwen_right_on_its_answers": float(np.mean([qwen[n] == s for n, s in zip(pool_n, dsum(pool_n))]))}
t0 = time.time()
tq = ok(taught)
out, info = tt.jar_student("dsum", digits(tq), [qwen[n] for n in tq], digits(np.concatenate([test, fresh])), seed, robust=True)
out = np.asarray(out); jar_test, jar_fresh = out[:2000], out[2000:]
res["jar"] = {"right": float(np.mean(jar_test == truth_test)), "wrong": float(np.mean((jar_test >= 0) & (jar_test != truth_test))),
              "abstain": float(np.mean(jar_test < 0)), "seconds": time.time() - t0}
print(f"seed {seed}: Qwen right on its answers {100 * res['qwen_right_on_its_answers']:.0f}% | the JAR itself: right {100 * res['jar']['right']:.1f}% "
      f"wrong {100 * res['jar']['wrong']:.1f}% abstain {100 * res['jar']['abstain']:.1f}% | {res['jar']['seconds']:.0f}s", flush=True)

fresh_truth = np.array(dsum(fresh))
arms = {}
arms["A1 Qwen 1,000"] = (digits(tq), [qwen[n] for n in tq])
qa = ok(pool_n)
arms["A2 Qwen 2,000"] = (digits(qa), [qwen[n] for n in qa])
for name, k in (("B1 jar 1,000", 1000), ("B2 jar 5,000", 5000)):
    ans = jar_fresh[:k]; keep = ans >= 0
    arms[name] = (digits(fresh[:k][keep]), ans[keep].tolist())
arms["T1 truth 1,000"] = (digits(fresh[:1000]), fresh_truth[:1000].tolist())
arms["T2 truth 5,000"] = (digits(fresh), fresh_truth.tolist())
res["students"] = {}
for name, (P, W) in arms.items():
    t0 = time.time()
    o, _ = tt.backprop_student("dsum", P, W, digits(test), seed)
    o = np.asarray(o)
    right_taught = None
    if name.startswith("B"):
        k = 1000 if "1,000" in name else 5000
        ans = jar_fresh[:k]; keep = ans >= 0
        right_taught = float(np.mean(ans[keep] == fresh_truth[:k][keep]))
    elif name.startswith("A"):
        right_taught = float(np.mean(np.array(W) == np.array([sum(p) for p in P])))
    else:
        right_taught = 1.0
    res["students"][name] = {"taught": len(W), "taught_right": right_taught, "right": float(np.mean(o == truth_test)),
                             "seconds": time.time() - t0}
    print(f"seed {seed} student {name:15s}: taught {len(W):5d} answers ({100 * right_taught:5.1f}% of them right) -> right "
          f"{100 * res['students'][name]['right']:5.1f}% on held-out numbers | {res['students'][name]['seconds']:.0f}s", flush=True)
json.dump(res, open(f"trainer_results_s{seed}.json", "w"), indent=1)
