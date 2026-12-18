"""GPU lossless round trip of the full design on the toughest sample (results/tough_pages.json), share k of n.
Encode each page to bytes, decode it back with only the jar's side tables, compare bit for bit. A crash counts as a failure.
DEVICE=cuda MODEL=Qwen/Qwen2.5-7B E9=... python3 gpu/rt_gpu.py <k> <n>   -> $OUT/roundtrip.jsonl (resumable)"""
import json, os, re, sys, time, traceback
sys.path.insert(0, __file__.rsplit("/gpu/", 1)[0]); os.chdir(__file__.rsplit("/gpu/", 1)[0])
from roundtrip2 import encode, decode, side_info, m, st, en, HJ, TJ, tok
from roundtrip import M

k, n = int(sys.argv[1]), int(sys.argv[2]); OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True)
pages = json.load(open("results/tough_pages.json"))[k::n]; f_out = f"{OUT}/roundtrip.jsonl"
done = {json.loads(l)["piece"] for l in open(f_out)} if os.path.exists(f_out) else set()
for p in pages:
    i = p["piece"]
    if i in done:
        continue
    t = m[st[i]:en[i]]; r = dict(piece=i, kind=p["kind"], bytes=len(t), model=M)
    try:
        r["tokens"] = len(tok(t.decode("utf-8"))["input_ids"])
        f, rel = side_info(t); t0 = time.time(); data = encode(t, f, rel); t1 = time.time(); back = decode(data, f, rel); t2 = time.time()
        side = (HJ["bits_per_page"] if f else 0) + 8 * TJ["table_bytes"] / TJ["pages"]
        r.update(stream_bytes=len(data), side_bits=round(side, 1), bpb=round((8 * len(data) + side) / len(t), 3), exact=back == t,
                 header_rule=bool(f), templates=len(re.findall(rb"\{\{", t)), links=len(rel), encode_s=round(t1 - t0, 1), decode_s=round(t2 - t1, 1))
    except Exception:
        r.update(exact=False, error=traceback.format_exc()[-400:])
    print(json.dumps(r), flush=True)
    with open(f_out, "a") as fh:
        fh.write(json.dumps(r) + "\n")
