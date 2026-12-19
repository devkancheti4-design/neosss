"""Structured hallucination on Python, JSON and logs (the user's design): the frozen net predicts everything; the jar
holds each kind's RULES and RELATIONS and, where they fix what comes next, supplies it exactly. Byte-exact by
construction: every jar prediction is made from the text before it plus the jar's state, which the decoder also has.

At a token boundary the jar may offer candidates (from its rules or relations). An adaptive yes/no per rule says whether
one is right; if yes, its index (adaptive per rule) and the covered tokens cost nothing more. If no, the net pays as
usual. Every bit is counted; the jar's state is learned from the file itself as it goes (no outside tables).

  JSON  rules: the schema (key order of the line before: keys, quotes, colons, commas, closing brace)
        relations: a value equals the line before's value for that key, or it plus 1 (counters)
  logs  rules: line templates (lines before, numbers as slots): the literal text after a slot or at line start
        relations: a slot equals the same slot of the matching line before
  python rules: indentation (same as the line before, +4 after ':'), 'self' as a method's first parameter
        relations: the call graph: after 'self.' the names defined on self so far in this class (methods and
        attributes); after 'X.' for an imported module X, the names used on X before; after 'def ' nothing
Same net and same files as general_test.py.  python3 sh_test.py -> results/general/sh_result.json"""
import json, math, os, re, sys

import numpy as np

import general_test as G   # net, tokenizer, DATA, net_bits

NUM = re.compile(r"[-+]?\d[\d.,eE:%+-]*")
ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


# ---------------- JSON ----------------
class JsonJar:
    def __init__(s):
        s.K = None; s.V = {}

    def line_done(s, line):
        try:
            d = json.loads(line)
        except Exception:
            return
        if isinstance(d, dict):
            s.K = list(d); s.V = {k: json.dumps(v) for k, v in d.items()}

    def predict(s, pre):
        if not s.K:
            return []
        if pre == "":
            return [("j_open", ['{"%s": ' % s.K[0]])]
        if pre.endswith('": '):
            k = pre[pre.rfind('"', 0, len(pre) - 3) + 1:len(pre) - 3]
            if k in s.V:
                c = [s.V[k]]
                try:
                    v = json.loads(s.V[k])
                    if isinstance(v, int) and not isinstance(v, bool):
                        c.append(str(v + 1))
                except Exception:
                    pass
                return [("j_val:" + k, c)]
            return []
        # does pre end with a complete value of key number i? (strings, lists, objects are closed by grammar;
        # a number may still go on, so the jar may be wrong there and pays a 'no')
        i = pre.rfind('": ')
        if i < 0:
            return []
        val = pre[i + 3:]
        try:
            _, e = json.JSONDecoder().raw_decode(val)
        except Exception:
            return []
        if e != len(val):
            return []
        k = pre[pre.rfind('"', 0, i) + 1:i]
        if k not in s.K:
            return []
        j = s.K.index(k)
        return [("j_next", [', "%s": ' % s.K[j + 1] if j + 1 < len(s.K) else "}\n"])]


# ---------------- logs ----------------
def template(line):
    lits, slots, p = [], [], 0
    for m in NUM.finditer(line):
        lits.append(line[p:m.start()]); slots.append(m.group()); p = m.end()
    lits.append(line[p:]); return lits, slots


class LogJar:
    CAP = 60

    def __init__(s):
        s.T = []  # recent distinct templates, most recent first: (lits, slots of the latest line of it)

    def line_done(s, line):
        lits, slots = template(line)
        s.T = [t for t in s.T if t[0] != lits][:s.CAP]; s.T.insert(0, (lits, slots))

    def predict(s, pre):
        if not s.T:
            return []
        if pre == "":
            seen, c = set(), []
            for lits, _ in s.T:
                if lits[0] and lits[0] not in seen:
                    seen.add(lits[0]); c.append(lits[0])
            return [("l_start", c[:16])] if c else []
        for lits, slots in s.T:  # the most recent template that fits the line so far
            p, k = 0, 0
            ok = True
            while True:
                L = lits[k]
                if pre.startswith(L, p):
                    p += len(L)
                elif L.startswith(pre[p:]):
                    ok = False; break  # inside a literal (jar was wrong earlier or line differs): no offer
                else:
                    ok = False; break
                if k == len(slots):
                    ok = False; break
                if p == len(pre):
                    return [("l_slot", [slots[k]])]  # at a slot start: relation, same slot as the line before
                m = NUM.match(pre, p)
                if not m:
                    ok = False; break
                p = m.end(); k += 1
                if p == len(pre):
                    return [("l_lit", [lits[k]])]  # right after a slot: the literal that follows in this template
            if not ok:
                continue
        return []


