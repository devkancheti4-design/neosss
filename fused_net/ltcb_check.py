"""Cheap LTCB check of the user's design (structured hallucination): a learning predictor codes the text, the jar
rebuilds the structure exactly (page headers, link targets, template names). Everything is counted (LTCB rules):
no free tables, no free relations - the slice must carry all it uses.

  predictor : cmix v21 (learns online over the slice; the family the 88 MB LTCB entries are built on)
  A = cmix(slice)
  B = cmix(residual) + xz(header columns) + jar choice bits (ideal adaptive code)
  residual  = slice titles first, then each page with
              - standard header -> \x03 + comment/minor bytes (layout rule, title from titles list, ids/time/user in columns)
              - '[[' target that is exactly a slice title -> '[[\x01' (jar: index into the titles list)
              - '{{' template name seen before in the slice -> '{{\x02' (jar: index into names seen so far)
  saving = 1 - B/A. Prediction (PREDICTIONS.md): small, because cmix already learns these repeats.
python3 ltcb_check.py build   -> writes results/ltcb/{slice,residual}.bin, side.json, verifies the inverse byte-exact"""
import json, lzma, math, os, re, sys

E9 = "/Users/kanchetidevieswar/map_qa_test/enwik9"; CUT = 9997127; OUT = "results/ltcb"
H = re.compile(rb'  <page>\n    <title>([^<]*)</title>\n    <id>(\d+)</id>\n    <revision>\n      <id>(\d+)</id>\n'
               rb'      <timestamp>([^<]*)</timestamp>\n      <contributor>\n(.*?)      </contributor>\n(.*?)(      <text xml:space="preserve">)', re.S)
TAG = b'      <text xml:space="preserve">'
SCAN = re.compile(rb"\[\[|\{\{"); TARGET = re.compile(rb"[^\[\]|#\n{}<>]*"); TNAME = re.compile(rb"[^|}\n]+")
A_ = 0.05


def pages(s):
    st = [m.start() for m in re.finditer(rb"  <page>\n", s)]
    return s[:st[0]], [s[a:b] for a, b in zip(st, st[1:] + [len(s)])]


def body_enc(b, tix, seen, links, tpls):
    out, pos = [], 0
    for m in SCAN.finditer(b):
        if m.start() < pos:
            continue
        e = m.end(); out.append(b[pos:e]); pos = e
        if m.group() == b"[[":
            t = TARGET.match(b, e).group()
            if t and t in tix:
                out.append(b"\x01"); links.append(tix[t]); pos = e + len(t)
        else:
            n = TNAME.match(b, e)
            if n:
                n = n.group()
                if n in seen:
                    out.append(b"\x02"); tpls.append(seen.index(n)); pos = e + len(n)
                else:
                    seen.append(n)
    out.append(b[pos:]); return b"".join(out)


def body_dec(r, titles, seen, links, tpls):
    out, pos, li, ti = bytearray(), 0, 0, 0
    for m in SCAN.finditer(r):
        if m.start() < pos:
            continue
        e = m.end(); out += r[pos:e]; pos = e
        nxt = r[e:e + 1]
        if m.group() == b"[[" and nxt == b"\x01":
            out += titles[links[li]]; li += 1; pos = e + 1
        elif m.group() == b"{{":
            if nxt == b"\x02":
                out += seen[tpls[ti]]; ti += 1; pos = e + 1
            else:
                n = TNAME.match(r, e)
                if n:
                    seen.append(n.group())
    out += r[pos:]; return bytes(out), li, ti


