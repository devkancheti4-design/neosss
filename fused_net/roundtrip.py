"""A real lossless round trip, net + jar, on pages from the sample: encode to bytes, decode back, compare bit for bit.
CPU, float32, one token at a time with the same code path both ways (so both sides compute identical probabilities).
python3 roundtrip.py <pages> <max tokens per page>"""
import json
import math
import os
import sys
import time

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from pages import LINK, load, segments

torch.set_num_threads(4); SEED = 300
DEV = os.environ.get("DEVICE", "cpu")
if DEV == "cuda":  # same one-token path both ways + deterministic kernels, so encoder and decoder see identical probabilities
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8"); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False; torch.backends.cudnn.allow_tf32 = False
m, st, en, titles = load(); P = len(st); name = {v: k.encode() for k, v in titles.items()}
M = os.environ.get("MODEL", "Qwen/Qwen2.5-Coder-0.5B"); tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
EXACT = os.environ.get("EXACT") == "1"  # device-independent integer-exact net (exactnet.py)
if EXACT:
    from huggingface_hub import snapshot_download
    MDIR = snapshot_download(M, local_files_only=True); lm = None; V = json.load(open(f"{MDIR}/config.json"))["vocab_size"]
else:
    lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.bfloat16 if DEV == "cuda" else torch.float32).to(DEV).eval()
    V = lm.config.vocab_size
NL, EOS = tok("\n")["input_ids"][0], tok.eos_token_id
TOT = 1 << 30
JAR_BITS = math.log2(P)

BITS = 62; FULL = (1 << BITS) - 1; HALF = 1 << (BITS - 1); QTR = 1 << (BITS - 2)


class Enc:
    def __init__(s):
        s.lo, s.hi, s.pend, s.out = 0, FULL, 0, []

    def put(s, b):
        s.out.append(b); s.out += [1 - b] * s.pend; s.pend = 0

    def code(s, c0, c1, tot):
        r = s.hi - s.lo + 1; s.hi = s.lo + r * c1 // tot - 1; s.lo = s.lo + r * c0 // tot
        while True:
            if s.hi < HALF:
                s.put(0)
            elif s.lo >= HALF:
                s.put(1); s.lo -= HALF; s.hi -= HALF
            elif s.lo >= QTR and s.hi < 3 * QTR:
                s.pend += 1; s.lo -= QTR; s.hi -= QTR
            else:
                break
            s.lo, s.hi = 2 * s.lo, 2 * s.hi + 1

    def done(s):
        s.pend += 1; s.put(0 if s.lo < QTR else 1)
        b = s.out + [0] * (-len(s.out) % 8)
        return bytes(int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8))


class Dec:
    def __init__(s, data):
        s.bits = [int(c) for byte in data for c in f"{byte:08b}"]; s.i = 0; s.lo, s.hi = 0, FULL; s.v = 0
        for _ in range(BITS):
            s.v = 2 * s.v + s.bit()

    def bit(s):
        b = s.bits[s.i] if s.i < len(s.bits) else 0; s.i += 1; return b

    def target(s, tot):
        r = s.hi - s.lo + 1; return ((s.v - s.lo + 1) * tot - 1) // r

    def code(s, c0, c1, tot):
        r = s.hi - s.lo + 1; s.hi = s.lo + r * c1 // tot - 1; s.lo = s.lo + r * c0 // tot
        while True:
            if s.hi < HALF:
                pass
            elif s.lo >= HALF:
                s.lo -= HALF; s.hi -= HALF; s.v -= HALF
            elif s.lo >= QTR and s.hi < 3 * QTR:
                s.lo -= QTR; s.hi -= QTR; s.v -= QTR
            else:
                break
            s.lo, s.hi, s.v = 2 * s.lo, 2 * s.hi + 1, 2 * s.v + s.bit()


class Net:
    """The small net, one token at a time; cdf() turns its next-token probabilities into integer counts (deterministic)."""
    def __init__(s):
        s.past = None; s.step(NL)

    def step(s, t):
        with torch.no_grad():
            o = lm(input_ids=torch.tensor([[t]], device=DEV), past_key_values=s.past, use_cache=True)
        s.past = o.past_key_values; s.logits = o.logits[0, -1]

    def cdf(s):
        p = torch.softmax(s.logits.double(), -1).cpu().numpy()
        f = np.floor(p * (TOT - V)).astype(np.int64) + 1
        return np.concatenate([[0], np.cumsum(f)])

