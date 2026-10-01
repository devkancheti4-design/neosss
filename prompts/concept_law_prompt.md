# Superoptimizer prompt: THE CONCEPT LAW (generalization step 1)

```text
TASK
Author THE CONCEPT LAW for the jar, in the same form as the dot, direction, memory and routing
laws: for ONE dot at ONE input presentation, one byte of measured facts in, one act out.
Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz), an independent
branchy oracle, and a self-check main() that verifies: agreement with the oracle on all 256
words, totality, monotonicity of every gate and hazard you declare, every rule below, and
prints the act partition counts.

PURPOSE
Today a memory cell keeps an exact COPY of one input. This law turns pool dots into CONCEPT
CELLS: each holds a prototype vector that becomes the AVERAGE of the inputs it wins, so inputs
never seen before are answered by the nearest concept. That is generalization.

THE BODY (continuous half; owns every number, decides nothing)
Each pool dot i holds a prototype p_i in R^m (m = input embedding size), a label l_i, and a win
count n_i. For each input x (and optional label y) the body computes s_i = cos(p_i, x) for every
committed pool dot, measures the byte, applies the law's act, and does exactly this per act:
  FOLLOW   ordinary jar physics (the dot is not a concept cell)
  HOLD     p_i, l_i, n_i unchanged
  LEARN    n_i += 1;  p_i += (x - p_i) / n_i        (p_i is exactly the mean of the inputs it won)
  REPEL    p_i -= 0.1 * (x - p_i) / n_i            (move away from an input it mislabelled)
  RECRUIT  p_i = x;  l_i = y (or "unlabelled");  n_i = 1;  committed = 1
The answer for an input is the label of the committed dot with the highest s_i.

THE EIGHT MEASURED FACTS (bits)
  bit 0 POOL       fixed per dot by the optimizer's settings: this dot is a concept cell
  bit 1 COMMITTED  a latch: set by RECRUIT, never cleared by this law
  bit 2 WIN        this dot has the highest s_i among committed pool dots (ties: lowest index);
                   the body guarantees at most one WIN per input
  bit 3 RESONATE   s_i >= rho (vigilance; rho is a setting the optimizer tunes)
  bit 4 TEACH      a label y accompanies this input
  bit 5 RIGHT      TEACH and l_i == y  (always 0 when TEACH is 0)
  bit 6 NEXTFREE   this dot is the lowest-index uncommitted pool dot (exactly one, if any)
  bit 7 NEED       the input needs a new concept: no committed dot resonates, OR TEACH and the
                   winner's label is wrong
You may propose replacing up to two bits if you can argue they carry more information; every
bit must stay measurable from s_i, labels, latches and counts only.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 LEARN, 3 REPEL, 4 RECRUIT, 5 RESERVED (returning 5 is a violation).

RULES THE LAW MUST DISCHARGE (by construction, not by test)
G1 Gate: ~POOL -> FOLLOW on every word. The law never touches ordinary dots.
G2 Winner only: LEARN and REPEL fire only on words with WIN.
G3 Learn: LEARN iff POOL & COMMITTED & WIN & RESONATE & (~TEACH | RIGHT).
G4 Correct: REPEL iff POOL & COMMITTED & WIN & TEACH & ~RIGHT.
G5 Grow: RECRUIT iff POOL & ~COMMITTED & NEXTFREE & NEED.
G6 Stability: every other POOL word is HOLD. In particular a committed dot that did not win
   never changes: no drift, no forgetting.
G7 Inert facts: RIGHT is ignored when TEACH = 0; NEXTFREE and NEED are ignored on committed
   dots; WIN, RESONATE, TEACH, RIGHT are ignored on uncommitted dots. Prove each by the
   flip test (flipping the bit never changes the act in that context).
G8 State your priority order and why; where two rules could both apply, say which wins.

WHAT SUCCESS MEANS (fixed before any run; the jar body will be tested exactly like this)
S1 Unseen inputs: MNIST, k labelled examples per digit (k = 1, 5, 10, 50), 10 fresh draws, scored
   on all 10,000 test images: at k = 10, at least the nearest-neighbour baseline on the same
   features (72.7%), against 35.9% for today's jar.
S2 Compression: at least 95% on the full MNIST test set with at most 2,000 committed concept
   cells (fewer cells than the 60,000 training images: concepts, not copies).
S3 No forgetting: learn digits 0-4, then 5-9; accuracy on 0-4 is unchanged after 5-9 (G6).
```
