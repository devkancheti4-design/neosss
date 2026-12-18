"""The user's design on a small slice: small net generates, jar holds relations (links), byte-exact.
Reports bits per byte and where the bits go: page header (XML fields), link names, everything else.
python3 slice.py <pages>"""
import json, math, sys, time
import numpy as np, torch
from compression import zstd
from transformers import AutoModelForCausalLM, AutoTokenizer
from pages import load, segments
import header_jar
HJ = json.load(open("results/header_cols.json")); HBITS = HJ["bits_per_page"]; HRATE = HJ["standard"] / HJ["pages"]
RULES = len(sys.argv) > 2 and sys.argv[2] == "rules"

N = int(sys.argv[1]); SEED = 301
m, st, en, titles = load(); P = len(st)
pick = np.sort(np.random.default_rng(SEED).choice(np.arange(1, P), N, replace=False))
texts = [m[st[i]:en[i]] for i in pick]; raw = sum(map(len, texts))
d = zstd.train_dict([m[st[i]:en[i]] for i in range(1, P, 200)], 1 << 20)
zs = sum(len(zstd.compress(t, level=22, zstd_dict=d)) for t in texts)
M = "Qwen/Qwen2.5-Coder-0.5B"; tok = AutoTokenizer.from_pretrained(M, local_files_only=True)
lm = AutoModelForCausalLM.from_pretrained(M, local_files_only=True, dtype=torch.float16).to("mps").eval()
NL = tok("\n")["input_ids"][0]
B = dict(header_jar=0.0, header=0.0, links_net=0.0, links_jar=0.0, flags=0.0, text=0.0); nbytes = dict(header=0, links=0, text=0); nlinks = jarred = 0
t0 = time.time()
for t in texts:
    h = t.index(b">", t.index(b"<text")) + 1 if b"<text" in t else len(t)
    ids, cat, spans = [NL], [None], []
    hp = header_jar.parts(t) if RULES else None
    if hp:
        h = sum(len(b) for b, _ in hp); B["header_jar"] += HBITS - math.log2(HRATE)
        for b, by_jar in hp:
            x = tok(b.decode("utf-8"))["input_ids"]; ids += x; cat += ["jar" if by_jar else "header"] * len(x)
    else:
        if RULES:
            B["header_jar"] += -math.log2(1 - HRATE)
        x = tok(t[:h].decode("utf-8"))["input_ids"]; ids += x; cat += ["header"] * len(x)
    nbytes["header"] += h
    segs = segments(t[h:], titles); K = len({pc for _, kd, pc in segs if kd == "target"}); jb = math.log2(max(K, 1))
    for b, kind, piece in segs:
        x = tok(b.decode("utf-8"))["input_ids"] if b else []
        if kind == "open":
            spans.append(None)
        if kind == "target":
            spans[-1] = (len(ids), len(ids) + len(x)); nbytes["links"] += len(b)
        else:
            nbytes["text"] += len(b)
        ids += x; cat += ["link" if kind == "target" else "text"] * len(x)
    assert tok.decode(ids[1:]).encode() == t
    bits = np.zeros(len(ids))
    with torch.no_grad():
        for s in range(1, len(ids), 768):
            a = max(0, s - 256); e = min(len(ids), a + 1024); y = torch.tensor(ids[a:e])
            lg = lm(input_ids=y[None].to("mps")).logits[0, :-1].float()
            lp = (lg.gather(-1, y[1:, None].to("mps"))[:, 0] - torch.logsumexp(lg, -1)).cpu().numpy()
            bits[s:e] = -lp[s - a - 1:] / math.log(2); del lg
    torch.mps.empty_cache()
    in_link = np.zeros(len(ids), bool); n1 = n = 0
    for sp in spans:
        use = False
        if sp:
            in_link[sp[0]:sp[1]] = True; c = bits[sp[0]:sp[1]].sum(); use = c > jb; nlinks += 1
            if use:
                B["links_jar"] += jb; jarred += 1
            else:
                B["links_net"] += c
        q = (n1 + .5) / (n + 1); B["flags"] += -math.log2(q if use else 1 - q); n += 1; n1 += use
    cats = np.array(cat[1:]); bb = bits[1:]
    B["header"] += bb[cats == "header"].sum(); B["jar_covered_net_would_have_spent"] = B.get("jar_covered_net_would_have_spent", 0) + bb[cats == "jar"].sum(); B["text"] += bb[cats == "text"].sum()
saved = B.pop("jar_covered_net_would_have_spent", 0.0); tot = sum(B.values()); net_only = tot - B["links_jar"] - B["flags"] + sum(0 for _ in [0])
r = dict(pages=N, bytes=raw, seconds=round(time.time() - t0), zstd_bpb=round(8 * zs / raw, 3), design_bpb=round(tot / raw, 3),
         total_bits=round(tot), zstd_bits=8 * zs, links=nlinks, links_from_jar=jarred,
         where_bits_go={k: f"{v/tot*100:.1f}% of bits" for k, v in B.items()},
         rules=RULES, header_net_bits_replaced_by_jar=round(saved), bits_per_byte_by_part=dict(header=round((B["header"] + B["header_jar"]) / nbytes["header"], 3), links=round((B["links_net"] + B["links_jar"]) / max(nbytes["links"], 1), 3),
                                    text=round(B["text"] / nbytes["text"], 3)),
         bytes_by_part={k: f"{v/raw*100:.1f}%" for k, v in nbytes.items()})
print(json.dumps(r, indent=1)); json.dump(r, open(f"results/slice_{N}{'_rules' if RULES else ''}.json", "w"), indent=1)