# ---------------- python ----------------
class PyJar:
    def __init__(s):
        s.prev_indent = 0; s.prev_colon = False; s.cls_attrs = {}; s.cls = None; s.mod_names = {}; s.imports = set()

    def line_done(s, line):
        st = line.rstrip("\n"); ind = len(st) - len(st.lstrip(" "))
        if st.strip():
            s.prev_indent, s.prev_colon = ind, st.rstrip().endswith(":")
            if ind == 0:
                m = re.match(r"class\s+([A-Za-z_]\w*)", st); s.cls = m.group(1) if m else None
                for m in re.finditer(r"^(?:from\s+[\w.]+\s+)?import\s+(.+)$", st):
                    for part in m.group(1).split(","):
                        nm = part.strip().split(" as ")[-1].strip().split(".")[0]
                        if nm.isidentifier():
                            s.imports.add(nm)
            if s.cls:
                A = s.cls_attrs.setdefault(s.cls, {})
                for m in re.finditer(r"self\.([A-Za-z_]\w*)", st):
                    A[m.group(1)] = A.get(m.group(1), 0) + 1
                m = re.match(r"\s+def\s+([A-Za-z_]\w*)", st)
                if m:
                    A[m.group(1)] = A.get(m.group(1), 0) + 1
            for m in re.finditer(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)", st):
                if m.group(1) in s.imports:
                    D = s.mod_names.setdefault(m.group(1), {}); D[m.group(2)] = D.get(m.group(2), 0) + 1

    def predict(s, pre):
        out = []
        if pre == "":
            n = s.prev_indent + (4 if s.prev_colon else 0)
            if n:
                out.append(("p_indent", [" " * n]))
            return out
        if s.cls and re.search(r"^\s+def\s+[A-Za-z_]\w*\($", pre):
            out.append(("p_self", ["self"]))
        m = re.search(r"\b([A-Za-z_]\w*)(\.?)$", pre)  # the tokenizer often glues the dot to the name: offer ".name" too
        if m:
            dot = "" if m.group(2) else "."
            if m.group(1) == "self" and s.cls in s.cls_attrs:
                A = s.cls_attrs[s.cls]; out.append(("p_selfattr", [dot + x for x in sorted(A, key=lambda x: -A[x])]))
            elif m.group(1) in s.mod_names:
                D = s.mod_names[m.group(1)]; out.append(("p_modattr", [dot + x for x in sorted(D, key=lambda x: -D[x])]))
        return out


def run(name, b, jar):
    text = b.decode("utf-8"); enc = G.tok(text, return_offsets_mapping=True); ids = enc["input_ids"]; off = enc["offset_mapping"]
    bits, top = G.net_bits(ids); NB = len(b)
    flag = {}; idx = {}  # per rule: [yes, n]; per rule: {candidate: count}
    saved = flagb = idxb = 0.0; hits = asks = 0
    line_start = 0; t = 0; ident = lambda c: c.isalnum() or c == "_"
    while t < len(ids):
        a = off[t][0]
        nl = text.rfind("\n", 0, a)
        ls = nl + 1
        while line_start < ls:  # finish lines that ended before this token
            e = text.index("\n", line_start) + 1; jar.line_done(text[line_start:e]); line_start = e
        pre = text[ls:a]
        offers = jar.predict(pre) if top[t] < G.THETA else []  # the jar speaks only where the net is unsure (decoder sees the same)
        took = False
        for rule, cands in offers:
            if not cands:
                continue
            key = rule.split(":")[0] if rule.startswith("j_val") else rule
            hit = None
            for c in cands:
                if text.startswith(c, a) and (rule not in ("p_selfattr", "p_modattr") or not ident(text[a + len(c):a + len(c) + 1] or " ")):
                    hit = c; break
            asks += 1; y, n = flag.get(rule, [0, 0]); q = (y + .5) / (n + 1)
            if hit is None:
                flagb -= math.log2(1 - q); flag[rule] = [y, n + 1]; continue
            # covered tokens: those that lie inside [a, a+len(hit))
            tj = t
            while tj < len(ids) and off[tj][1] <= a + len(hit):
                tj += 1
            if tj == t:
                flagb -= math.log2(1 - q); flag[rule] = [y, n + 1]; continue
            flagb -= math.log2(q); flag[rule] = [y + 1, n + 1]
            C = idx.setdefault(rule, {}); tot = sum(C.values()); K = max(len(cands), 1)
            if len(cands) > 1:
                idxb -= math.log2((C.get(hit, 0) + .5) / (tot + .5 * K))
            C[hit] = C.get(hit, 0) + 1
            saved += bits[t:tj].sum(); hits += 1; t = tj; took = True; break
        if not took:
            t += 1
    net = bits.sum(); nj = net - saved + flagb + idxb
    r = dict(kind=name, bytes=NB, net_bpb=net / NB, sh_bpb=nj / NB, saving_pct=100 * (1 - nj / net), jar_offers=asks, jar_hits=hits,
             flag_bits=round(flagb), index_bits=round(idxb), net_bits_replaced=round(saved),
             per_rule={k: v for k, v in flag.items()})
    print(json.dumps(r), flush=True); return r


if __name__ == "__main__":
    os.makedirs("results/general", exist_ok=True)
    J = {"python": PyJar, "json": JsonJar, "logs": LogJar}
    res = [run(k, v, J[k]()) for k, v in G.DATA.items()]
    json.dump(res, open("results/general/sh_result.json", "w"), indent=1)
