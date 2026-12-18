"""Real lossless round trip of the FULL design: small net + jar links + jar header rules + jar template names.
Encode each page to bytes, decode it back with only the jar's side tables, compare bit for bit.
python3 roundtrip2.py <pages> <max tokens>"""
import json, math, re, sys, time
import numpy as np, torch
import header_jar
from pages import load, segments, TARGET
from roundtrip import Enc, Dec, Net, tok, lm, NL, EOS, m, st, en, titles, P, flag_counts

MARK = b'      <text xml:space="preserve">'
OPEN = re.compile(rb"\[\[|\{\{"); TNAME = re.compile(rb"[^|}\n]+")
HJ = json.load(open("results/header_cols.json")); HF = int(65536 * HJ["standard"] / HJ["pages"])
TJ = json.load(open("results/template_names.json")); TN = [n.encode() for n in TJ["names"]]; TIX = {n: i for i, n in enumerate(TN)}
TCUM = np.concatenate([[0], np.cumsum(TJ["counts"])]); TTOT = int(TCUM[-1])
name = {v: k.encode() for k, v in titles.items()}


def head_pieces(f):
    """the jar's exact header rule: fixed layout + the page's fields (title, page id, revision id, timestamp, contributor)"""
    return [b"  <page>\n    <title>", f["title"], b"</title>\n    <id>", f["pid"], b"</id>\n    <revision>\n      <id>", f["rid"],
            b"</id>\n      <timestamp>", f["ts"], b"</timestamp>\n      <contributor>\n", f["contrib"], b"      </contributor>\n"]


def side_info(t):
    """what the fused file + jar tables hold for this page (not coded in the stream; charged separately at their real size)"""
    mt = header_jar.H.match(t); rel = sorted({pc for _, kd, pc in segments(t, titles) if kd == "target"})
    f = dict(zip(("title", "pid", "rid", "ts", "contrib"), (mt.group(i) for i in range(1, 6)))) if mt else None
    return f, rel


def feed(net, b):
    for t in (tok(b.decode("utf-8"))["input_ids"] if b else []):
        net.step(t)


def code_text(E, net, b):
    for t in (tok(b.decode("utf-8"))["input_ids"] if b else []):
        c = net.cdf(); E.code(int(c[t]), int(c[t + 1]), int(c[-1])); net.step(t)


def encode(t, f, rel):
    E, net = Enc(), Net(); st_ = dict(l1=0, ln=0, t1=0, tn=0)
    if f:
        E.code(0, HF, 65536); hp = head_pieces(f); pre = b"".join(hp); assert t.startswith(pre)
        for b in hp:
            feed(net, b)
        k = t.index(MARK, len(pre)) + len(MARK); code_text(E, net, t[len(pre):k]); body = t[k:]
    else:
        E.code(HF, 65536, 65536); body = t
    pos = 0
    for mt in OPEN.finditer(body):
        if mt.start() < pos:
            continue
        code_text(E, net, body[pos:mt.end()]); pos = mt.end()
        if mt.group(0) == b"[[":
            tg = TARGET.match(body, pos).group(0)
            try:
                pc = titles.get(tg.decode("utf-8"))
            except UnicodeDecodeError:
                pc = None
            cand = pc is not None and bool(tg); jb = math.log2(max(len(rel), 1)); key = "l"
        else:
            tg = TNAME.match(body, pos); tg = tg.group(0) if tg else b""
            cand = tg in TIX; jb = -math.log2(TJ["counts"][TIX[tg]] / TTOT) if cand else 0; key = "t"
        use = False; tids = []
        if cand:
            tids = tok(tg.decode("utf-8"))["input_ids"]; cs = []; cost = 0.0
            for x in tids:
                c = net.cdf(); cs.append(c); cost += math.log2(c[-1] / (c[x + 1] - c[x])); net.step(x)
            use = cost > jb
        f1 = flag_counts(st_[key + "1"], st_[key + "n"])
        E.code(*((65536 - f1, 65536) if use else (0, 65536 - f1)), 65536); st_[key + "n"] += 1; st_[key + "1"] += use
        if cand and use:
            if key == "l":
                j = rel.index(pc); E.code(j, j + 1, len(rel))
            else:
                j = TIX[tg]; E.code(int(TCUM[j]), int(TCUM[j + 1]), TTOT)
        elif cand:
            for c, x in zip(cs, tids):
                E.code(int(c[x]), int(c[x + 1]), int(c[-1]))
        if cand:
            pos += len(tg)
    code_text(E, net, body[pos:]); c = net.cdf(); E.code(int(c[EOS]), int(c[EOS + 1]), int(c[-1]))
    return E.done()


