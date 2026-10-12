"""MACHINE TEACHING, step 1: the TEACHER answers a fixed pool of questions (asked once, cached to teacher_pool.json).
   HF_HUB_OFFLINE=1 python3 teacher_pool.py
Teacher: mlx-community/Qwen2.5-7B-Instruct-4bit (local, greedy, "Answer with the number only.").
Pool (pool seed 2026, independent of every student seed):
  add     a + b, a, b in 0..99             2,000 distinct pairs of the 10,000
  mod17   (a + b) mod 17                   all 289 pairs
  dsum    sum of the digits of n, n in 1000..9999   2,000 distinct numbers of the 9,000
The teacher's answer is the first integer in its reply (None if there is none). The truth is stored beside it; students
never see the truth, only the teacher's answers."""
import json
import re
import time

import numpy as np
from mlx_lm import batch_generate, load

TEACHER = "mlx-community/Qwen2.5-7B-Instruct-4bit"


def pool():
    rng = np.random.default_rng(2026)
    out = {}
    c = rng.choice(10000, 2000, replace=False)
    out["add"] = [{"q": f"What is {a} + {b}?", "parts": [int(a), int(b)], "truth": int(a + b)} for a, b in zip(c // 100, c % 100)]
    out["mod17"] = [{"q": f"What is ({a} + {b}) mod 17?", "parts": [a, b], "truth": (a + b) % 17} for a in range(17) for b in range(17)]
    ns = 1000 + rng.choice(9000, 2000, replace=False)
    out["dsum"] = [{"q": f"What is the sum of the digits of {n}?", "parts": [int(d) for d in str(n)], "truth": sum(int(d) for d in str(n))}
                   for n in ns]
    return out


def main():
    model, tok = load(TEACHER)
    P = pool()
    for task, items in P.items():
        t0 = time.time()
        prompts = [tok.encode(tok.apply_chat_template([{"role": "system", "content": "Answer with the number only."},
                                                       {"role": "user", "content": it["q"]}], add_generation_prompt=True,
                                                      tokenize=False)) for it in items]
        texts = []
        for i in range(0, len(prompts), 64):
            texts += batch_generate(model, tok, prompts[i:i + 64], max_tokens=8).texts
        for it, t in zip(items, texts):
            m = re.search(r"-?\d+", t)
            it["reply"], it["teacher"] = t, (int(m.group()) if m else None)
        right = sum(it["teacher"] == it["truth"] for it in items)
        print(f"{task}: teacher right {right}/{len(items)} = {100 * right / len(items):.1f}% | {time.time() - t0:.0f}s", flush=True)
    json.dump({"teacher": TEACHER, "pool": P}, open("teacher_pool.json", "w"))


if __name__ == "__main__":
    main()
