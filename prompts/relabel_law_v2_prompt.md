# Superoptimizer prompt: THE RELABEL LAW v2 (faster on a real flip, calm under noise)

```text
TASK
Author THE RELABEL LAW v2 for the jar, in the same form as the other laws: for ONE concept cell at
ONE taught example, one byte of measured facts in, one act out. Branchless lanes, priority by lowest
set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below, the
flip test for every bit you call inert, the act partition counts, and that no two rules demand
different acts on any reachable word.

WHAT v1 DID IN REAL RUNS (why v2 is needed)
Test 2, the logic flip (MNIST on the jar's patch features; "even -> RIGHT" 20,000 examples, inverted
20,000, back 20,000; predict then learn), with v1 (EVIDENCE = 3 of the last 4 wins wrong; NEIGHBOUR =
a resonating cell relabelled from this label to the taught one in the last 50 examples; COOLING 50):
  recovered after the flip in 687 examples and after the flip back in 931 (concept law alone:
  19,587 and never; logistic regression 1,329 / 1,088; MLP 113 / 117). Before any flip 97.2%
  (-0.49 points). Protected cells bit for bit unchanged. 943 relabels, 1,520 cells.
  BUT with 5% random wrong labels and NO flip: 90.3% vs 92.7% for the concept law alone, and 1,516
  relabels (more than the 1,229 cells).
Diagnosis. (1) Too slow on a real flip: each region waits for 3 wrong wins or a nearby relabel, and
regions far from any relabel get no help; v1's own V-proposal: a REGIME fact (many relabels in the same
direction anywhere = a global flip). (2) Over-reacts to noise through CONTAGION: one noise-triggered
relabel makes resonating neighbours relabel on their first contradiction (which 5% noise supplies), the
relabelled cells are now wrong for the true rule, which produces more contradictions: a cascade; and a
wrong relabel cannot be undone for 50 examples (COOLING).
v2: contagion only from CONFIRMED relabels (the relabelled cell has since been right); a REGIME fact for
global flips (counting confirmed relabels only); and an act that UNDOES a relabel that the data
immediately contradicts.

THE BODY (continuous half; owns every number, decides nothing)
Per concept cell: prototype, label, previous label, the last 4 wins with the teacher's label for each,
the example index of its last relabel, its wins since that relabel (right / wrong), protection flag.
A record of relabels in the last 50 examples (cell, old, new, confirmed?): a relabel is CONFIRMED once
the relabelled cell has been right on at least 2 of its wins since. Acts:
  PASS     the concept law decides as before
  RELABEL  previous label := label; label := the teacher's label; evidence cleared; prototype kept;
           record the relabel (unconfirmed); then LEARN
  HOLD     nothing about this cell changes on this example
  REVERT   label := previous label (undo the last relabel); the relabel is removed from the record;
           cooling cleared; then the concept law decides

THE EIGHT MEASURED FACTS (bits), for one cell at one taught example
  bit 0 WINNER       the cell is the winner for this example (implies it is a committed concept cell)
  bit 1 WRONG        the winner's label differs from the teacher's label
  bit 2 EVIDENCE     at least 3 of the winner's last 4 wins (this one included) were wrong, all toward
                     the label taught now
  bit 3 CONFIRMED_NB a cell whose prototype resonates with this one's (cosine >= rho) made a CONFIRMED
                     relabel from this cell's label to the label taught now, within the last 50 examples
  bit 4 REGIME       at least 3 CONFIRMED relabels from this cell's label to the label taught now,
                     anywhere, within the last 50 examples (a global flip)
  bit 5 PROTECTED    something frozen reads this cell; it must never change
  bit 6 RECENT       this cell relabelled within the last 50 examples
  bit 7 UNDONE       RECENT, and at least 2 of the cell's wins since its relabel, all wrong toward its
                     previous label (the data says the relabel was a mistake)
Body facts: WRONG => WINNER; EVIDENCE => WRONG; UNDONE => RECENT; CONFIRMED_NB, REGIME are measured
only for the winner (=> WINNER).
You may propose replacing up to two bits if you can argue they carry more information.

OUTPUT
act 0 PASS, 1 RELABEL, 2 HOLD, 3 REVERT. Every act in 0..3 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
V1 Exact stability: PROTECTED -> HOLD on every word.
V2 Only the winner: ~WINNER & ~PROTECTED -> PASS.
V3 Undo mistakes: RECENT & UNDONE & ~PROTECTED -> REVERT (even while cooling).
V4 Cooling: RECENT & ~UNDONE & ~PROTECTED -> PASS (no second relabel yet).
V5 Evidence: WINNER & WRONG & EVIDENCE & ~PROTECTED & ~RECENT -> RELABEL.
V6 Confirmed contagion: WINNER & WRONG & CONFIRMED_NB & ~PROTECTED & ~RECENT -> RELABEL.
V7 Global flip: WINNER & WRONG & REGIME & ~PROTECTED & ~RECENT -> RELABEL (first contradiction enough).
V8 Rest -> PASS (a single contradiction with no evidence, no confirmed neighbour and no regime: the
   concept law's REPEL / RECRUIT, so ordinary label noise never relabels).
V9 Safety, prove all: no RELABEL without WINNER & WRONG; nothing changes on PROTECTED words; no RELABEL
   while RECENT; REVERT only when UNDONE; without EVIDENCE, CONFIRMED_NB or REGIME nothing relabels.
V10 State your priority order and why (in particular V1 first, V3 over V4, and why contagion and
   regime count only CONFIRMED relabels).

WHAT SUCCESS MEANS (fixed before any run; the same streams as v1)
K1 After the flip, rolling accuracy (100) back to 90% within 300 examples (v1: 687; MLP: 113).
K2 After the flip back, within 300 (v1: 931); cells used < 2,000.
K3 Before any flip, within 0.5 points of the concept law alone (97.6%).
K4 5% random wrong labels, no flip: accuracy within 1 point of the concept law alone (92.7%), and net
   relabels (relabels minus reverts) < 2% of cells (v1: -2.4 points, 1,516 relabels).
K5 Protected cells bit for bit unchanged through all flips.
```
