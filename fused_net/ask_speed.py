"""How fast does the 76 MB design answer?  (1) open: read the map76 file and build the relation index; (2) reason: the sealed
hidden-link and inference laws per question, page text already in memory (map + law time only); (3) page decode: the question's
own page decoded by the frozen 0.5B net with the speed law (real arithmetic decode of a real stream), for 5 question pages."""
import json, os, random, sys, time
FN = os.path.dirname(os.path.abspath(__file__))
HL = os.path.expanduser("~/model dev 1/dynamic_compression/3_hidden_link"); INF = os.path.expanduser("~/model dev 1/dynamic_compression/4_inference")
sys.path[:0] = [os.path.join(FN, "results/map76/shim"), os.path.expanduser("~/model dev 1/live_learner/ask_arch"), FN]
import importlib.util
def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m

r = {}
t0 = time.perf_counter(); H = mod("hidden", os.path.join(HL, "hidden.py")); import thin as SH
t1 = time.perf_counter(); M = H.Map(); r["open_s"] = round(time.perf_counter() - t1, 3)
import gen_test as G
T = json.load(open(os.path.join(HL, "test.json")))
for q in T:                                   # warm page text (so step 2 times the map + law only)
    M.text(q["a"]); [M.text(o) for o in q["options"]]
cache = {}
_text = M.text
def text_cached(k):
    if k not in cache:
        cache[k] = _text(k)
    return cache[k]
M.text = text_cached
for q in T:
    M.text(q["a"]); [M.text(o) for o in q["options"]]
lat = []
for q in T:
    t = time.perf_counter(); W = H.words(H.evidence(M, q)); H.act([G.law(w) for w in W]); lat.append(time.perf_counter() - t)
lat.sort(); r["hidden_link_ms"] = dict(median=round(1000 * lat[len(lat) // 2], 3), p95=round(1000 * lat[int(.95 * len(lat))], 3), max=round(1000 * lat[-1], 3))
print(json.dumps(r), flush=True)

# (3) real net decode of question pages (0.5B, speed law, same settings as the 40-page test)
os.environ.update(TAU="0.9", HBPB="1.5", BUDGET="200")
import speed_test as S
rng = random.Random(5); pages = [q["a"] for q in T if 2000 <= len(M.text(q["a"])) <= 12000]; pick = rng.sample(pages, 5); D = []
for k in pick:
    t = S.m[S.st[k]:S.en[k]]; f, rel = S.side_info(t); data, _, _ = S.encode_page(t, f, rel, True)
    a = time.perf_counter(); back, sx = S.run(S.Coder(data), f, rel, None, True); dt = time.perf_counter() - a
    D.append(dict(page=k, KB=round(len(t) / 1024, 1), decode_s=round(dt, 1), exact=back == t)); print(json.dumps(D[-1]), flush=True)
r["page_decode_0.5B"] = D; r["decode_s_per_KB"] = round(sum(d["decode_s"] for d in D) / sum(d["KB"] for d in D), 2)
json.dump(r, open(os.path.join(FN, "results/map76/ask_speed.json"), "w"), indent=1); print(json.dumps({k: v for k, v in r.items() if k != "page_decode_0.5B"}))
