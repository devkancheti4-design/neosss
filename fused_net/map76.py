"""The 76 MB file's MAP as its own file, and the question-answering laws run on it (dynamic compression on the 76 MB design).
The 76 MB file = net-coded page streams (69.44 MB, structured hallucination) + this map (titles, relations, page index).
  python3 map76.py build     -> results/map76/enwik9.map76 (zstd-22 sections), checked equal to the fused thin map
  python3 map76.py shim      -> writes results/map76/shim/thin.py: a Thin() that reads ONLY the map76 file for titles and relations;
                                page text comes from PageSource (see below)
PageSource: in the real 76 MB file a page's text is decoded by the frozen net from its stream (byte-exact, verified on round-trip
pages). The full set of page streams was never written (only bits were measured), so here the text is served from enwik9 itself,
which is byte-identical to what the net decoder returns. Every text fetch is counted, so the net-decode cost can be stated."""
import json, os, struct, sys, hashlib
import numpy as np
from compression import zstd

THIN = os.path.expanduser("~/map_qa_test/fused9/thin/fused9_piece.thin")
LL = os.path.expanduser("~/model dev 1/live_learner")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/map76"); os.makedirs(OUT, exist_ok=True)
MAP = os.path.join(OUT, "enwik9.map76")


def build():
    sys.path.insert(0, os.path.join(LL, "thin")); from thin import Thin
    th = Thin(THIN)
    titles = "\n".join(th.titles).encode(); rel = th.rel_raw; lens = th.plen.astype("<u4").tobytes()
    sec = [("titles", zstd.compress(titles, level=22)), ("relations", zstd.compress(rel, level=22)), ("page_lengths", zstd.compress(lens, level=22))]
    head = json.dumps(dict(pieces=len(th.titles), sections=[(s, len(b)) for s, b in sec],
                           sha_titles=hashlib.sha256(titles).hexdigest(), sha_relations=hashlib.sha256(rel).hexdigest())).encode()
    with open(MAP, "wb") as f:
        f.write(struct.pack("<I", len(head)) + head)
        for _, b in sec:
            f.write(b)
    m = Map76(MAP)
    same = m.titles == th.titles and m.rel_raw == th.rel_raw and np.array_equal(m.plen, th.plen)
    r = dict(file=MAP, MB=os.path.getsize(MAP) / 1e6, sections_MB={s: len(b) / 1e6 for s, b in sec}, same_as_fused_map=same,
             note="the real 76 MB file adds one stream offset per page (about 0.4 MB) to find each page's net-coded stream")
    json.dump(r, open(os.path.join(OUT, "build.json"), "w"), indent=1); print(json.dumps(r, indent=1))


class Map76:
    def __init__(s, path=MAP):
        f = open(path, "rb"); (n,) = struct.unpack("<I", f.read(4)); s.h = json.loads(f.read(n)); sec = {}
        for name, ln in s.h["sections"]:
            sec[name] = f.read(ln)
        s.titles = zstd.decompress(sec["titles"]).decode().split("\n")
        s.rel_raw = zstd.decompress(sec["relations"])
        s.plen = np.frombuffer(zstd.decompress(sec["page_lengths"]), "<u4").astype(np.int64)
        s.k = {}
        for i, t in enumerate(s.titles):
            s.k.setdefault(t, i)


SHIM = '''"""Thin() for the 76 MB design: titles and relations from the map76 file ONLY; page text from PageSource (stands in for the
net decoder, byte-identical). Every text fetch is counted in FETCH."""
import sys, numpy as np
sys.path.insert(0, %(fn)r)
from map76 import Map76, MAP
FETCH = dict(pages=0, bytes=0)
_SRC = None


class Thin:
    def __init__(self, path=None):
        global _SRC
        m = Map76(MAP); self.titles, self.rel_raw, self.plen, self.k = m.titles, m.rel_raw, m.plen, m.k
        n = len(self.titles); self.unit_of = np.arange(n); self.inner = np.zeros(n, np.int64)
        if _SRC is None:
            from pages import load
            _SRC = load()

    def unit(self, k):
        m, st, en, _ = _SRC; FETCH["pages"] += 1; FETCH["bytes"] += int(en[k] - st[k]); return m[st[k]:en[k]]

    def page(self, title):
        b = self.unit(self.k[title]); return b, len(b)
'''

if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    elif sys.argv[1] == "shim":
        d = os.path.join(OUT, "shim"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "thin.py"), "w").write(SHIM % dict(fn=os.path.dirname(os.path.abspath(__file__))))
        print("shim written", d)
