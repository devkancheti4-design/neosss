"""THE SPEED LAW test: call the big net only where it is needed; lossless; the encoder and decoder take the same act at every step.
One symmetric runner does both sides (encode: the true value is given; decode: it is read from the stream), so every decision
depends only on what the decoder already has.  The act comes from the machine-authored law (speed_law/speed.c, via ctypes).
  python3 speed_test.py tables                 build the cheap model's static token tables (from pages NOT in any test)
  python3 speed_test.py encode <tag> <seed> <n> <maxtok>   baseline (all-BIG) + speed encode, streams written to results/speed/<tag>/
  python3 speed_test.py decode <tag>           speed decode in a separate process, byte compare
Paths: BIG = frozen Qwen2.5-Coder-0.5B (CPU float32; skipped tokens caught up in ONE batched pass); CHEAP = token model (page-local
order 0-2 + static order 0-1 tables); COPY = token match model; JAR = the jar's map lists (links, template names); FORCE = header
layout and jar-supplied names (zero bits).  Baseline = same coder, same jar, every dreaming step BIG, everything fed one token at a time.
Law constants (stated before the run): K = 16384 (the template table has 14,898 names; link lists are shorter), L = 6 tokens, M = 2,
tau = 0.6, h = 2.5 bits per byte over the last W = 64 bytes, B = 70 big calls per KB (+4), R = 24 dreaming steps;
DRIFT's 'rising' = RECENT now above RECENT at the last BIG call."""
import ctypes, hashlib, json, math, os, re, subprocess, sys, time
from collections import Counter, defaultdict, deque
import numpy as np, torch
from roundtrip import Enc, Dec, tok, lm, NL, EOS, m, st, en, titles, P, flag_counts, TOT, V
from roundtrip2 import HJ, HF, TJ, TN, TIX, TCUM, TTOT, OPEN, TNAME, side_info, head_pieces, name
from pages import TARGET

torch.set_num_threads(4)
K, L, M_, W, R = 16384, 6, 2, 64, 24
TAU, H, B = float(os.environ.get("TAU", 0.6)), float(os.environ.get("HBPB", 2.5)), float(os.environ.get("BUDGET", 70))
FOLLOW, FORCE, JAR, COPY, CHEAP, BIG = range(6)
OUT = "results/speed"; os.makedirs(OUT, exist_ok=True)

# ---- the law, exactly as authored ----
_lib = f"{OUT}/libspeed.dylib"
if not os.path.exists(_lib):
    src = open("../speed_law/speed.c").read().replace("int main(void)", "static int main_unused(void)")
    open(f"{OUT}/speed_lib.c", "w").write(src)
    subprocess.check_call(["cc", "-O2", "-fwrapv", "-w", "-shared", "-o", _lib, f"{OUT}/speed_lib.c"])
LAW = ctypes.CDLL(_lib).speed_act; LAW.argtypes = [ctypes.c_int32]; LAW.restype = ctypes.c_int


def law(live, forced=0, jarsure=0, copylong=0, easy=0, hard=0, over=0, drift=0):
    return LAW(live | forced << 1 | jarsure << 2 | copylong << 3 | easy << 4 | hard << 5 | over << 6 | drift << 7)


# ---- token bytes ----
_b2u = {}
def _bytes_to_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1)); cs = bs[:]; n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b); cs.append(256 + n); n += 1
    return {chr(c): b for b, c in zip(bs, cs)}
_u2b = _bytes_to_unicode()
TB = [b""] * V
for t_, i_ in tok.get_vocab().items():
    if i_ < V:
        try:
            TB[i_] = bytes(_u2b[c] for c in t_)
        except KeyError:
            TB[i_] = t_.encode()
TB[EOS] = b""
ids = lambda b: tok(b.decode("utf-8"))["input_ids"] if b else []


# ---- static tables for CHEAP (built from the first 3,000 pages; test pages are drawn from pieces > 20,000) ----
def build_tables():
    g0 = np.zeros(V); g1 = defaultdict(Counter); prev = NL
    for i in range(1, 3001):
        for t in ids(m[st[i]:en[i]]):
            g0[t] += 1; g1[prev][t] += 1; prev = t
    keys, nxt, cnt = [], [], []
    for p_, c in g1.items():
        top = c.most_common(64); keys.append(p_); nxt.append([t for t, _ in top] + [-1] * (64 - len(top))); cnt.append([n for _, n in top] + [0] * (64 - len(top)))
    np.savez(f"{OUT}/tables.npz", g0=g0, keys=np.array(keys), nxt=np.array(nxt), cnt=np.array(cnt))


