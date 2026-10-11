# Superoptimizer prompt: THE RELABEL LAW (a concept cell changes its answer on evidence)

```text
TASK
Author THE RELABEL LAW for the jar, in the same form as the other laws: for ONE concept cell at ONE
taught example, one byte of measured facts in, one act out. Branchless lanes, priority by lowest set
bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below, the
flip test for every bit you call inert, the act partition counts, and that no two rules demand
different acts on any reachable word.

WHAT HAPPENED IN REAL RUNS (why this law is needed)
The user's Test 2, the logic flip: MNIST digits on the jar's patch features, rule "even -> RIGHT",
20,000 examples; then the rule inverts ("even -> LEFT") for 20,000; then inverts back for 20,000.
Every learner predicts each example, then learns from it.
  jar (concept law): 97.6% before; 4% on the first 100 after the flip; 19,587 examples to get back to
  90%; after the flip back it never recovered (25.6%; its 4,000-cell cap was full).
  online logistic regression (SGD): recovered in 1,329 and 1,088 examples.
  small MLP (SGD): 78% on the first 100 after the flip; recovered in 113 and 117 examples.
Cause, in the concept law: no act changes a cell's ANSWER. A contradicted winner only gets REPEL (its
prototype moves 0.1/n away) and a NEW cell is RECRUITed at that one example; the thousands of old
cells keep giving the old answer everywhere else, and new cells pile up until the cap is reached.

WHAT THIS LAW DOES
It runs for every committed concept cell at each taught example, BEFORE the concept law. It lets a
cell flip its answer (its label) when the evidence says its region now has a different answer, and
it lets a correction spread through the neighbourhood: when one cell relabels, a resonating neighbour
with the same old answer may relabel on its first contradiction. A protected cell (read by something
frozen, e.g. an old task's pool) never changes, so exact stability is kept where it is required.

THE BODY (continuous half; owns every number, decides nothing)
Per concept cell: prototype, label, the last 4 examples it WON with the teacher's label for each, the
example index of its last relabel, and whether it is protected. A record of the relabels in the last
W = 50 examples (cell, old label, new label). Acts:
  PASS     the concept law decides as before (LEARN / REPEL / RECRUIT / HOLD / FOLLOW)
  RELABEL  label := the teacher's label for this example; the cell's 4-win evidence is cleared;
           its prototype is kept; the cell then LEARNs this example (it is now right)
  HOLD     nothing about this cell changes on this example (not its label, not its prototype)

THE EIGHT MEASURED FACTS (bits), for one cell at one taught example
  bit 0 CELL        fixed per dot: this dot is a concept cell
  bit 1 COMMITTED   the cell holds a concept
  bit 2 WINNER      the cell is the winner for this example (highest cosine)
  bit 3 WRONG       the cell's label differs from the teacher's label for this example
  bit 4 EVIDENCE    at least 3 of the cell's last 4 wins were wrong, all toward the same other label
                    (the one taught now)
  bit 5 NEIGHBOUR   a cell whose prototype resonates with this cell's (cosine >= rho) relabelled
                    FROM this cell's label TO the label taught now, within the last 50 examples
  bit 6 PROTECTED   something frozen reads this cell (an old task's pool, a verified link); it must
                    never change
  bit 7 COOLING     this cell relabelled within the last 50 examples (no flapping)
Body facts: WINNER implies COMMITTED; WRONG implies WINNER (it is measured only for the winner);
EVIDENCE implies WRONG; COOLING implies COMMITTED.
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from labels, wins, cosines, the relabel record and protection flags.

OUTPUT
act 0 PASS, 1 RELABEL, 2 HOLD. Every act in 0..2 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
L1 Gate: ~CELL | ~COMMITTED -> PASS on every word.
L2 Exact stability: PROTECTED -> HOLD on every word (a protected cell never relabels or learns).
L3 No flapping: COOLING & ~PROTECTED -> PASS (the concept law decides; no second relabel yet).
L4 Evidence: WINNER & WRONG & EVIDENCE & ~PROTECTED & ~COOLING -> RELABEL.
L5 Contagion: WINNER & WRONG & NEIGHBOUR & ~PROTECTED & ~COOLING -> RELABEL (one corrected
   neighbour is enough evidence; this is how a rule flip spreads through a region).
L6 Rest -> PASS (in particular a single contradiction with no evidence and no neighbour: the concept
   law's REPEL / RECRUIT as before, so ordinary label noise does not flip cells).
L7 Safety, prove all: no RELABEL without WINNER and WRONG; no RELABEL and no change at all on
   PROTECTED words; no RELABEL while COOLING; without EVIDENCE or NEIGHBOUR nothing relabels.
L8 State your priority order and why (in particular L2 over everything, and L3 over L4/L5).

WHAT SUCCESS MEANS (fixed before any run; the same stream and learners as Test 2)
K1 Flip: after the rule inverts, rolling accuracy (100) back to 90% within 300 examples (MLP: 113).
K2 Flip back: back to 90% within 300 examples, and no cell cap problem (cells used stays < 2,000).
K3 Before any flip: accuracy unchanged from the concept law alone (97.6%, within 0.5 points).
K4 Noise without a flip: with 5% of labels randomly wrong and no flip, accuracy within 1 point of the
   concept law alone, and relabels < 2% of cells.
K5 Stability: protected cells (a frozen earlier task's pool) bit for bit unchanged through all flips.
```
