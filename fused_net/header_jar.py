"""Jar rules for page headers. When a header has the standard layout (99.6% of pages), the jar rebuilds it exactly:
  - the layout itself (tags, spacing, order): a fixed rule, free apart from one yes/no per page;
  - the title: from the fused file's titles section (already in the file);
  - page id, revision id, timestamp, contributor: jar columns over all 243,427 pages, xz-compressed; each page is charged
    its share (column bits / pages). The page's comment / minor mark stay with the net.
build() writes results/header_cols.json with the real column sizes."""
import json
import lzma
import re

from pages import load

H = re.compile(rb'  <page>\n    <title>([^<]*)</title>\n    <id>(\d+)</id>\n    <revision>\n      <id>(\d+)</id>\n'
               rb'      <timestamp>([^<]*)</timestamp>\n      <contributor>\n(.*?)      </contributor>\n(.*?)(      <text xml:space="preserve">)', re.S)


def parts(t):
    """[(bytes, by_jar)] covering the page header up to and including '<text xml:space="preserve">', or None if not standard."""
    mt = H.match(t)
    if not mt:
        return None
    out, pos = [], 0
    for g in range(1, 8):
        s, e = mt.span(g)
        if s > pos:
            out.append((t[pos:s], True))
        out.append((t[s:e], g != 6))
        pos = e
    return [p for p in out if p[0]]


def build():
    m, st, en, titles = load(); cols = {"page_id": [], "rev_ts": [], "contributor": []}; ok = prev = 0
    for i in range(1, len(st)):
        mt = H.match(m[st[i]:min(en[i], st[i] + 4000)])
        if not mt:
            continue
        ok += 1; pid = int(mt.group(2)); cols["page_id"].append(str(pid - prev)); prev = pid
        cols["rev_ts"].append(mt.group(3).decode() + " " + mt.group(4).decode()); cols["contributor"].append(mt.group(5).decode("utf-8", "replace"))
    r = dict(pages=len(st) - 1, standard=ok)
    for k, v in cols.items():
        r[k + "_bytes"] = len(lzma.compress("\n".join(v).encode(), preset=9 | lzma.PRESET_EXTREME))
    r["bits_per_page"] = 8 * sum(r[k + "_bytes"] for k in cols) / ok
    json.dump(r, open("results/header_cols.json", "w"), indent=1); print(r)


if __name__ == "__main__":
    build()
