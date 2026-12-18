"""Pick the toughest round-trip sample from all of enwik9: random pages plus the hardest kinds
(most links, most templates, tables, non-standard headers, most non-ASCII, invalid UTF-8, biggest, smallest).
Pages are capped at 40 KB so the one-token-at-a-time GPU round trip fits the budget.  Writes results/tough_pages.json."""
import json, re, sys
import numpy as np
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0])
import header_jar
from pages import load

m, st, en, titles = load(); P = len(st)
CAP = 40_000; rows = []
for i in range(1, P):
    t = m[st[i]:en[i]]; n = len(t)
    if n > CAP:
        continue
    try:
        t.decode("utf-8"); bad = 0
    except UnicodeDecodeError:
        bad = 1
    rows.append((i, n, t.count(b"[["), t.count(b"{{"), t.count(b"{|"), 0 if header_jar.H.match(t) else 1,
                 sum(b >= 128 for b in t) / n, bad))
R = np.array(rows, dtype=float); idx = R[:, 0].astype(int); n = R[:, 1]; big = n >= 2000
rng = np.random.default_rng(777); pick, why = [], {}


def take(name, order, k):
    c = 0
    for j in order:
        p = int(idx[j])
        if p not in why:
            why[p] = name; pick.append(p); c += 1
        if c == k:
            break


def top(score, k, name, mask=None):
    s = np.where(mask if mask is not None else True, score, -1); order = np.argsort(-s); take(name, [j for j in order if s[j] > 0], k)


top(R[:, 7], 5, "invalid_utf8")
top(R[:, 5], 10, "nonstandard_header")
top(R[:, 2] / n, 10, "most_links_per_byte", big)
top(R[:, 3] / n, 10, "most_templates_per_byte", big)
top(R[:, 4], 10, "most_tables")
top(R[:, 6], 10, "most_non_ascii", big)
take("biggest_20_40KB", rng.permutation(np.where(n >= 20_000)[0]), 10)
take("smallest", np.argsort(n), 5)
take("random", rng.permutation(len(idx)), 30)
out = [dict(piece=p, kind=why[p]) for p in pick]
json.dump(out, open(__file__.rsplit("/gpu/", 1)[0] + "/results/tough_pages.json", "w"), indent=0)
from collections import Counter
print(len(out), "pages", dict(Counter(why.values())), f"invalid utf8 in all of enwik9 (<=40KB): {int(R[:,7].sum())}")
