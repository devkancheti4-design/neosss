# Superoptimizer prompt: THE COMBINATION LAW (cells derive shorter facts from their facts, instead of only averaging them)

```text
TASK
Author THE COMBINATION LAW for the jar, in the same form as the structure, lifetime and other laws: for ONE fact cell at
ONE derivation round, one byte of measured facts in, one act out. Branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with the
oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no free rung whose
value could leave the range), monotonicity of every gate and hazard you declare, every rule below, the flip test for every
bit you call inert, the act partition counts, and that no two rules demand different acts on any word.

WHAT THE JAR DID (why this law is needed)
The structure law (v1-v3) lets symbol cells find positions (phases on circles) where every fact COMPOSES: the parts add up
to the whole. It discovered the Fourier structure of a + b mod 97 and mod 997 (held-out 100%, never wrong, from as little
as 3% of the table, where backprop got 0%) and 10-bit parity (98-100%). The lifetime law then kept a fixed set of small
jars learning a stream of 12 such skills at a constant pace, never forgetting (12 of 12 vs 6 without it).
But beyond 10 bits it never learned parity (14, 20, 30 bits: 0%, abstained, on every seed; so did a recursive jar of small
jars, and so did backprop: 49-51%). The investigation (section 61):
  more data       14 bits from 4% / 25% / 50% of all strings: 0 of 2 seeds / 1 of 2 / 2 of 2 at 100%
  a head start    14 bits, 4% of strings, with 7 of 14 bits STARTING at the solution: 100%
  elimination     exact Gaussian elimination over GF(2) (not the jar): 20 bits from 25 strings, 30 bits from 35: 100%
The information is there; the jar cannot reach it because of HOW it learns. Every MOVE goes to the consensus, an AVERAGE
over a cell's facts. Parity has no signal in any average over fewer than all its bits (13 of 14 bits say nothing about the
answer), so from a random start the pull towards the solution is exponentially small in the number of bits: the
statistical-query barrier, which stops gradient learners on parity too. Averaging learners need exponentially many
examples; elimination needs about n + 1.
The way out is already inside the jar's own algebra. Positions compose in a group, so a fact is a RELATION: a sum of its
symbols' phases with integer coefficients (+1 for each part, -1 for the whole) that must be 0 (mod 2 pi). Two relations
can be ADDED or SUBTRACTED, and the result is again a true relation. What two facts share CANCELS, so a SHORTER fact remains:
two 14-bit strings that differ in one bit and in parity give the 4-symbol fact
  theta(bit i is 1) - theta(bit i is 0) - theta(odd) + theta(even) = 0          ("flipping bit i flips the answer")
and short facts carry a strong, direct signal to every cell in them. Repeated, this is elimination done by the jar's own
cells: exact algebra, no averaging, so the statistical-query barrier does not apply.

THE BODY (continuous half; owns every number, decides nothing)
A FACT CELL holds one relation: a map symbol -> integer coefficient (zero coefficients removed), a DERIVED flag (an original
fact from the data, or one the jar derived), and its LENGTH (the number of symbols with a non-zero coefficient).
The structure law's body uses every fact cell, original or derived, as a fact (targets, consensus, residuals, FITS / AGREE):
a fact with coefficients c_s is exact when sum_s c_s theta_s = 0 (mod 2 pi); the target of symbol s is the value that makes
it exact with the others where they are.
In a DERIVATION ROUND (between consolidation rounds) every fact cell f is paired by the body with ONE PARTNER g: the fact
cell sharing the most symbols with f (ties: lowest index), and the combination r = f - g or f + g, whichever cancels more
symbols (ties: f - g). The body measures the byte for every fact cell and applies the acts at once:
  FOLLOW   nothing (not a fact cell)
  HOLD     nothing changes
  DERIVE   r is stored as a new DERIVED fact cell
  FLAG     f and g are marked CONFLICTING: their symbols are told to the structure law as unreliable (it must not lock a
           symbol whose facts are flagged), and neither is combined again
A cap keeps the number of derived fact cells at most 4 times the number of original ones (memory).
ANSWER SYMBOLS are the symbols that are wholes of original facts (e.g. "even" / "odd"; the 97 numbers of a + b mod 97).

THE EIGHT MEASURED FACTS (bits), for one fact cell f and its partner g at one derivation round
  bit 0 FACT       this dot is a fact cell
  bit 1 PARTNER    the body found a partner g (sharing at least one symbol with f)
  bit 2 CANCELS    the combination r removes at least one symbol (r is shorter than f + g's union)
  bit 3 SHORTER    r has fewer symbols than the SHORTER of f and g (a real reduction, not a reshuffle)
  bit 4 NOVEL      r is not already held as a fact cell (nor its negation), and r is not empty
  bit 5 CONFLICT   r contains ANSWER symbols only, and says two different answers are the same (e.g. theta(odd) =
                   theta(even)): f and g contradict each other, as noisy or structure-less data do
  bit 6 ROOM       the derived fact cells are fewer than 4 times the original ones
  bit 7 PROTECTED  f or g belongs to an old, finished skill (routing law): it is never combined
Body facts: SHORTER => CANCELS; CONFLICT => CANCELS; CANCELS, SHORTER, NOVEL and CONFLICT are measured only with a PARTNER.
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay measurable from
coefficients, lengths, symbol overlaps, the answer symbols, counts and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 DERIVE, 3 FLAG. Every act must stay in 0..3 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
C1 Gate: ~FACT -> FOLLOW on every word.
C2 Owned is absolute: FACT & PROTECTED -> HOLD, whatever any other bit says.
C3 No partner, nothing to do: FACT & ~PARTNER & ~PROTECTED -> HOLD.
C4 Contradiction is flagged, never derived: FACT & PARTNER & CONFLICT & ~PROTECTED -> FLAG.
C5 Derive a real reduction: FACT & PARTNER & ~CONFLICT & CANCELS & SHORTER & NOVEL & ROOM & ~PROTECTED -> DERIVE.
C6 Everything else holds: FACT & PARTNER & ~CONFLICT & ~(CANCELS & SHORTER & NOVEL & ROOM) & ~PROTECTED -> HOLD
   (no reduction, a duplicate, or no room).
C7 Safety, prove all: no DERIVE without CANCELS & SHORTER & NOVEL & ROOM; no DERIVE on CONFLICT; no FLAG without CONFLICT;
   nothing but HOLD on a PROTECTED fact; ROOM never causes FLAG; NOVEL never causes FLAG.
C8 Inert where stated: every fact but FACT is ignored when ~FACT; CANCELS, SHORTER, NOVEL, CONFLICT and ROOM are ignored
   without a PARTNER and on a PROTECTED fact; ROOM is ignored when CONFLICT; NOVEL and ROOM are ignored when ~SHORTER.
   Prove each by the flip test.
C9 State your priority order and why; in particular why CONFLICT sits above DERIVE (a contradiction derived would poison
   every fact built on it: it would force two different answers together and collapse the structure), why SHORTER is
   measured against the shorter of the two facts (only real reductions move towards the short facts that carry signal; a
   combination as long as its parts only adds facts), and why PROTECTED stays above everything.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this: the flat jar with the structure law v3
and its body, plus derivation rounds under this law; FRESH seeds; backprop as before)
X1 Parity beyond the barrier: 14 / 20 / 30-bit parity from 50 n strings (4.3% / 0.1% / ~0% of all strings): >= 90% right and
   <= 2% wrong on at least 2 of 3 seeds at each size. (flat jar today: 0%; backprop: 49-51%)
X2 Little data: 20-bit parity from 40 strings: >= 90% right on at least 2 of 3 seeds (exact elimination needs ~25).
X3 Long sums: digit sum mod 10 of 8-digit numbers from 2,000 numbers: >= 90% right, <= 2% wrong. (today: 0%; backprop 10%)
X4 No structure, no answer: parity with RANDOM labels: CONFLICTs are flagged, nothing locks, >= 95% abstained, <= 2% wrong.
X5 No harm: a + b mod 97 and mod 997 (30 facts per symbol) and 10-bit parity still >= 90% (no regression).
X6 Bounded and cheap: derived facts never exceed 4 x the originals; no gradients; each run under 10 minutes on one CPU core;
   the learned state (positions and fact cells) under 50 MB.
X7 Never forget: facts of a protected skill are never combined; its positions stay bit for bit unchanged.
```