if EXACT:
    import exactnet
    exactnet.Net.M = exactnet.ExactQwen16(os.environ['EXACT16']) if os.environ.get('EXACT16') else exactnet.ExactQwen(MDIR); Net = exactnet.Net


def flag_counts(n1, n):
    f1 = min(max(int(round(65536 * (n1 + .5) / (n + 1))), 1), 65535); return f1


def rel_list(text):
    """the jar's exact link memory for this page: its sorted list of linked pages (the fused file's relations section)"""
    return sorted({pc for _, kd, pc in segments(text, titles) if kd == "target"})


def encode(text, rel):
    E, net, n1, n = Enc(), Net(), 0, 0
    segs = segments(text, titles); K = len(rel); jb = math.log2(max(K, 1))
    for k, (b, kind, piece) in enumerate(segs):
        if kind == "target":
            continue
        ids = tok(b.decode("utf-8"))["input_ids"] if b else []
        for t in ids:
            c = net.cdf(); E.code(int(c[t]), int(c[t + 1]), int(c[-1])); net.step(t)
        if kind == "open":
            nxt = segs[k + 1] if k + 1 < len(segs) and segs[k + 1][1] == "target" else None
            use = False; tids = []
            if nxt:
                tids = tok(nxt[0].decode("utf-8"))["input_ids"]; cs = []; cost = 0.0
                saved = (net.past, net.logits)
                for t in tids:
                    c = net.cdf(); cs.append(c); cost += math.log2(c[-1] / (c[t + 1] - c[t])); net.step(t)
                use = cost > jb
            f1 = flag_counts(n1, n)
            E.code(0, 65536 - f1, 65536) if not use else E.code(65536 - f1, 65536, 65536); n += 1; n1 += use
            if nxt and use:
                j = rel.index(nxt[2]); E.code(j, j + 1, K)
            elif nxt:
                for c, t in zip(cs, tids):
                    E.code(int(c[t]), int(c[t + 1]), int(c[-1]))
    c = net.cdf(); E.code(int(c[EOS]), int(c[EOS + 1]), int(c[-1]))
    return E.done()


def decode(data, rel):
    D, net, n1, n = Dec(data), Net(), 0, 0; out = pre = b""; seen = 0; toks = []; k0 = 0
    while True:
        c = net.cdf(); t = int(np.searchsorted(c, D.target(int(c[-1])), side="right") - 1)
        D.code(int(c[t]), int(c[t + 1]), int(c[-1]))
        if t == EOS:
            return out
        toks.append(t); out = pre + tok.decode(toks[k0:]).encode("utf-8", "surrogatepass")
        net.step(t)
        ms = [x.end() for x in LINK.finditer(out)]
        if len(ms) > seen:
            seen = len(ms); assert ms[-1] == len(out)
            f1 = flag_counts(n1, n); x = D.target(65536)
            use = x >= 65536 - f1; D.code(*((65536 - f1, 65536) if use else (0, 65536 - f1)), 65536); n += 1; n1 += use
            if use:
                j = D.target(len(rel)); D.code(j, j + 1, len(rel)); piece = rel[j]
                for t in tok(name[piece].decode("utf-8"))["input_ids"]:
                    net.step(t)
                out += name[piece]; pre = out; k0 = len(toks); seen = len([1 for _ in LINK.finditer(out)])


if __name__ == "__main__":
    N, MAXT = int(sys.argv[1]), int(sys.argv[2])
    pick = np.sort(np.random.default_rng(SEED).choice(np.arange(1, P), 2000, replace=False))
    res = []
    for i in pick:
        text = m[st[i]:en[i]]
        if len(tok(text.decode("utf-8"))["input_ids"]) > MAXT:
            continue
        rel = rel_list(text); t0 = time.time(); data = encode(text, rel); t1 = time.time(); back = decode(data, rel); t2 = time.time()
        r = dict(piece=int(i), bytes=len(text), coded=len(data), bpb=8 * len(data) / len(text), links_on_list=len(rel), exact=back == text,
                 encode_s=round(t1 - t0, 1), decode_s=round(t2 - t1, 1)); res.append(r); print(json.dumps(r), flush=True)
        if len(res) == N:
            break
    tot = sum(r["bytes"] for r in res)
    print(f"{sum(r['exact'] for r in res)}/{len(res)} bit-exact; {8*sum(r['coded'] for r in res)/tot:.3f} bits per byte on {tot} bytes; "
          f"decode {np.mean([r['decode_s'] for r in res]):.1f}s per page")
    json.dump(res, open("results/roundtrip.json", "w"), indent=1)
