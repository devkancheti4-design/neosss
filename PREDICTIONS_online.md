# Online law: protocol and predictions, written before any run (2026-10-02)

Law: dotlaw/originals/online.c (from prompts/online_law_prompt.md), self-check CLEAN; act table
dotlaw/online_table.txt; port in online_jar.py matches the compiled C on all 256 bytes.

## Body (online_jar.py, online_test.py)
- The developed hybrid layer (section 27) gets 128 free slots after its 128 cells. Old concepts read
  the OLD VIEW: the top-20 code computed among the old cells only (rows 0..127, bit for bit the layer
  they formed on). New concepts read the view of every cell born when they form.
- READ: every old cell (the old view's top-20 code depends on every old cell, so a concept reading
  the view reads them all); new cells are unread until the new concepts form at the end.
- Frozen moment, measured once on one pass of old data (4 random valid patches per image, exactly
  as the stream presents them): p0 = share of poorly explained patches (winner's cosine < 0.5), and
  each old cell's mean fit f0 on the patches it wins.
- NOVEL: window poorly-explained share > p0 + 3 sqrt(p0 (1 - p0) / 2,000). DRIFT: some read, unforked
  cell with >= 10 wins has window mean fit < f0 - z x its standard error. STARVED: zero wins in 3
  windows and >= 3 windows since birth. NEXT: lowest free slot.
- GROW: newborn at the most recent poorly explained patch, threshold = median of born cells. FORK:
  copy of the most-drifted (largest z) read cell, step s_0 / 2, parent marked forked. PRUNE: slot
  cleared. PASS: the development law decides (read cells frozen as in the hybrid).
- Two bodies (same law): SPEC = as specified (z = 2 per cell; the fork copies w and b exactly).
  FIXED = labelled follow-up, decided before any run from two foreseen problems: (1) a per-cell
  2-SE test over ~128 read cells fires by chance in most windows (multiple comparisons), so DRIFT
  would be on even on old data; FIXED uses z = Phi^-1(1 - 0.00135 / m) over the m cells tested (the
  same 0.135% false rate per window as NOVEL); (2) an exact copy ties with its frozen parent and the
  parent wins every tie (lower index), so the copy is only ever a rival (inhibited); FIXED gives the
  copy a threshold one EAGER step (0.01) lower.
Smoke runs (tiny data, 1 pass, not results) confirmed both problems: SPEC forked on old data in 2 of
4 (A) and 7 of 8 (B) windows; FIXED in 0 of 4 and 2 of 8.

## Protocol
Scenario A: the hybrid developed on MNIST digits 0-4 (20 passes), old concepts on 0-4; then 20
passes of digits 5-9. Scenario B: the saved hybrid MNIST jar of section 27; then 20 passes of
Fashion-MNIST. K4: 3 more passes of OLD data with the law on (on a copy). Concept settings picked on
validation in every case. Baselines: FROZEN (no new cells, new concepts on the old view), FRESH (A:
a jar developed on 5-9 alone, online_test.py freshA; B: the hybrid Fashion jar of section 27,
86.19% / 86.51%), JOINT (A: the hybrid MNIST jar, 98.27% / 97.96%). Seeds 0 and 1.

## Predictions
| target | SPEC | FIXED |
|---|---|---|
| K1 old cells bit for bit unchanged, old concepts exactly unchanged (A and B) | yes (by construction) | yes |
| K4 zero GROW and FORK on old data | FAIL: forks in most windows | coin flip: a few stray forks possible (a fork steals wins from its parent, which can trigger more) |
| A: new digits >= FROZEN + 2 points | no: frozen 0-4 strokes already describe 5-9 well (FROZEN ~96-98%) | no (same reason) |
| A: new digits within 2 points of FRESH | yes (FROZEN too) | yes |
| A: ten digits within 2 points of JOINT (98.0-98.3%) | coin flip (two separately trained concept pools confuse 4/9, 3/5, 7/9 across pools) | coin flip |
| B: Fashion >= FROZEN + 5 points | no: FROZEN on MNIST features ~83-85%, so +5 would beat FRESH | no |
| B: Fashion within 2 points of FRESH (86.2-86.5%) | coin flip | likely (84.5-86.5%) |
| new cells | slots fill with forks within ~2 passes; copies tied with their parents starve and are pruned (fork/prune churn), no GROW while DRIFT is on | forks dominate on Fashion; copies win and adapt; most slots used |
| K6 seeds within 1.5 points | likely | likely |
