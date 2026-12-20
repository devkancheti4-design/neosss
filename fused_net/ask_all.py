"""Build ALL of enwik9's information by asking the file, no page text decoded.  For every page k, ask(k) answers from the
76 MB design's map (titles, relations, page lengths: map76) and the jar's header columns (page id, revision id, timestamp,
contributor), then each answer is checked byte for byte against enwik9 itself.
  python3 ask_all.py <res> <side>      (res/side = hutter_jar 'jar e' over enwik9; res is used ONLY to read which pages
                                        have a standard header: one flag per page, 30 KB, which the real file would carry)"""
import json, os, re, sys, time
import numpy as np
from map76 import Map76
from pages import load, LINK, TARGET

H = re.compile(rb"  <page>\n    <title>([^\n<]*)</title>\n    <id>(\d+)</id>\n    <revision>\n      <id>(\d+)</id>\n      <timestamp>([^\n<]*)</timestamp>\n      <contributor>\n(.*?)      </contributor>\n", re.S)


def getv(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 127) << s
        if c < 128:
            return v, i
        s += 7


def columns(side, n_std):
    """the jar's header columns, in page order (same format jar.c writes)"""
    cn, i = getv(side, 0); C = side[i:i + cn]; j = 0; prev = 0; rows = []
    for _ in range(n_std):
        z, j = getv(C, j); dd = (z >> 1) ^ -(z & 1); pid = prev + dd; prev = pid
        dl, j = getv(C, j); rl, j = getv(C, j); rv, j = getv(C, j)
        e = C.index(0, j); ts = C[j:e]; j = e + 1; e = C.index(0, j); co = C[j:e]; j = e + 1
        rows.append((str(pid).zfill(dl).encode(), str(rv).zfill(rl).encode(), ts, co))
    return rows


def std_flags(res):
    """page k has a standard header iff its residual starts with the 0x03 marker"""
    marks = sorted([(m.start(), 1) for m in re.finditer(rb"\x03", res)] + [(m.start() + 1, 0) for m in re.finditer(rb"\n  <page>\n", res)])
    return [f for _, f in marks]


if __name__ == "__main__":
    res = open(sys.argv[1], "rb").read(); side = open(sys.argv[2], "rb").read()
    t0 = time.time(); mp = Map76(); flags = std_flags(res); del res
    rows = columns(side, sum(flags)); t_open = time.time() - t0
    m, st, en, titles = load(); N = len(mp.titles)
    raw = np.frombuffer(mp.rel_raw, "<u4"); roff = np.zeros(N, np.int64); rlen = np.zeros(N, np.int64); i = 0
    for k in range(N):
        n = int(raw[i]); roff[k] = i + 1; rlen[k] = n; i += 1 + n
    assert len(flags) == N - 1, (len(flags), N)
    ok = dict(title=0, length=0, page_id=0, rev_id=0, timestamp=0, contributor=0, links_equal=0, links_checked=0)
    info_bytes = 0; nstd = 0; r = 0; t_ask = 0.0; diff_examples = []
    for k in range(1, N):
        page = m[st[k]:en[k]]
        a0 = time.perf_counter()
        ans = dict(title=mp.titles[k].encode(), length=int(mp.plen[k]), links={int(x) for x in raw[roff[k]:roff[k] + rlen[k]]})
        if flags[k - 1]:
            ans["page_id"], ans["rev_id"], ans["timestamp"], ans["contributor"] = rows[r]; r += 1
        t_ask += time.perf_counter() - a0
        ok["length"] += ans["length"] == len(page)
        h = H.match(page)
        if h:
            ok["title"] += ans["title"] == h.group(1)
            if flags[k - 1]:
                nstd += 1
                for f, g in (("page_id", 2), ("rev_id", 3), ("timestamp", 4), ("contributor", 5)):
                    ok[f] += ans[f] == h.group(g)
                info_bytes += sum(len(h.group(g)) for g in range(1, 6))
        truth = set()
        for mt in LINK.finditer(page):
            tg = TARGET.match(page, mt.end()).group(0)
            try:
                pc = titles.get(tg.decode("utf-8"))
            except UnicodeDecodeError:
                pc = None
            if pc is not None:
                truth.add(pc)
        ok["links_checked"] += 1; same = truth == ans["links"]; ok["links_equal"] += same
        if not same and len(diff_examples) < 5:
            diff_examples.append(dict(page=mp.titles[k], only_text=len(truth - ans["links"]), only_map=len(ans["links"] - truth)))
        info_bytes += sum(len(mp.titles[x].encode()) for x in ans["links"])
    out = dict(pages=N - 1, std_headers=nstd, open_s=round(t_open, 2), ask_us_per_page=round(1e6 * t_ask / (N - 1), 2), correct=ok,
               info_bytes_rebuilt=info_bytes, link_diff_examples=diff_examples)
    json.dump(out, open("results/map76/ask_all.json", "w"), indent=1); print(json.dumps(out, indent=1))
