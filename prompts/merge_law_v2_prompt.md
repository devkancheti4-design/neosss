# Superoptimizer prompt: THE MERGE LAW v2 (merge fragments freely, never merge distinct rules)

```text
TASK
Revise THE MERGE LAW (merge.c, v1) into v2. Same form: for ONE rule cell at ONE consolidation
round, one byte of measured facts in, one act out; branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, and the act partition counts. Keep v1's best property:
ABSORB and DISSOLVE are ONE shared condition times ~SMALLER / SMALLER (a source identity).

WHAT v1 DID IN REAL RUNS (and why v2 is needed)
v1 merged on a fixed cosine threshold (CLOSE) plus an AGREE fact. Two ways of measuring AGREE:
  as specified (merged shift within cosine rho_r of both):  real analogies 65.4% -> 70.6% right,
     19.8% -> 15.9% wrong (beats the classic method), BUT it merged two different rules at cosine
     0.7 (61% / 39% right) and mixed real categories (purity 92% -> 81%).
  statistical (pooled noise estimate):  never merged different rules (100% / 100%), BUT barely
     merged at all: the first merges are the closest pairs, so the pooled noise estimate was too
     small and later merges were refused.
  At 75% noise, merging stalled at 32 cells: stray single examples sit at cosine ~0.8 from their
     rule, exactly the threshold.
The lesson: one fixed threshold cannot tell "fragments of one noisy rule" from "two tight,
distinct rules". Each rule's OWN measured spread can. Fragments are judged against the spread of
the rule they would join; two well-supported rules are judged by whether their difference is
explainable by their own spreads.

THE BODY (continuous half; owns every number, decides nothing)
Each rule cell c keeps its shift r_c (mean of its examples' offsets), its count n_c and the sum of
its examples' squared lengths, so its within-cell variance is exact:
  v_c = (sum |d|^2 - n_c |r_c|^2) / (n_c - 1)        for n_c >= 2
In each consolidation round, for every committed cell i the body finds its partner j (the other
committed cell with the highest cos(r_i, r_j); ties: lowest index), measures the byte, applies all
acts at once, and does exactly:
  FOLLOW    ordinary jar physics (not a rule cell)
  HOLD      nothing changes
  ABSORB    r_i = (n_i r_i + n_j r_j)/(n_i + n_j); n_i += n_j; sum|d|^2 adds   (exact pooled cell)
  DISSOLVE  committed = 0; r_i = 0; n_i = 0; sum|d|^2 = 0
Rounds repeat until one changes nothing. Only MUTUAL pairs merge, so merging pairs are disjoint.

THE EIGHT MEASURED FACTS (bits).  Let L be the larger of i, j and s the smaller (by SMALLER).
  bit 0 POOL        fixed per dot: this dot is a rule cell
  bit 1 COMMITTED   this cell holds a rule
  bit 2 MUTUAL      a partner exists and each is the other's partner
  bit 3 FITS        the smaller lies within the larger's own scatter:
                    |r_s - r_L|^2 <= 1.5 * v_L * (1/n_s + 1/n_L)     if n_L >= 2
                    cos(r_s, r_L) >= rho_r (the rule law's vigilance)  if n_L = 1
  bit 4 CONSISTENT  the two shifts differ no more than their own spreads explain:
                    |r_i - r_j|^2 <= 1.5 * (v_i / n_i + v_j / n_j)    (defined when both n >= 2)
  bit 5 BOTHCONF    n_i >= 3 and n_j >= 3: both are confirmed rules
  bit 6 SMALLER     n_i < n_j, or n_i == n_j and i > j: this cell would be absorbed
  bit 7 PROTECT     this cell or its partner belongs to an old, finished skill
MUTUAL, FITS, CONSISTENT, BOTHCONF and PROTECT are SYMMETRIC (both cells of a pair measure the same
value); SMALLER is ANTISYMMETRIC (exactly one of the two has it).
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from shifts, counts, squared-length sums, cosines, indices and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 ABSORB, 3 DISSOLVE. Every act must stay in 0..3 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
K1 Gate: ~POOL -> FOLLOW on every word.
K2 A fragment joins a rule: MERGE_F = POOL & COMMITTED & MUTUAL & ~BOTHCONF & FITS & ~PROTECT.
K3 Two confirmed rules merge only if consistent:
   MERGE_C = POOL & COMMITTED & MUTUAL & BOTHCONF & CONSISTENT & ~PROTECT.
K4 One shared condition: MERGE = MERGE_F | MERGE_C; ABSORB = MERGE & ~SMALLER;
   DISSOLVE = MERGE & SMALLER. Prove ABSORB(x) == DISSOLVE(x ^ SMALLER) on all 256 words.
K5 No false merges: BOTHCONF & ~CONSISTENT never ABSORBs or DISSOLVEs, whatever else is true.
   Two well-supported rules whose difference their spreads cannot explain stay separate.
K6 Protection and rest: PROTECT -> never merge; uncommitted cells and every other POOL word HOLD.
K7 Inert facts: without MUTUAL every bit but POOL and COMMITTED is ignored; CONSISTENT is ignored
   when ~BOTHCONF; FITS is ignored when BOTHCONF. Prove each by the flip test.
K8 State your priority order and why, and what the body must guarantee for K4 to mean "exactly
   one absorber and one dissolver per merge".

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this)
N1 Fragmented synthetic rules (5 rules, 75% noise; v1 stalled at 32 cells): after consolidation
   <= 10 cells, right >= 70%, wrong <= 2%.
N2 No false merges: two synthetic rules at cosine 0.7 (10% noise) stay separate, each >= 95% right.
N3 Real word analogies (same GloVe vectors, split and 384 test queries; settings picked on
   validation): best effort >= 72% right with <= 16% wrong, category purity >= 88%, <= 30 cells;
   careful >= 35% right with <= 2% wrong.
N4 Protection: PROTECT cells bit-for-bit unchanged.
```
