"""Structured hallucination with OUTSIDE knowledge in the jar (the enwik9 situation: the jar knows what the unit itself
does not show). Same net, rules and relations as sh_test.py; the jar starts preloaded from data outside the test sample:
  python: the package's symbol table: names defined in every OTHER file of fluidgraph (functions, classes, constants),
          by module and alias ('from .lvs import langs as L' -> L.<name>), and the attribute names used on stdlib
          modules (os., re., json., ...) in the other files.
  json  : the schema and last values from the rest of mem.jsonl (rows outside the 120 KB sample).
  logs  : line templates from every other log file under ~/neosss (not the sample's logs).
Two settings, both measured against the net alone on the same units:
  A whole sample (as before, the net sees all earlier text of the sample)
  B random access: every unit coded on its own (python: each file; json: each line; logs: each file), the jar keeps
    only its outside knowledge between units (no learning across units), like enwik9 pages.
The outside knowledge is shared like the net (not counted in the bits); its xz size is reported.
python3 sh_outside.py -> results/general/sh_outside.json"""
import copy, glob, json, lzma, math, os, re

import general_test as G
import sh_test as S

HOME = os.path.expanduser("~"); PKG = f"{HOME}/datatest/src/fluidgraph"


# ---------- python: package symbol table ----------
def defs_of(src):
    out = {}
    for m in re.finditer(r"^(?:def|class)\s+([A-Za-z_]\w*)|^([A-Z_][A-Z0-9_]*)\s*=", src, re.M):
        n = m.group(1) or m.group(2); out[n] = out.get(n, 0) + 1
    return out


class PyOut(S.PyJar):
    def __init__(s, others):
        super().__init__(); s.pkg = {}; s.alias = {}
        for path, src in others:
            stem = os.path.splitext(os.path.basename(path))[0]; s.pkg[stem] = defs_of(src)
            for line in src.splitlines(True):
                s.line_done(line)  # stdlib attribute usage (os.path, re.compile, ...) and class attributes
        s.cls = None; s.prev_indent = 0; s.prev_colon = False

    def line_done(s, line):
        super().line_done(line)
        for m in re.finditer(r"from\s+\.(?:[\w.]*)\s+import\s+([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?", line):
            s.alias[m.group(2) or m.group(1)] = m.group(1)
        for m in re.finditer(r"from\s+\.([\w]+)\s+import\s+", line):
            s.alias.setdefault("__from__", m.group(1))

    def predict(s, pre):
        out = super().predict(pre)
        m = re.search(r"\b([A-Za-z_]\w*)(\.?)$", pre)
        if m and m.group(1) in s.alias and s.alias[m.group(1)] in s.pkg:
            D = s.pkg[s.alias[m.group(1)]]; dot = "" if m.group(2) else "."
            out.append(("p_pkgattr", [dot + x for x in sorted(D, key=lambda x: -D[x])]))
        m = re.search(r"^from\s+\.([\w.]*?)(\w+)\s+import\s+$", pre)
        if m and m.group(2) in s.pkg:
            D = s.pkg[m.group(2)]; out.append(("p_import", sorted(D, key=lambda x: -D[x])))
        return out


def units_python(sample):
    files = sorted(glob.glob(f"{PKG}/**/*.py", recursive=True)); src = {f: open(f, "rb").read() for f in files}
    units, got = [], b""
    for f in files:
        if len(got) >= len(sample):
            break
        part = src[f][:len(sample) - len(got)]; units.append((f, part)); got += part
    assert got == sample
    return units, src


# ---------- json ----------
def json_outside():
    b = open(f"{HOME}/neosss/fused_net/results/rigor/mem.jsonl", "rb").read(); rest = b[len(G.DATA["json"]):]
    j = S.JsonJar()
    for line in rest.decode().splitlines(True):
        j.line_done(line)
    return j, rest


# ---------- logs ----------
def log_outside():
    sample_files = sorted(glob.glob(f"{HOME}/neosss/logs/*.log")); used, got = [], 0
    for f in sample_files:
        if got >= len(G.DATA["logs"]):
            break
        used.append(f); got += os.path.getsize(f)
    others = [f for f in glob.glob(f"{HOME}/neosss/**/*.log", recursive=True) if f not in used and os.path.getsize(f) < 2_000_000]
    others += [f for f in glob.glob(f"{HOME}/neosss/**/log_*.txt", recursive=True)]
    j = S.LogJar(); j.CAP = 400; text = b""
    for f in sorted(others):
        t = open(f, "rb").read(); text += t
        for line in t.decode("utf-8", "replace").splitlines(True):
            j.line_done(line)
    return j, text, used


def total(results):
    nb = sum(r["bytes"] for r in results); net = sum(r["net_bpb"] * r["bytes"] for r in results); sh = sum(r["sh_bpb"] * r["bytes"] for r in results)
    return dict(units=len(results), bytes=nb, net_bpb=net / nb, sh_bpb=sh / nb, saving_pct=100 * (1 - sh / net))


if __name__ == "__main__":
    import builtins
    os.makedirs("results/general", exist_ok=True); out = {}
    _print = builtins.print; builtins.print = lambda *a, **k: None  # keep per-unit lines quiet
    # python
    units, src = units_python(G.DATA["python"])
    allp = PyOut([(f, s.decode()) for f, s in src.items() if f not in dict(units)])
    A = S.run("python", G.DATA["python"], copy.deepcopy(allp))
    B = [S.run("python", part, PyOut([(g, s.decode()) for g, s in src.items() if g != f])) for f, part in units]
    py_k = len(lzma.compress(json.dumps(allp.pkg).encode(), preset=9))
    out["python"] = dict(A=A, B=total(B), outside_xz_bytes=py_k)
    # json
    jj, jrest = json_outside()
    A = S.run("json", G.DATA["json"], copy.deepcopy(jj))
    B = [S.run("json", line, copy.deepcopy(jj)) for line in G.DATA["json"].splitlines(True)]
    out["json"] = dict(A=A, B=total(B), outside_xz_bytes=len(lzma.compress(json.dumps([jj.K, jj.V]).encode(), preset=9)))
    # logs
    lj, ltext, used = log_outside()
    A = S.run("logs", G.DATA["logs"], copy.deepcopy(lj))
    parts, got = [], b""
    for f in used:
        p = open(f, "rb").read()[:len(G.DATA["logs"]) - len(got)]; got += p
        if p:
            parts.append(p)
    assert got == G.DATA["logs"]
    B = [S.run("logs", p, copy.deepcopy(lj)) for p in parts]
    out["logs"] = dict(A=A, B=total(B), outside_xz_bytes=len(lzma.compress(json.dumps([t[0] for t in lj.T]).encode(), preset=9)))
    builtins.print = _print
    for k, v in out.items():
        print(k, "A whole:", round(v["A"]["saving_pct"], 2), "% | B random access:", round(v["B"]["saving_pct"], 2), "% on", v["B"]["units"],
              "units, net", round(v["B"]["net_bpb"], 3), "-> ", round(v["B"]["sh_bpb"], 3), "bpb | outside xz", v["outside_xz_bytes"], "B")
    json.dump(out, open("results/general/sh_outside.json", "w"), indent=1)