class Out:
    def __init__(s):
        s.done = b""; s.toks = []

    def add_tok(s, t):
        s.toks.append(t)

    def text(s):
        return s.done + tok.decode(s.toks).encode("utf-8", "surrogatepass")

    def add_bytes(s, b):
        s.done = s.text() + b; s.toks = []


def next_tok(D, net):
    c = net.cdf(); t = int(np.searchsorted(c, D.target(int(c[-1])), side="right") - 1); D.code(int(c[t]), int(c[t + 1]), int(c[-1])); return t


def decode(data, f, rel):
    D, net = Dec(data), Net(); st_ = dict(l1=0, ln=0, t1=0, tn=0); head = b""
    std = D.target(65536) < HF; D.code(*((0, HF) if std else (HF, 65536)), 65536)
    if std:
        head = b"".join(head_pieces(f))
        for b in head_pieces(f):
            feed(net, b)
        o = Out()
        while not o.text().endswith(MARK):
            t = next_tok(D, net); o.add_tok(t); net.step(t)
        head += o.text()
    o = Out(); seen = 0
    while True:
        t = next_tok(D, net)
        if t == EOS:
            return head + o.text()
        o.add_tok(t); net.step(t); body = o.text()
        ms = [x for x in OPEN.finditer(body)]
        if len(ms) > seen and ms[-1].end() == len(body):
            seen = len(ms); key = "l" if ms[-1].group(0) == b"[[" else "t"
            f1 = flag_counts(st_[key + "1"], st_[key + "n"]); use = D.target(65536) >= 65536 - f1
            D.code(*((65536 - f1, 65536) if use else (0, 65536 - f1)), 65536); st_[key + "n"] += 1; st_[key + "1"] += use
            if use:
                if key == "l":
                    j = D.target(len(rel)); D.code(j, j + 1, len(rel)); b = name[rel[j]]
                else:
                    v = D.target(TTOT); j = int(np.searchsorted(TCUM, v, side="right") - 1); D.code(int(TCUM[j]), int(TCUM[j + 1]), TTOT); b = TN[j]
                feed(net, b); o.add_bytes(b); seen = len(list(OPEN.finditer(o.text())))


if __name__ == "__main__":
    N, MAXT = int(sys.argv[1]), int(sys.argv[2])
    pick = np.sort(np.random.default_rng(301).choice(np.arange(1, P), 100, replace=False)); res = []
    for i in pick:
        t = m[st[i]:en[i]]
        if len(tok(t.decode("utf-8"))["input_ids"]) > MAXT:
            continue
        f, rel = side_info(t); t0 = time.time(); data = encode(t, f, rel); t1 = time.time(); back = decode(data, f, rel); t2 = time.time()
        side = (HJ["bits_per_page"] if f else 0) + 8 * TJ["table_bytes"] / TJ["pages"]
        r = dict(piece=int(i), bytes=len(t), stream_bytes=len(data), side_bits=round(side, 1), bpb=round((8 * len(data) + side) / len(t), 3),
                 exact=back == t, header_rule=bool(f), templates=len(re.findall(rb"\{\{", t)), links=len(rel), encode_s=round(t1 - t0, 1), decode_s=round(t2 - t1, 1))
        res.append(r); print(json.dumps(r), flush=True)
        if len(res) == N:
            break
    tb = sum(r["bytes"] for r in res)
    print(f"{sum(r['exact'] for r in res)}/{len(res)} bit-exact; {sum(8*r['stream_bytes']+r['side_bits'] for r in res)/tb:.3f} bits per byte "
          f"on {tb} bytes (stream + jar side tables); decode {np.mean([r['decode_s'] for r in res]):.1f}s per page")
    json.dump(res, open("results/roundtrip2.json", "w"), indent=1)
