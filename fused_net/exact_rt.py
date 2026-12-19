"""Any-device round trip: ENCODE once (writes real compressed files), DECODE in separate processes with different arithmetic, compare.
EXACT=1 python3 exact_rt.py encode            -> results/exact/streams/<piece>.bin + manifest.json
EXACT=1 [VECLIB_MAXIMUM_THREADS=1 | EXACT_SCRAMBLE=1] python3 exact_rt.py decode <label>  -> results/exact/decode_<label>.jsonl"""
import hashlib, json, os, sys, time
os.environ["EXACT"] = "1"
from roundtrip2 import encode, decode, side_info, m, st, en, HJ, TJ, tok

D = "results/exact"; os.makedirs(f"{D}/streams", exist_ok=True)
pages = json.load(open(f"{D}/pages.json"))
if sys.argv[1] == "encode":
    man = {}
    for p in pages:
        i = p["piece"]; t = m[st[i]:en[i]]; f, rel = side_info(t); t0 = time.time(); data = encode(t, f, rel)
        open(f"{D}/streams/{i}.bin", "wb").write(data); side = (HJ["bits_per_page"] if f else 0) + 8 * TJ["table_bytes"] / TJ["pages"]
        man[i] = dict(kind=p["kind"], bytes=len(t), stream_bytes=len(data), bpb=round((8 * len(data) + side) / len(t), 4),
                      sha_page=hashlib.sha256(t).hexdigest(), encode_s=round(time.time() - t0, 1))
        print(i, man[i], flush=True); json.dump(man, open(f"{D}/manifest.json", "w"), indent=1)
else:
    lab = sys.argv[2]; man = json.load(open(os.environ.get("MANIFEST", f"{D}/manifest.json"))); out = f"{D}/decode_{lab}.jsonl"
    done = {json.loads(l)["piece"] for l in open(out)} if os.path.exists(out) else set()
    for i, r in man.items():
        if int(i) in done:
            continue
        i = int(i); t = m[st[i]:en[i]]; f, rel = side_info(t); data = open(f"{D}/streams/{i}.bin", "rb").read(); t0 = time.time()
        try:
            back = decode(data, f, rel); ok = hashlib.sha256(back).hexdigest() == r["sha_page"]
        except Exception as e:
            ok = False
        x = dict(piece=i, exact=ok, decode_s=round(time.time() - t0, 1), env={k: os.environ.get(k) for k in ("VECLIB_MAXIMUM_THREADS", "EXACT_SCRAMBLE", "EXACT_SEED")})
        print(json.dumps(x), flush=True); open(out, "a").write(json.dumps(x) + "\n")