class Cheap:
    """token model: page-local order 0-2 + static order 0-1; full-vocab integer cdf (deterministic numpy)"""
    T = None

    def __init__(s):
        if Cheap.T is None:
            z = np.load(f"{OUT}/tables.npz"); g0 = z["g0"] + 0.5
            NX, CT, KY = z["nxt"], z["cnt"], z["keys"]
            Cheap.T = dict(g0=g0 / g0.sum(), g1={int(k): (NX[j][CT[j] > 0], CT[j][CT[j] > 0].astype(np.float64)) for j, k in enumerate(KY)})
        s.l0 = Counter(); s.l1 = defaultdict(Counter); s.l2 = defaultdict(Counter); s.h = [NL, NL]

    def dist(s):
        T = Cheap.T; p2, p1 = s.h[-2], s.h[-1]; c = lambda n, k: n / (n + k)
        comps = []
        if p1 in T["g1"]:
            nx, ct = T["g1"][p1]; comps.append((1.0 * c(ct.sum(), 4), nx, ct / ct.sum()))
        for w, C in ((1.5, s.l1.get(p1)), (3.0, s.l2.get((p2, p1))), (0.3, s.l0 if s.l0 else None)):
            if C:
                n = sum(C.values()); comps.append((w * c(n, 2), np.fromiter(C.keys(), np.int64), np.fromiter(C.values(), np.float64) / n))
        wb = 0.05; p = T["g0"] * wb; tw = wb
        for w, nx, q in comps:
            np.add.at(p, nx, w * q); tw += w
        p = p / tw
        f = np.floor(p * (TOT - V)).astype(np.int64) + 1
        return np.concatenate([[0], np.cumsum(f)]), float(p.max())

    def update(s, t):
        p2, p1 = s.h[-2], s.h[-1]; s.l0[t] += 1; s.l1[p1][t] += 1; s.l2[(p2, p1)][t] += 1; s.h.append(t)


class Copy:
    def __init__(s, seed_tokens):
        s.h = list(seed_tokens); s.ix = {}; s.ok = deque(maxlen=M_); s.pred = None; s.mlen = 0
        for j in range(L, len(s.h)):
            s.ix[tuple(s.h[j - L:j])] = j

    def predict(s):
        s.pred = None; s.mlen = 0
        if len(s.h) >= L:
            j = s.ix.get(tuple(s.h[-L:]))
            if j is not None and j < len(s.h):
                s.pred = s.h[j]; k = L
                while k < 64 and j - k - 1 >= 0 and s.h[j - k - 1] == s.h[-k - 1]:
                    k += 1
                s.mlen = k
        return s.pred

    def update(s, t):
        if s.pred is not None:
            s.ok.append(s.pred == t)
        s.pred = None
        if len(s.h) >= L:
            s.ix[tuple(s.h[-L:])] = len(s.h)
        s.h.append(t)

    def long(s):
        return int(s.pred is not None and s.mlen >= L and len(s.ok) == M_ and all(s.ok))


class Big:
    """the big net; skipped tokens are caught up in one batched pass (speed) or one token at a time (baseline)"""
    def __init__(s, batched):
        s.batched = batched; s.past = None; s.pending = [NL]; s.calls = 0

    def feed(s, toks):
        s.pending += toks
        if not s.batched:
            s._run(one=True)

    def _run(s, one=False):
        with torch.no_grad():
            if one:
                for t in s.pending:
                    o = lm(input_ids=torch.tensor([[t]]), past_key_values=s.past, use_cache=True); s.past = o.past_key_values; s.calls += 1
            else:
                o = lm(input_ids=torch.tensor([s.pending]), past_key_values=s.past, use_cache=True); s.past = o.past_key_values; s.calls += 1
        s.logits = o.logits[0, -1]; s.pending = []

    def cdf(s):
        if s.pending:
            s._run(one=not s.batched)
        p = torch.softmax(s.logits.double(), -1).cpu().numpy()
        f = np.floor(p * (TOT - V)).astype(np.int64) + 1
        return np.concatenate([[0], np.cumsum(f)])


