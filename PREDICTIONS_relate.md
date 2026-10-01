# Relate law (generalization step 2): predictions, written before any run (2026-10-01)

Law: dotlaw/originals/relate.c, self-check CLEAN; Python port matches the compiled C on all
256 bytes. Body: relate_jar.py. Words are random unit vectors in R^64, each given its own
concept cell first (concept law, unlabelled, rho 0.9); relations are then learned in windows
with concepts fixed. MNIST halves use concept cells trained as in S2 (rho 0.6, labels).

## A flaw in my prompt, found before running
STALE was specified as "unused for 50 windows". Counted over ALL windows, a pair shown 3 times
among 3,000 windows comes back only every ~1,000 windows, and its link reaches only
1 - 0.7^3 = 0.657 (never STRONG). The law's fade rule (R7) then PRUNEs it between showings.
That is the law doing exactly what was asked (forgetting what is not rehearsed), but the
timescale was my mistake. Both are run:
  global  STALE counted over all windows (as specified)
  own     STALE counted only over windows in which the cell itself was active (use it or lose it)
The law is identical in both; only the body's measurement of one bit differs.

## Math
- Links that survive and are used k times have w = 1 - 0.7^k (0.3, 0.51, 0.657, ...).
- A key's only partner is its value, so with no pruning its strongest link is right: T1 ~100%.
- Chains: each word's only out-link is its successor (misses only weaken, R3), so every hop is
  right unless pruned: T3 ~100% for 2 and 3 hops.
- Global fade: a link survives the end of training only if it was used in the last 50 windows:
  P ~ 1 - (1 - 50/W)^3 with W windows. T1 (W = 3,000): ~5%. T4 phase 1 (W = 1,500): ~10%.
- T2: a top-half concept is active every ~27 windows (2,000 cells, 55,000 images), so its
  frequent partners reach STRONG (>= 0.8) and survive either fade. Concept cells trained with
  labels are label-pure, so a strong link from a top cell labelled d points to a bottom cell
  labelled d: completions mostly the right digit.
- T4 as specified uses new words for the new pairs, which never activate old cells, so it is an
  easy test; PROTECT also stops old links fading.

## Predictions
| test | global fade (as specified) | own fade |
|---|---|---|
| T1 key -> value, 1,000 pairs (target >= 90%) | ~5% FAIL | >= 99% pass |
| T2 partial cue, completion recognized (target >= 85%, error below average fill) | >= 85% pass | >= 85% pass |
| T3 chains, 2 hops / 3 hops (targets 90% / 80%) | near 0 FAIL | >= 95% / >= 95% pass |
| T4 old pairs kept after new pairs | ~10% before and after (trivially kept) | ~100% -> ~100% |
