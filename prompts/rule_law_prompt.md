# Superoptimizer prompt: THE RULE LAW (generalization step 3: learn a rule, apply it anew)

```text
TASK
Author THE RULE LAW for the jar, in the same form as the dot, direction, memory, routing,
concept and relate laws: for ONE rule cell at ONE presentation, one byte of measured facts in,
one act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz), an
independent branchy oracle, and a self-check main() that verifies: agreement with the oracle on
all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no
free rung whose value could leave the range), monotonicity of every gate and hazard you declare,
every rule below, the flip test for every bit you call inert, and the act partition counts.

PURPOSE
Concept cells recognize; relate links connect two SPECIFIC concepts. A rule is what many pairs
share: if a1 -> b1, a2 -> b2, a3 -> b3 all move by the same shift in concept space, that shift
is the rule, and it applies to a NEW a that was never paired with anything. A rule cell holds
that shift (an offset vector) as the average of the examples it won. It must answer only when
the evidence is real, and otherwise say nothing: no confident wrong answers.

THE BODY (continuous half; owns every number, decides nothing)
Each rule cell i holds an offset r_i in R^m, a support count n_i, and a committed latch.
Two kinds of presentation:
  LEARN phase  an example pair (x, y) of concept vectors; its offset is d = y - x.
  QUERY phase  a context pair (x0, y0) of the rule to use, with offset d0 = y0 - x0, and a cue x.
               The answer would be the committed concept nearest to x + r_i.
The body first asks the cue's own relate links: if the cue already has a learned partner for
this context, that specific memory answers and no rule is consulted (specific beats general).
Otherwise it measures the byte for every rule cell, applies the act, and does exactly:
  FOLLOW   ordinary jar physics (not a rule cell)
  HOLD     nothing changes
  LEARN    n_i += 1;  r_i += (d - r_i) / n_i        (r_i is exactly the mean offset it won)
  RECRUIT  r_i = d;  n_i = 1;  committed = 1
  APPLY    this rule answers the query: the concept nearest to x + r_i
If no cell APPLYs, the jar abstains ("I don't know").

THE EIGHT MEASURED FACTS (bits)
  bit 0 POOL       fixed per dot by the optimizer's settings: this dot is a rule cell
  bit 1 COMMITTED  a latch: set by RECRUIT
  bit 2 QUERY      this presentation is a query (else an example to learn from)
  bit 3 WIN        this cell has the highest cos(r_i, d) (learn) or cos(r_i, d0) (query) among
                   committed rule cells (ties: lowest index); at most one per presentation
  bit 4 RESONATE   that cosine >= rho_r (a rule-vigilance setting the optimizer tunes)
  bit 5 CONFIRMED  n_i >= 3: at least three examples support this rule
  bit 6 LANDS      QUERY only: x + r_i lies within resonance of a committed concept (the answer
                   would be a known concept, not empty space); always 0 in the learn phase
  bit 7 NEWRULE    LEARN only: this is the lowest-index uncommitted rule cell AND no committed
                   rule cell resonates with d; always 0 in the query phase
You may propose replacing up to two bits if you can argue they carry more information; every
bit must stay measurable from offsets, cosines, counts, latches and the phase.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 LEARN, 3 RECRUIT, 4 APPLY. Every act must stay in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
Q1 Gate: ~POOL -> FOLLOW on every word.
Q2 Learn: LEARN iff POOL & COMMITTED & ~QUERY & WIN & RESONATE.
Q3 New rule: RECRUIT iff POOL & ~COMMITTED & ~QUERY & NEWRULE.
Q4 Answer only on evidence: APPLY iff POOL & COMMITTED & QUERY & WIN & RESONATE & CONFIRMED &
   LANDS. A rule that does not fit the context, has fewer than 3 supporting examples, or would
   land in empty space must stay silent.
Q5 Answering changes nothing: in the QUERY phase every act is APPLY, HOLD or FOLLOW. Rules never
   learn from their own answers.
Q6 Stability: every other POOL word is HOLD; a committed rule that does not win never changes.
Q7 Inert facts: CONFIRMED and LANDS are ignored in the learn phase; NEWRULE is ignored on
   committed cells and in the query phase; RESONATE and WIN are ignored on uncommitted cells.
   Prove each by the flip test.
Q8 State your priority order and why, where two rules could both apply, and which wins.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this)
U1 Unseen inputs: 5 hidden rules (fixed shifts) over concept vectors; 20 example pairs per rule,
   shuffled together, rule identity never given. Query 100 cues per rule that were never in any
   pair, each with one context pair of the rule: at least 90% correct, at most 2% wrong (the rest
   may abstain).
U2 No hallucination: queries whose context pair follows no learned rule: the jar abstains on at
   least 95%.
U3 Noise: example offsets carry noise (10% of the shift's size): still at least 85% correct.
U4 Specific beats general: 50 cues with an irregular partner learned as a direct pair (an
   exception to the rule): at least 95% answered with their own partner, while regular unseen
   cues still meet U1.
U5 Composition: apply two different rules in a row (cue -> rule A -> rule B), a combination never
   shown: at least 80% correct.
```