class Coder:
    """encode (truth given) and decode share every line: code(c0..) in encode, read in decode"""
    def __init__(s, data=None):
        s.E = Enc() if data is None else None; s.D = Dec(data) if data is not None else None; s.bits = 0.0

    def sym(s, cdf, x=None):          # cdf: integer array, len n+1
        tot = int(cdf[-1])
        if s.D is not None:
            x = int(np.searchsorted(cdf, s.D.target(tot), side="right") - 1); s.D.code(int(cdf[x]), int(cdf[x + 1]), tot)
        else:
            s.E.code(int(cdf[x]), int(cdf[x + 1]), tot)
        s.bits += math.log2(tot / (int(cdf[x + 1]) - int(cdf[x]))); return x

    def flag(s, f1, x=None):          # P(1) = f1/65536
        return s.sym(np.array([0, 65536 - f1, 65536]), None if x is None else int(x))

    def uni(s, n, x=None):
        return s.sym(np.arange(n + 1), x)


def run(cd, f, rel, truth, speed):
    """truth: the encoder's event list; None when decoding. Returns (page bytes, stats)."""
    tr = truth
    big, cheap = Big(batched=speed), Cheap()
    mapseed = [t for pc in rel for t in ids(name[pc])]
    copy = Copy(mapseed); out = bytearray(); seg = bytearray()
    recent = deque(); acts = Counter(); since = 0; at_big = 0.0; costs = []; fl = dict(l1=0, ln=0, t1=0, tn=0, c1=0, cn=0)

    def rbpb():
        nb = sum(b for b, _ in recent); return sum(x for _, x in recent) / max(nb, 1)

    def note(nb, bits):
        recent.append((nb, bits)); costs.append((len(out), nb, bits))
        while sum(b for b, _ in recent) - recent[0][0] >= W:
            recent.popleft()

    def emit(toks):                    # FORCE: bytes the rules fix; zero bits; the net catches up later
        a = law(1, forced=1); assert a == FORCE; acts[a] += 1
        for t in toks:
            out.extend(TB[t]); cheap.update(t); copy.update(t)
        big.feed(list(toks)); note(sum(len(TB[t]) for t in toks), 0.0)

    std = cd.flag(65536 - HF, None if tr is None else int(f is None))   # 1 = non-standard header
    std = not std
    if std:
        for b in head_pieces(f):
            emit(ids(b))
    while True:
        # ---- jar slot? (the decoded segment ends at '[[' or '{{') ----
        mt = OPEN.search(bytes(seg))
        if mt:
            assert mt.end() == len(seg); key = "l" if mt.group(0) == b"[[" else "t"; seg = bytearray()
            js = int((key == "l" and 0 < len(rel) <= K) or (key == "t" and len(TN) <= K))
            a = law(1, jarsure=js)
            if a == JAR:
                acts[a] += 1; ev = tr.slot() if tr else None; b0 = cd.bits
                hit = cd.flag(flag_counts(fl[key + "1"], fl[key + "n"]), None if ev is None else int(ev[0])); fl[key + "n"] += 1; fl[key + "1"] += hit
                if hit:
                    if key == "l":
                        j = cd.uni(len(rel), None if ev is None else ev[1]); nm = name[rel[j]]
                    else:
                        j = cd.sym(TCUM, None if ev is None else ev[1]); nm = TN[j]
                    note(0, cd.bits - b0); emit(ids(nm)); continue
                note(0, cd.bits - b0)
        # ---- one dreaming step ----
        cdf_c, top = cheap.dist(); pred = copy.predict()
        kb = len(out) / 1024; over = int(big.calls > B * kb + 4); r_ = rbpb()
        hard = int(r_ > H and sum(b for b, _ in recent) >= W // 2); drift = int(since >= R and r_ > at_big)
        a = law(1, copylong=copy.long(), easy=int(top >= TAU), hard=hard, over=over, drift=drift)
        if not speed:
            a = BIG
        acts[a] += 1; t = tr.tok() if tr else None; b0 = cd.bits
        if a == BIG:
            t = cd.sym(big.cdf(), t); since = 0
        elif a == COPY:
            h = cd.flag(flag_counts(fl["c1"], fl["cn"]), None if t is None else int(t == pred)); fl["cn"] += 1; fl["c1"] += h
            t = pred if h else cd.sym(cdf_c, t); since += 1
        else:
            t = cd.sym(cdf_c, t); since += 1
        nb = len(TB[t]); out.extend(TB[t]); seg.extend(TB[t]); note(nb, cd.bits - b0)
        if a == BIG:
            at_big = rbpb()
        if t == EOS:
            break
        cheap.update(t); copy.update(t); big.feed([t])
    return bytes(out), dict(acts={k: acts[k] for k in sorted(acts)}, calls=big.calls, bits=cd.bits, costs=costs)


def events(t, f, rel):
    """the encoder's truth, in the order run() asks for it (same segmentation as roundtrip2)"""
    ev = []
    body = t[len(b"".join(head_pieces(f))):] if f else t
    pos = 0
    for mt in OPEN.finditer(body):
        if mt.start() < pos:
            continue
        ev += [("tok", x) for x in ids(body[pos:mt.end()])]; pos = mt.end()
        if mt.group(0) == b"[[":
            tg = TARGET.match(body, pos).group(0)
            try:
                pc = titles.get(tg.decode("utf-8"))
            except UnicodeDecodeError:
                pc = None
            hit = bool(tg) and pc is not None and pc in rel; ev.append(("slot", "l", hit, rel.index(pc) if hit else None))
        else:
            tg = TNAME.match(body, pos); tg = tg.group(0) if tg else b""; hit = tg in TIX
            ev.append(("slot", "t", hit, TIX[tg] if hit else None))
        if hit:
            pos += len(tg)
    ev += [("tok", x) for x in ids(body[pos:])] + [("tok", EOS)]
    return ev


class Truth:
    """the encoder's values: slot() is asked only when the law takes JAR at a slot; tok() skips slots the law did not take"""
    def __init__(s, ev):
        s.ev = ev; s.i = 0

    def slot(s):
        e = s.ev[s.i]; assert e[0] == "slot"; s.i += 1; return (e[2], e[3])

    def tok(s):
        while s.ev[s.i][0] == "slot":
            s.i += 1
        e = s.ev[s.i]; s.i += 1; return e[1]


def encode_page(t, f, rel, speed):
    cd = Coder(); t0 = time.time(); back, stt = run(cd, f, rel, Truth(events(t, f, rel)), speed); dt = time.time() - t0
    assert back == t, "encoder reconstruction differs"
    return cd.E.done(), stt, dt


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "tables":
        build_tables(); print("tables written")
    elif cmd == "encode":
        tag, seed, n, maxt = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); D = f"{OUT}/{tag}"; os.makedirs(D, exist_ok=True)
        pick = np.random.default_rng(seed).choice(np.arange(20001, P), 4000, replace=False); res = []; logf = f"{D}/encode.jsonl"
        done = {json.loads(l)["piece"] for l in open(logf)} if os.path.exists(logf) else set()
        for i in pick:
            i = int(i); t = m[st[i]:en[i]]
            try:
                nt = len(ids(t))
            except UnicodeDecodeError:
                continue
            if nt > maxt:
                continue
            if i not in done:
                f, rel = side_info(t)
                r = dict(piece=i, bytes=len(t), tokens=nt)
                for mode in ("base", "speed"):
                    data, sx, dt = encode_page(t, f, rel, mode == "speed")
                    if mode == "speed":
                        open(f"{D}/{i}.bin", "wb").write(data)
                    r[mode] = dict(stream=len(data), calls=sx["calls"], acts=sx["acts"], secs=round(dt, 2))
                    json.dump(sx["costs"], open(f"{D}/{i}.{mode}.costs.json", "w"))
                r["sha"] = hashlib.sha256(t).hexdigest(); print(json.dumps(r), flush=True); open(logf, "a").write(json.dumps(r) + "\n"); done.add(i)
            if len(done) >= n:
                break
    elif cmd == "decode":
        tag = sys.argv[2]; D = f"{OUT}/{tag}"; outf = f"{D}/decode.jsonl"
        done = {json.loads(l)["piece"] for l in open(outf)} if os.path.exists(outf) else set()
        for l in open(f"{D}/encode.jsonl"):
            r = json.loads(l); i = r["piece"]
            if i in done:
                continue
            t = m[st[i]:en[i]]; f, rel = side_info(t); data = open(f"{D}/{i}.bin", "rb").read(); t0 = time.time()
            try:
                back, sx = run(Coder(data), f, rel, None, True); ok = hashlib.sha256(back).hexdigest() == r["sha"]
            except Exception as e:
                ok = False; sx = dict(calls=-1)
            x = dict(piece=i, exact=ok, secs=round(time.time() - t0, 2), calls=sx["calls"]); print(json.dumps(x), flush=True)
            open(outf, "a").write(json.dumps(x) + "\n")