def build(full):
    os.makedirs(OUT, exist_ok=True)
    s = open(E9, "rb").read(CUT); head, pg = pages(s)
    hm = [H.match(p) for p in pg]; titles = [m.group(1) for m in hm if m]
    if full:  # full-file case: every enwik9 title is in the file anyway (moved out of the headers), so any link to one is eligible
        from pages import load
        _, _, _, td = load(); LT = [None] * (max(td.values()) + 1)
        for t, i in td.items():
            LT[i] = t.encode("utf-8")
    else:
        LT = titles
    tix = {}
    for i, t in enumerate(LT):
        if t is not None:
            tix.setdefault(t, i)
    cols = {"page_id": [], "rev_id": [], "timestamp": [], "contributor": []}; prev = 0
    res, links, tpls, seen = [b"\n".join(titles) + b"\n\x00\n", head], [], [], []
    for p, m in zip(pg, hm):
        if m:
            pid = int(m.group(2)); cols["page_id"].append(str(pid - prev).encode()); prev = pid
            cols["rev_id"].append(m.group(3)); cols["timestamp"].append(m.group(4)); cols["contributor"].append(m.group(5).replace(b"\n", b"\x1e"))
            res.append(b"\x03" + m.group(6) + TAG + body_enc(p[m.end():], tix, seen, links, tpls))
        else:
            res.append(body_enc(p, tix, seen, links, tpls))
    R = b"".join(res)
    colbytes = {k: len(lzma.compress(b"\n".join(v), preset=9 | lzma.PRESET_EXTREME)) for k, v in cols.items()}
    def bits(seq, K):
        c, n, tot = {}, 0, 0.0
        for x in seq:
            k = K if K else len(set(seq))
            tot -= math.log2((c.get(x, 0) + A_) / (n + A_ * max(k, 1))); c[x] = c.get(x, 0) + 1; n += 1
        return tot
    lb = bits(links, len(tix)); tb = 0.0; c, n = {}, 0
    for i, x in enumerate(tpls):  # names seen so far: K grows; bound by final list size (decoder knows it at that point)
        tb -= math.log2((c.get(x, 0) + A_) / (n + A_ * len(seen))); c[x] = c.get(x, 0) + 1; n += 1
    # verify inverse
    tl, rest = R.split(b"\n\x00\n", 1); T2 = tl.split(b"\n"); assert T2 == titles
    rest = rest[len(head):]; chunks = rest.split(b"\x03"); out = [head]; li = ti = 0; seen2 = []; ci = 0
    out_pages = []
    # first chunk: pages before any standard header (non-standard ones)
    def dec(b):
        nonlocal li, ti
        d, a, t = body_dec(b, LT if full else T2, seen2, links[li:], tpls[ti:]); li += a; ti += t; return d
    out.append(dec(chunks[0]))
    for ch in chunks[1:]:
        k = ch.index(TAG); g6 = ch[:k]; body = ch[k + len(TAG):]
        pid = prev_dec[0] = prev_dec[0] + int(cols["page_id"][ci]);
        hdr = (b"  <page>\n    <title>" + T2[ci_title[0]] + b"</title>\n    <id>" + str(pid).encode() + b"</id>\n    <revision>\n      <id>" +
               cols["rev_id"][ci] + b"</id>\n      <timestamp>" + cols["timestamp"][ci] + b"</timestamp>\n      <contributor>\n" +
               cols["contributor"][ci].replace(b"\x1e", b"\n") + b"      </contributor>\n" + g6 + TAG)
        ci += 1; ci_title[0] += 1; out.append(hdr + dec(body))
    back = b"".join(out); ok = back == s
    r = dict(slice_bytes=len(s), pages=len(pg), standard_headers=len(titles), residual_bytes=len(R), columns_xz=colbytes,
             link_jar=len(links), link_bits=round(lb), template_jar=len(tpls), template_bits=round(tb), names_seen=len(seen),
             side_bytes=math.ceil((lb + tb) / 8) + sum(colbytes.values()), inverse_exact=ok,
             links_total=len(re.findall(rb"\[\[", s)), templates_total=len(re.findall(rb"\{\{", s)))
    sfx = "_full" if full else ""
    open(f"{OUT}/slice.bin", "wb").write(s); open(f"{OUT}/residual{sfx}.bin", "wb").write(R)
    r["variant"] = "full" if full else "strict"
    json.dump(r, open(f"{OUT}/side{sfx}.json", "w"), indent=1); print(json.dumps(r, indent=1))


prev_dec = [0]; ci_title = [0]
if __name__ == "__main__":
    build(len(sys.argv) > 1 and sys.argv[1] == "full")
