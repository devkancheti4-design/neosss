# Superoptimizer prompt: THE MERGE LAW (consolidating fragmented rules)

```text
TASK
Author THE MERGE LAW for the jar, in the same form as the dot, direction, memory, routing,
concept, relate and rule laws: for ONE rule cell at ONE consolidation round, one byte of
measured facts in, one act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m,
then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with
the oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, and the act partition counts.

WHY
On real word analogies the rule law split 14 categories into 48 rule cells (only 16 with >= 3
examples). Each fragment averages few examples, so its shift is noisy: the jar got 65.4% right
where the mean shift of each whole category gets 78.9%. Fragments happen because single noisy
examples fail the vigilance test while learning; but the AVERAGES of fragments of one category
are much closer to each other than single examples are. This law lets agreeing fragments merge
during a consolidation ("sleep") phase, so each rule is backed by all its examples, without ever
merging rules that are genuinely different.

THE BODY (continuous half; owns every number, decides nothing)
After learning, the body runs consolidation rounds until a round changes nothing. In each round,
for every committed rule cell i it finds its PARTNER j: the other committed rule cell with the
highest cos(r_i, r_j) (ties: lowest index). It measures the byte for every rule cell, applies all
acts at once, and does exactly:
  FOLLOW    ordinary jar physics (not a rule cell)
  HOLD      nothing changes
  ABSORB    r_i = (n_i r_i + n_j r_j) / (n_i + n_j);  n_i = n_i + n_j   (the exact mean of both)
  DISSOLVE  committed = 0; r_i = 0; n_i = 0   (the cell is freed; its examples live on in its partner)
Because only MUTUAL pairs merge, merging pairs are disjoint, so all acts of a round can be applied
together.

THE EIGHT MEASURED FACTS (bits)
  bit 0 POOL       fixed per dot: this dot is a rule cell
  bit 1 COMMITTED  this cell holds a rule
  bit 2 PARTNER    another committed rule cell exists (so j is defined)
  bit 3 CLOSE      cos(r_i, r_j) >= rho_m (merge vigilance, a setting the optimizer tunes)
  bit 4 MUTUAL     i is also j's partner (each is the other's nearest rule)
  bit 5 AGREE      the merged shift r* = (n_i r_i + n_j r_j) / (n_i + n_j) still fits BOTH:
                   cos(r*, r_i) >= rho_r and cos(r*, r_j) >= rho_r (rho_r = the rule law's vigilance)
  bit 6 SMALLER    n_i < n_j, or n_i == n_j and i > j: this cell is the one that would be absorbed
  bit 7 PROTECT    this cell or its partner belongs to an old, finished skill (routing ownership)
CLOSE, MUTUAL, AGREE and PROTECT are SYMMETRIC: cells i and j always measure the same values;
SMALLER is ANTISYMMETRIC: exactly one of the two has it.
You may propose replacing up to two bits if you can argue they carry more information; every
bit must stay measurable from shifts, counts, cosines, indices and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 ABSORB, 3 DISSOLVE. Every act must stay in 0..3 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
C1 Gate: ~POOL -> FOLLOW on every word.
C2 Absorb: ABSORB iff POOL & COMMITTED & PARTNER & CLOSE & MUTUAL & AGREE & ~SMALLER & ~PROTECT.
C3 Dissolve: DISSOLVE iff POOL & COMMITTED & PARTNER & CLOSE & MUTUAL & AGREE & SMALLER & ~PROTECT.
C4 Consistent pairs: ABSORB and DISSOLVE must differ ONLY in SMALLER, so that, given the body's
   symmetric bits, every merge has exactly one absorber and one dissolver: no rule is ever lost
   (dissolved with no absorber) and none is double-counted (absorbed twice). Prove the
   "differ only in SMALLER" property over all 256 words.
C5 Protection: PROTECT -> never ABSORB or DISSOLVE. Old skills' rules can never merge.
C6 Rest: every other POOL word is HOLD; an uncommitted cell always HOLDs.
C7 Inert facts: on uncommitted cells every bit except POOL is ignored; without PARTNER, CLOSE,
   MUTUAL, AGREE and SMALLER are ignored. Prove each by the flip test.
C8 State your priority order and why, where two rules could both apply, and which wins.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this)
M1 Real analogies (same GloVe vectors, same split, same 384 test queries, settings picked on
   validation): rule cells after consolidation <= 25 (from 48) with category purity >= 90%;
   best effort right >= 72% with wrong <= 20%; careful mode right >= 35% with wrong <= 2%.
M2 Fragmented synthetic rules (5 rules, example noise 75%, where the rule law fragmented into
   100 cells and abstained on everything): after consolidation <= 10 rule cells and right >= 80%
   with wrong <= 2%.
M3 No false merges: 5 synthetic rules where two are close but different (cosine 0.7 between
   them), noise 10%: they stay separate, and each is still answered >= 95% right.
M4 Protection: rule cells marked PROTECT are bit-for-bit unchanged after consolidation.
```
