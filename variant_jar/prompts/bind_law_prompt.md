# Superoptimizer prompt: THE BIND LAW (a link must recur beyond chance before it joins concepts)

```text
TASK
Author THE BIND LAW for the jar, in the same form as the other laws: for ONE link slot of ONE concept
cell at the end of ONE window (episode), one byte of measured facts in, one act out. Branchless
lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a
self-check main() that verifies: agreement with the oracle on all 256 words, totality over all 2^32
inputs, range BY CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every
rule below, the flip test for every bit you call inert, the act partition counts, and that no two
rules demand different acts on any reachable word.

WHAT HAPPENED IN REAL RUNS (why this law is needed)
The user's Test 4, fragmented input: Fashion-MNIST objects shown ONLY as quarters (14x14), never
whole, no labels; each window holds the quarters of 2 objects shuffled together, each quarter missing
with probability 1/4. Concept cells (concept law) on the quarters; the relate law links concepts
active in the same window; macro-concepts = groups joined by strong links (w >= 0.8).
  737 quarter concepts, 1,955 links, 106 strong. Whole unseen test images grouped by macro-concept:
  purity 15.4%, NMI 0.09 (chance 10%) -- worse than NO links (each image by its top-left quarter's
  concept: purity 52.1%, NMI 0.44). Completion (follow the strongest link from one quarter): same
  class 29.8%. Spectral clustering of the same co-occurrence counts collapsed (purity 10%).
Cause: the relate law strengthens any link whose two concepts are active in the same window. With two
objects per window, half of all co-occurrences are coincidences between DIFFERENT objects; a frequent
quarter-concept co-occurs with everything often enough to become STRONG, and one wrong strong link
joins two classes into one macro-concept.

WHAT THIS LAW DOES
It runs for every link slot at the end of each window, BEFORE the relate law. It keeps a link out of
the macro-concepts until the link has proved itself: the two concepts must co-occur in several
SEPARATE windows, and more often than chance predicts from how often each concept occurs on its own
(a statistical test, not a fixed strength). Proven links are BOUND (they join concepts into a
macro-concept and are protected from fading); links that recur only as often as chance are DROPPED.

THE BODY (continuous half; owns every number, decides nothing)
Per concept cell: the number of windows in which it was active (n_i). Per link slot (i -> j): the
number of windows in which i and j were both active (n_ij), the number of windows since the slot was
formed, and a BOUND latch. Total windows so far N. Expected chance co-occurrence E_ij = n_i n_j / N.
Macro-concepts are built from BOUND links only. Acts:
  PASS    the relate law decides for this slot as before (STRENGTHEN / WEAKEN / FORM / PRUNE ...)
  BIND    set the BOUND latch: the link now joins its two concepts in a macro-concept
  DROP    empty the slot (a coincidence: it recurs, but no more than chance)
  HOLD    nothing about the slot changes in this window

THE EIGHT MEASURED FACTS (bits), for one link slot at the end of one window
  bit 0 LINKED     the slot holds a link
  bit 1 PRE        this cell was active in the window
  bit 2 POST       the link's target was active in the window
  bit 3 RECURRED   n_ij >= 3 (the pair has co-occurred in at least 3 separate windows)
  bit 4 BEYOND     n_ij >= E_ij + 3 sqrt(E_ij) (co-occurs clearly more often than chance)
  bit 5 MATURE     the slot has existed for at least 20 windows in which this cell was active
  bit 6 BOUND      the slot's BOUND latch is set
  bit 7 BELOW      n_ij <= E_ij + 1 sqrt(E_ij) after MATURE (no better than chance)
Body facts: RECURRED, BEYOND, MATURE, BOUND and BELOW imply LINKED; BEYOND and BELOW are exclusive.
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from window counts, co-occurrence counts and latches.

OUTPUT
act 0 PASS, 1 BIND, 2 DROP, 3 HOLD. Every act in 0..3 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
B1 Gate: ~LINKED -> PASS on every word (the relate law forms links as before).
B2 Verified links stay: BOUND -> HOLD on every word (a bound link is never dropped or weakened).
B3 Bind: LINKED & ~BOUND & RECURRED & BEYOND -> BIND.
B4 Drop coincidences: LINKED & ~BOUND & MATURE & BELOW -> DROP.
B5 Rest -> PASS (in particular a link still gathering evidence: not yet RECURRED, or between BELOW
   and BEYOND, or not yet MATURE).
B6 Safety, prove all: no BIND without RECURRED and BEYOND; no DROP of a BOUND link; no DROP before
   MATURE; nothing binds on a single window's evidence.
B7 State your priority order and why (in particular B2 over B3/B4, and why BIND needs both RECURRED
   and BEYOND).

WHAT SUCCESS MEANS (fixed before any run; the same stream as Test 4)
K1 Macro-concepts on whole unseen images beat NO links: purity > 52.1% and NMI > 0.44.
K2 Completion: following a bound link from one quarter reaches the same class >= 50% (was 29.8%).
K3 Bound links that join two different classes (by the majority class of their two concepts) < 10%
   of bound links.
K4 Quiet on noise: in a control stream where quarters are paired at random (no real objects), fewer
   than 1% of links bind.
K5 A fresh seed gives results within 5 points (purity) of the first.
```
