# Development law: protocol and predictions, written before any run (2026-10-01)

Law: dotlaw/originals/develop.c, self-check CLEAN. Port and body: develop_jar.py (port checked on
all 256 bytes against the compiled C). Test: develop_test.py.

## Protocol (fixed now)
- Layer 1: 128 feature cells (feature law, unchanged) on small patches: MNIST 7x7, CIFAR-10 5x5x3,
  each patch minus its own mean, unit length; patches with norm below 0.1 x the mean patch norm
  (blank background) are skipped. Each pass replays every training image once (reshuffled) and
  presents 4 random valid patches of it.
- An image's layer-1 code: top-20 responses at every position, max-pooled over a 4 x 4 grid.
- Layer 2: 128 feature cells on 2 x 2 neighbouring pooled regions (9 positions, input 4 x 128,
  minus its mean, unit length); while layer 2 is READY, each replayed image also presents 2 random
  layer-2 positions computed with the CURRENT layer-1 cells.
- Development law at a checkpoint every 2,000 experiences of a layer; s_0 = 0.02 (GROW), s_c/4
  (INHIBIT). Fit = mean cosine of the experiences a cell won in the window; STALLED needs wins in
  both windows (otherwise the cell keeps learning). REBIRTH (feature law) and RECYCLE (development
  law) both reset a cell to s_0 as a newborn. DEPENDED: a locked layer-2 cell has |weight| > 0.05
  on it, or (after concepts exist) a committed concept prototype is non-zero on its dimensions.
- Budget: 20 passes. Final representation: layer-1 code max-pooled to 2 x 2 (4 x 128) plus layer-2
  code max-pooled over its 9 positions (128): 640 numbers.
- Concept cells on top, exactly the concept-law protocol (few-shot on MNIST; full data with
  <= 2,000 concept cells, rho 0.5-0.9 x 1-3 passes picked on validation; test once).
- H1: snapshot after development; 5 more passes with DEPENDED including concept reads; locked
  features compared bit for bit, concept test accuracy before and after.

## Math
- Fit noise: a cell wins ~2,000/128 ~ 16 times per window; with cosine spread ~0.1 the window fit
  wobbles by ~0.025, so "rose by <= 0.001" happens about half the time by chance: cells will cool
  quickly and lock after ~12-16 checkpoints (well inside the first pass). Layer 1 should reach
  95% locked early; the risk is locking before features are well formed.
- Locked cells never change and recycling cannot touch anything read (proved in the law), so H1
  should hold exactly.
- Patch features pooled over regions are the classic recipe that beats whole-image templates on
  both datasets; the concept (nearest-prototype) classifier on top is weaker than a linear one.

## Predictions
| target | predicted |
|---|---|
| H4 layer 1 >= 95% locked within 20 passes; no layer-2 learning before that | yes, within pass 1-2 |
| H1 locked features unchanged bit for bit, concept accuracy exactly unchanged | yes (by construction) |
| H5 >= 90% of cells used at the end | yes |
| H2 MNIST 10 examples per digit (>= 82%) | 75-85% (coin flip) |
| H2 full MNIST (>= 97.5% with <= 2,000 concepts) | 96-98.5% (likely pass) |
| H3 CIFAR-10 (>= 45%) | 38-48% (coin flip) |
Risk: premature locking (noisy STALLED) could leave features under-trained and cost accuracy.
