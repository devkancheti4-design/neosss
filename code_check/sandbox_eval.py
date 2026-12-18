"""Runs one candidate on every input. usage: python3 -I sandbox_eval.py <code file> <lo>   -> JSON list (None = error / not 0..96)"""
import json
import resource
import sys
resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
code, lo = open(sys.argv[1]).read(), int(sys.argv[2])
out = []
try:
    g = {}
    exec(code, g)
    f = g["f"]
    for a in range(lo, 97):
        for b in range(lo, 97):
            try:
                v = f(a, b)
                out.append(int(v) if isinstance(v, (int, bool)) and 0 <= int(v) <= 96 else None)
            except Exception:
                out.append(None)
except Exception:
    out = None
print(json.dumps(out))
