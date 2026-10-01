# Superoptimizer prompt: THE REPLAY LAW (sleep replay: re-home every example, leave-one-out)

```text
TASK
Author THE REPLAY LAW for the jar, in the same form as the dot, direction, memory, routing,
concept, relate, rule and merge laws: for ONE rule cell and ONE replayed example, one byte of
measured facts in, one act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m,
then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with
the oracle on all 256 words, totality over all 2^32 inputs, range BY CONSTRUCTION (no free rung),
monotonicity of every gate and hazard you declare, every rule below, the flip test for every bit
you call inert, and the act partition counts.

WHY
Rules fragment for two reasons the merge laws could not fix:
  ORDER   early rules are noisy, so examples that arrive early fail to match a half-formed rule
          and split off; later the rules are good, but nobody re-checks the early examples.
  SELF    a fragment matches its own example perfectly (it IS that example), so nothing can pull
          the example away; the same self-match makes small cells' spread look too small, which
          stalled both merge laws (v1 statistical, v2).
Replay fixes both, as the brain is thought to reorganize memories in sleep: every stored example
is replayed and compared with every rule's average WITHOUT that example (leave-one-out). An example
moves to the rule that fits it best; a fragment whose examples all leave dissolves; and each rule's
spread, measured leave-one-out, is no longer biased by self-match.

THE BODY (continuous half; owns every number, decides nothing)
The jar keeps every learned example offset d_e and its owner (the rule cell that holds it). Each
rule cell c keeps r_c (mean of its examples), n_c and sum |d|^2. For an example e and a cell c the
leave-one-out mean is
  m_c(e) = r_c                         if c does not own e
  m_c(e) = (n_c r_c - d_e)/(n_c - 1)   if c owns e and n_c >= 2      (undefined if n_c = 1)
A sweep replays every example once (fixed order). For each example the body measures the byte for
every rule cell, applies all acts at once, and does exactly:
  FOLLOW    ordinary jar physics (not a rule cell)
  KEEP      nothing changes
  TAKE      n_c += 1;  r_c += (d_e - r_c)/n_c;  sum|d|^2 += |d_e|^2;  c becomes e's owner
  RELEASE   r_c = (n_c r_c - d_e)/(n_c - 1);  n_c -= 1;  sum|d|^2 -= |d_e|^2
  DISSOLVE  committed = 0; r_c = 0; n_c = 0; sum|d|^2 = 0   (it gave up its last example)
Sweeps repeat until one moves nothing (converged) or 20 sweeps pass (reported as not converged).

THE EIGHT MEASURED FACTS (bits), for cell c and example e
  bit 0 POOL       fixed per dot: this dot is a rule cell
  bit 1 COMMITTED  c holds a rule
  bit 2 OWNER      c currently owns e
  bit 3 BEST       c has the highest cos(d_e, m_c(e)) among committed cells whose m_c(e) is defined
                   (ties: lowest index); exactly one cell per example (if any is defined)
  bit 4 RESONATE   cos(d_e, m_c(e)) >= rho_r (the rule law's vigilance); 0 if m_c(e) is undefined
  bit 5 MOVES      e will move: the BEST cell is not e's owner, it RESONATEs, and neither it nor the
                   owner is PROTECTed. The SAME value for every cell (a fact about the example).
  bit 6 LAST       c owns exactly one example (n_c = 1)
  bit 7 PROTECT    c belongs to an old, finished skill
Body guarantees: BEST is unique; the owner is unique; MOVES is shared by all cells; OWNER & BEST
implies ~MOVES (the best home is the current one).
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from offsets, means, counts, ownership and the sweep.

OUTPUT
act 0 FOLLOW, 1 KEEP, 2 TAKE, 3 RELEASE, 4 DISSOLVE. Every act must stay in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
Y1 Gate: ~POOL -> FOLLOW on every word.
Y2 Take: TAKE iff POOL & COMMITTED & ~OWNER & BEST & RESONATE & MOVES & ~PROTECT.
Y3 Release: RELEASE iff POOL & COMMITTED & OWNER & MOVES & ~LAST & ~PROTECT.
Y4 Dissolve: DISSOLVE iff POOL & COMMITTED & OWNER & MOVES & LAST & ~PROTECT (giving up its last
   example frees the cell).
Y5 Conservation: given the body's guarantees, every moving example has exactly one taker and
   exactly one giver (RELEASE or DISSOLVE), and no cell both takes and gives the same example.
   Prove from the source that TAKE needs ~OWNER while RELEASE and DISSOLVE need OWNER, that
   RELEASE and DISSOLVE differ only in LAST, and that all three need MOVES. No example is ever lost
   or duplicated.
Y6 Protection: PROTECT -> never TAKE, RELEASE or DISSOLVE.
Y7 Rest: every other POOL word is KEEP; an uncommitted cell always KEEPs; without MOVES nothing
   changes (a sweep that moves nothing is a fixed point).
Y8 Inert facts: LAST is ignored on non-owners; BEST and RESONATE are ignored on owners; without
   MOVES every bit but POOL and COMMITTED is ignored. Prove each by the flip test.
Y9 State your priority order and why, and what the body must guarantee for Y5.

WHAT SUCCESS MEANS (fixed before any run; includes a FRESH check, nothing tuned on it)
P1 Synthetic, FRESH seeds never used before: 5 rules, example noise 50% and 75%; the vigilance
   rho_r is picked on separate development seeds. After replay (then merge law v2): <= 10 rule
   cells; right >= 80% at 50% noise and >= 60% at 75% noise; wrong <= 2%.
P2 No false merges, fresh seeds: two rules at cosine 0.7 (10% noise) stay separate, each >= 95% right.
P3 Real word analogies, a FRESH random split of the analogy pairs (never used to choose anything),
   settings picked on its validation part: best effort >= 70% right with <= 16% wrong and category
   purity >= 88%; careful >= 35% right with <= 2% wrong. (Also reported on the old split.)
P4 Convergence: replay converges (a sweep moves nothing) within 20 sweeps on every run.
P5 Conservation: after every sweep, the counts add up to the number of examples and every example
   has exactly one owner.
P6 Protection: protected cells and their examples are bit-for-bit unchanged.
```
