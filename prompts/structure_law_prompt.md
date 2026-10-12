# Superoptimizer prompt: THE STRUCTURE LAW (discover the hidden structure of symbols)

```text
TASK
Author THE STRUCTURE LAW for the jar, in the same form as the dot, direction, memory, routing, concept,
relate and rule laws: for ONE symbol cell at ONE consolidation round, one byte of measured facts in, one
act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy
oracle, and a self-check main() that verifies: agreement with the oracle on all 256 words, totality over
all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no free rung whose value could leave the
range), monotonicity of every gate and hazard you declare, every rule below, the flip test for every bit
you call inert, the act partition counts, and that no two rules demand different acts on any reachable word.

WHAT THE JAR DID (why this law is needed)
Classic learning tests, the jar learning only with its own laws, a backprop MLP as the rival:
  digits 8x8, 1 / 5 / 10 / 50 examples per class   jar 61.6 / 84.8 / 91.1 / 96.9%   MLP 55.5 / 83.3 / 90.1 / 95.2%
                                                    (the jar used 54-330x fewer multiply-adds)
  continue new arithmetic / Fibonacci / x2 sequences  jar 100 / 93 / 100%           MLP 41 / 0 / 45%
  a + b mod 97: learn half the table, answer the other half   jar 0.0%   MLP 89-92%
  10-bit parity: learn half the strings, answer the other half  jar 1-2%  MLP 88-91%
Diagnosis. The concept law stores prototypes and answers by RESEMBLANCE; the rule law holds SHIFTS in a space
it is given. When the inputs are bare symbols (one-hot codes, random vectors) there is nothing to resemble and
no given space in which the relations are shifts: an unseen pair (a, b) resembles stored pairs that share ONE
operand, and an unseen bit string resembles strings one bit away, so the jar's answer is always wrong (below
chance). Backprop wins because it builds an internal representation in which the facts become simple.
The jar needs a law by which every symbol cell builds ITS OWN POSITION so that the facts it takes part in
become COMPOSITIONS: the whole is the sum of its parts. Then an unseen combination is answered by composing the
positions of its parts, and the jar can stay silent when the structure is not there.

THE BODY (continuous half; owns every number, decides nothing)
A SYMBOL CELL exists for every symbol seen in a fact (the numbers 0..96; "bit i is 0" / "bit i is 1"; the
answers "even" / "odd"). Each holds a POSITION: m = 16 phases theta_k in [0, 2 pi) (m points on the unit
circle: composition is addition of angles, a group), a LOCKED latch, a record of its residuals per round, and a
reseed count.
A FACT says that some PARTS compose to a WHOLE:
  a + b mod 97 = c          parts {a, b}, whole c
  10-bit parity of x        parts {"bit i is x_i" : i = 1..10}, whole "even" or "odd"
The composition of parts P is theta(P) = sum of theta_s over s in P (mod 2 pi, per coordinate).
The RESIDUAL of a fact is r = 1 - (1/m) sum_k cos(theta(P)_k - theta(whole)_k), in [0, 2]; 0 = exactly composed.
For a symbol cell s and each fact f it takes part in, its TARGET is the position that would make f exact with
every other symbol where it is: theta(whole) - theta(P without s) if s is a part, theta(P) if s is the whole.
Its CONSENSUS c_s is the circular mean of its targets (per coordinate) and its AGREEMENT A_s the mean resultant
length of those targets (in [0, 1]; 1 = all its facts point to the same place).
New facts arrive in batches; after each batch the jar runs consolidation ROUNDS (sleep). In a round the body
measures the byte for every symbol cell, applies all acts at once, and does exactly:
  FOLLOW   ordinary jar physics (not a symbol cell)
  HOLD     nothing changes
  MOVE     theta_s += 0.5 * wrap(c_s - theta_s), per coordinate (half way to its consensus)
  RESEED   theta_s = fresh random phases; its residual record restarts; reseed count += 1
  LOCK     LOCKED = 1: its position is now structure and never moves again
Rounds repeat until one changes nothing or 200 rounds pass.
ANSWERING (body, never a law act; changes nothing): an unseen combination of parts is answered only when
EVERY part is LOCKED: compose their positions and give the whole whose position is closest, if its mean cosine
with the composition is >= 0.9 (it LANDS); otherwise the jar abstains ("I don't know").

THE EIGHT MEASURED FACTS (bits), for one symbol cell at one round
  bit 0 SYMBOL     fixed per dot: this dot is a symbol cell
  bit 1 INVOLVED   it takes part in at least 2 facts (enough for a consensus)
  bit 2 FITS       the mean residual of its facts is <= 0.05: its position already explains its facts
  bit 3 AGREE      its agreement A_s >= 0.9: its facts point to one place for it
  bit 4 IMPROVING  its mean residual fell by at least 0.01 since the last round
  bit 5 STUCK      its mean residual has not fallen for 5 rounds in a row and it does not FIT
  bit 6 LOCKED     the latch (set by LOCK)
  bit 7 PROTECTED  it belongs to an old, finished skill (the routing law)
Body facts: FITS => AGREE (if every fact is exact, every target is its own position); STUCK => ~FITS;
FITS, AGREE, IMPROVING and STUCK are measured only when INVOLVED (0 otherwise).
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay
measurable from positions, residuals, targets, counts, latches and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 MOVE, 3 RESEED, 4 LOCK. Every act must stay in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
S1 Gate: ~SYMBOL -> FOLLOW on every word.
S2 Structure is kept: SYMBOL & (LOCKED | PROTECTED) -> HOLD. Nothing locked or owned ever moves or reseeds.
S3 No evidence, no change: SYMBOL & ~INVOLVED & ~LOCKED & ~PROTECTED -> HOLD.
S4 Settle: SYMBOL & INVOLVED & FITS & AGREE & ~IMPROVING & ~LOCKED & ~PROTECTED -> LOCK.
S4b Unreachable but total: SYMBOL & INVOLVED & FITS & ~AGREE & ~IMPROVING & ~LOCKED & ~PROTECTED -> HOLD (the body
   never produces it: FITS => AGREE; the law must still answer it, and it must not LOCK on it).
S5 Refine while it still improves: SYMBOL & INVOLVED & FITS & IMPROVING & ~LOCKED & ~PROTECTED -> MOVE.
S6 Follow agreement: SYMBOL & INVOLVED & ~FITS & AGREE & ~LOCKED & ~PROTECTED -> MOVE.
S7 Keep searching: SYMBOL & INVOLVED & ~FITS & ~AGREE & ~STUCK & ~LOCKED & ~PROTECTED -> MOVE.
S8 Escape: SYMBOL & INVOLVED & ~FITS & ~AGREE & STUCK & ~LOCKED & ~PROTECTED -> RESEED.
S9 Safety, prove all: no LOCK without INVOLVED & FITS & AGREE; no RESEED of a cell that FITS or AGREEs; no act
   but HOLD on a LOCKED or PROTECTED cell; RESEED only when STUCK; MOVE and RESEED only when INVOLVED.
S10 Inert where stated: STUCK is ignored when FITS or AGREE; IMPROVING is ignored when ~FITS; AGREE, IMPROVING
   and STUCK are ignored when ~INVOLVED; every fact but SYMBOL is ignored when ~SYMBOL. Prove each by the flip test.
S11 State your priority order and why; in particular why a cell whose facts AGREE moves even when it does not
   fit (its partners already know where it belongs), and why a disagreeing cell first keeps moving and reseeds
   only when STUCK (its disagreement may come from partners that are still moving).

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this, one CPU core, 5 seeds)
T1 Held-out arithmetic: a + b mod 97, learn from a random half of the 9,409 facts (one-hot symbols, no
   structure given), answer the other half: at least 90% correct and at most 2% wrong (the rest may abstain).
   (jar today 0.0%; backprop MLP 89-92%)
T2 Held-out parity: 10-bit parity, learn from a random half of the 1,024 strings, answer the other half: at
   least 90% correct, at most 2% wrong. (jar today 1-2%; backprop MLP 88-91%)
T3 Less data: a + b mod 97 from only 20% of the table: at least 80% correct, at most 2% wrong.
T4 No structure, no answer: when the wholes are random (no structure exists), at most 5% of symbol cells LOCK
   and the jar abstains on at least 95% of held-out questions; questions with a symbol never seen: 100% abstain.
T5 Never forget: learn a + b mod 97, then a new structure on new symbols (a + b mod 89); every LOCKED position of
   the first is bit for bit unchanged and T1 still holds.
T6 Cheap: no gradients; training multiply-adds at most 1/10 of the MLP's on T1 (4.7e12); at most 60 s on one
   CPU core; the learned state at most 1 MB.
```
