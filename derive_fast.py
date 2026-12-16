"""Loads derive_fast.c (compiled on first use) and runs the partner search over threads."""
import ctypes as ct
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import chain

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, LIB = os.path.join(HERE, "derive_fast.c"), os.path.join(HERE, "derive_fast.dylib")
if not os.path.exists(LIB) or os.path.getmtime(LIB) < os.path.getmtime(SRC):
    tmp = f"{LIB}.{os.getpid()}"
    subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", "-o", tmp, SRC], check=True)
    os.replace(tmp, LIB)
_l = ct.CDLL(LIB)
_p = lambda a: a.ctypes.data_as(ct.c_void_p)
_l.held_new.restype = ct.c_void_p; _l.held_new.argtypes = [ct.c_int64] + [ct.c_void_p] * 3
_l.held_free.argtypes = [ct.c_void_p]
_l.derive_range.argtypes = [ct.c_int64] * 3 + [ct.c_void_p] * 7 + [ct.c_int] * 2 + [ct.c_void_p] * 4
THREADS = int(os.environ.get("DERIVE_THREADS", "4"))


def search(facts, pm1, lens, usable, S, bound):
    """(partner fact index or -1, result length or 0, result symbols, result coefficients) for every usable fact."""
    assert lens.max() <= 64
    tot = int(lens.sum())
    sym = np.fromiter(chain.from_iterable(r for r, k in zip(facts, pm1) if k), np.int32, tot)
    cf = np.fromiter(chain.from_iterable(r.values() for r, k in zip(facts, pm1) if k), np.int8, tot)
    ptr = np.concatenate([[0], np.cumsum(lens)]).astype(np.int32)
    ul = lens[usable]; pos = np.repeat(np.arange(len(usable), dtype=np.int32), ul)
    starts = ptr[usable].astype(np.int64)
    flat = np.repeat(starts - np.concatenate([[0], np.cumsum(ul)[:-1]]), ul) + np.arange(int(ul.sum()))
    us = sym[flat]
    order = np.argsort(us, kind="stable"); post = pos[order]
    pp = np.concatenate([[0], np.cumsum(np.bincount(us, minlength=S))]).astype(np.int64)
    n = len(usable); width = bound
    g, ln = np.full(n, -1, np.int64), np.zeros(n, np.int32)
    rs, rc = np.zeros((n, width), np.int32), np.zeros((n, width), np.int8)
    H = _l.held_new(len(facts), _p(ptr), _p(sym), _p(cf))
    cuts = np.linspace(0, n, THREADS * 8 + 1).astype(int) if n > 2000 else np.array([0, n])
    run = lambda k: _l.derive_range(int(cuts[k]), int(cuts[k + 1]), n, _p(usable), _p(ptr), _p(sym), _p(cf), _p(pp), _p(post), H, bound, width, _p(g), _p(ln), _p(rs), _p(rc))
    with ThreadPoolExecutor(THREADS) as ex:
        assert not any(ex.map(run, range(len(cuts) - 1)))
    _l.held_free(H)
    return g, ln.astype(np.int64), rs, rc
