"""Shared pieces of the predictability / scaling test (a + b = c mod p).
Every learner at one size answers the SAME 2,000 held-out questions, which no training set of any seed contains; a seed sets
both the training facts and the learner's random start. Degree d = 3 x facts / p (how many facts each symbol appears in)."""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get("PRED_RES", os.path.join(HERE, "results"))
os.makedirs(os.path.join(RES, "answers"), exist_ok=True)


def questions(p):
    rng = np.random.default_rng(7_000_000 + p)
    q = rng.permutation(p * p)[:2000]
    return q // p, q % p, (q // p + q % p) % p


def facts(p, d, seed):
    """The first d * p / 3 facts of this seed's order of the table without the questions (more data = a superset)."""
    qa, qb, _ = questions(p)
    held = np.zeros(p * p, bool); held[qa * p + qb] = True
    pool = np.random.default_rng(1_000_003 * seed + p).permutation(p * p)
    pool = pool[~held[pool]]
    n = int(round(d * p / 3))
    assert n <= len(pool), (p, d)
    c = pool[:n]
    return c // p, c % p, (c // p + c % p) % p


def save(rec, answers):
    name = f"{rec['learner']}_p{rec['p']}_d{rec['d']:g}_s{rec['seed']}"
    np.savez_compressed(os.path.join(RES, "answers", name + ".npz"), **answers)
    with open(os.path.join(RES, "runs.jsonl"), "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def done():
    path = os.path.join(RES, "runs.jsonl")
    return {(r["learner"], r["p"], r["d"], r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
