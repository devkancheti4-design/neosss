"""enwik9 cut at every page start (as in the fused engine), titles, and each page's links."""
import mmap
import re

import numpy as np

import os
E9 = os.environ.get("E9", "/Users/kanchetidevieswar/map_qa_test/enwik9")
LINK = re.compile(rb"\[\[")
TARGET = re.compile(rb"[^\[\]|#\n{}<>]*")


def load():
    f = open(E9, "rb"); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    starts = [0] + [x.start() for x in re.finditer(rb"  <page>\n", m)]
    ends = starts[1:] + [len(m)]
    titles = {}
    for i, s in enumerate(starts[1:], 1):
        j = m.find(b"<title>", s, s + 400); k = m.find(b"</title>", j)
        titles.setdefault(m[j + 7:k].decode("utf-8", "replace"), i)
    return m, np.array(starts), np.array(ends), titles


def norm(t):
    t = t.replace("_", " ").strip()
    return t[:1].upper() + t[1:] if t else t


def segments(text, titles):
    """Splits a page after every '[['. Returns [(bytes, kind, piece)], kind: 'text', 'open' (text ending at a '[[', where a
    yes/no is coded: does the jar supply the target?) or 'target' (a target that is exactly a page title: the jar can supply it)."""
    out, pos = [], 0
    for mt in LINK.finditer(text):
        e = mt.end(); out.append((text[pos:e], "open", None))
        tm = TARGET.match(text, e); tgt = tm.group(0); piece = None
        try:
            piece = titles.get(tgt.decode("utf-8"))
        except UnicodeDecodeError:
            pass
        if tgt and piece is not None:
            out.append((tgt, "target", piece)); pos = tm.end()
        else:
            pos = e
    out.append((text[pos:], "text", None))
    return out
