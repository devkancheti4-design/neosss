# Superoptimizer prompt: THE BIND LAW v2 (bind only what persistently beats chance, and can be released)

```text
TASK
Author THE BIND LAW v2 for the jar, in the same form as the other laws: for ONE link slot of ONE
concept cell at the end of ONE window, one byte of measured facts in, one act out. Branchless lanes,
priority by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a
self-check main() that verifies: agreement with the oracle on all 256 words, totality over all 2^32
inputs, range BY CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every
rule below, the flip test for every bit you call inert, the act partition counts, and that no two rules
demand different acts on any reachable word.

WHAT v1 DID IN REAL RUNS (why v2 is needed)
Test 4, fragmented input (Fashion-MNIST quarters only, 2 objects per window shuffled together, a quarter
missing with probability 1/4, no labels; concept cells on quarters; relate-law links; macro-concepts =
groups joined by BOUND links), with v1 (BIND = RECURRED (n_ij >= 3) & BEYOND (n_ij >= E + 3 sqrt(E));
DROP = MATURE & BELOW; BOUND -> HOLD for ever):
  seed 0 / 1: 30% of links bound (590 / 620); 48% of bound links join two classes; macro-concepts fused
  into a few giant groups: purity 10.1% / 10.4%, NMI 0.003 / 0.008 (no links at all: 52.1% / 54.0%,
  0.44 / 0.45). Completion via a bound link: 31.7% / 27.5% same class.
  Control (8 random objects per window, no real object): 9.6% of links bound (target < 1%).
Diagnosis (v1's own V-proposal named it): the chance test is applied at EVERY window, so a chance
pair's brief excursion above E + 3 sqrt(E) happens sooner or later (many looks, many slots), and BIND is
for ever; frequent quarter concepts (large E) pass 3 sqrt(E) on a small relative excess; one false bound
link fuses two classes.
v2: BEYOND is corrected for the number of tests; a bind needs the excess to PERSIST across evaluations
and to be LARGE (at least twice chance); a bound link is re-tested and RELEASED if it falls back to chance.

THE BODY (continuous half; owns every number, decides nothing)
Per concept cell: windows in which it was active since each of its slots formed. Per link slot (i->j):
n_ij (windows both active since the slot formed), the matching n_i, n_j and N over the slot's
lifetime, E_ij = n_i n_j / N, a BOUND latch, and the slot's BEYOND result at its previous evaluation.
M = the number of slots evaluated in this window. Macro-concepts are built from BOUND links only. Acts:
  PASS    the relate law decides for this slot as before
  BIND    set the BOUND latch
  DROP    empty the slot (counts reset)
  HOLD    nothing about the slot changes in this window (the relate law also leaves it)
  UNBIND  clear the BOUND latch (the link stays, unbound, and must prove itself again)

THE EIGHT MEASURED FACTS (bits), for one link slot at the end of one window
  bit 0 LINKED     the slot holds a link
  bit 1 RECURRED   n_ij >= 3 (co-occurred in at least 3 separate windows)
  bit 2 BEYOND     n_ij >= E_ij + z_M sqrt(E_ij), with z_M chosen so that the chance of ANY false
                   BEYOND among the M slots evaluated in this window is <= 0.1% (z_M = Phi^-1(1 -
                   0.001 / M)); a multiple-comparison test, not a fixed 3
  bit 3 EXCESS2    n_ij >= 2 E_ij (the pair is at least twice as common as chance)
  bit 4 PERSIST    BEYOND also held at this slot's previous evaluation
  bit 5 MATURE     the slot has existed for at least 20 windows in which this cell was active
  bit 6 BOUND      the slot's BOUND latch is set
  bit 7 BELOW      MATURE and n_ij <= E_ij + sqrt(E_ij) (no better than chance)
Body facts: every other bit implies LINKED; BEYOND and BELOW are exclusive; PERSIST => BEYOND
measured at the previous evaluation (it may be set without BEYOND now).
You may propose replacing up to two bits if you can argue they carry more information.

OUTPUT
act 0 PASS, 1 BIND, 2 DROP, 3 HOLD, 4 UNBIND. Every act in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
C1 Gate: ~LINKED -> PASS on every word.
C2 Release: LINKED & BOUND & BELOW -> UNBIND (a bound link that has fallen back to chance is released;
   BELOW already requires MATURE).
C3 Verified links stay: LINKED & BOUND & ~BELOW -> HOLD.
C4 Drop coincidences: LINKED & ~BOUND & BELOW -> DROP.
C5 Bind only a persistent, large, corrected excess:
   LINKED & ~BOUND & RECURRED & BEYOND & EXCESS2 & PERSIST -> BIND.
C6 Rest -> PASS (a link still gathering evidence goes to the relate law).
C7 Safety, prove all: no BIND without all four of RECURRED, BEYOND, EXCESS2, PERSIST; no DROP or UNBIND
   without BELOW; never DROP a BOUND link (it is first UNBOUND, then must fail again); nothing binds on
   a single evaluation's evidence.
C8 State your priority order and why (in particular C2 over C3, and why each of the four bind
   conditions is needed: what fails if it is removed).

WHAT SUCCESS MEANS (fixed before any run; the same streams as v1, seeds 0 and 1, and the control)
K1 Macro-concepts on whole unseen images beat NO links: purity > 52.1% and NMI > 0.44.
K2 Completion via a bound link: same class >= 50% (v1: 27.5-31.7%).
K3 Bound links joining two classes < 10% (v1: 48%).
K4 Control (no real objects): < 1% of links bound (v1: 9.6%).
K5 Seed 1 within 5 points (purity) of seed 0.
Note, stated now: the score uses Fashion-MNIST classes, and some quarter concepts are genuinely shared
by similar classes (shirt / pullover / coat); K3 counts those as cross-class even when the link is
real, so K3 is strict.
```
