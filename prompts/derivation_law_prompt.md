# Superoptimizer prompt: THE DERIVATION LAW (derivations may grow before they shrink)

```text
TASK
Author THE DERIVATION LAW for the jar, in the same form as the other laws: for ONE fact cell f (and the partner g the body
pairs with it) at ONE derivation round, one byte of measured facts in, one act out. Branchless lanes, priority by lowest set
bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies:
- agreement with the oracle on all 256 words;
- totality over all 2^32 inputs;
- that every act stays in range BY CONSTRUCTION (no free rung whose value could leave the range);
- monotonicity of every gate and hazard you declare;
- every rule below;
- the flip test for every bit you call inert;
- the act partition counts;
- that no two rules demand different acts on any word.

WHY THIS LAW (what the theory proved, THEORY.md sections III and V)

Facts are linear relations over the circle. A question follows from the facts exactly when its relation is an integer
combination of them (Thm 1). There are two ways to learn:

(a) The structure law's MOVE is a LOCAL method. Measured on mod p, it needs a mean degree of about 1.6 sqrt(p) facts per
    symbol (degree 9 / 15 / 30 / 50 at p = 31 / 97 / 307 / 997).
(b) The facts already DECIDE every answer at a degree of about ln p (exact elimination). In between, the jar abstains:
    addition from 6% of the pairs, mod 9,973 at 3%, mod 307 from 1.3%.

The combination law is elimination done by cells: f +- g, coefficients kept in {-1, +1}, which is GF(2) elimination on the
supports, gated by sign consistency (Lemma 13). Keeping coefficients at +-1 lost nothing in 110 of 110 exhaustive parity
cases (Conjecture C2). The limits are its LENGTH RULES:
- v1 derives only results shorter than both parents: 0 of 110 complete.
- v2 derives only results shorter than the longer parent, or no longer than the shorter.
- Prop 16 (proven): from 3-symbol facts (group tables), both rules can combine only pairs sharing two symbols, about 2 d^2 / 9
  of them. So elimination is impossible on group tables: mod 97 at degree 9 and mod 307 at degree 12 stay at 0-0.4%, with
  10-24 derived facts.
- Elimination on short facts must pass through LONGER intermediate facts. For example, (a, b, c) - (a, b', c') has 4
  symbols, and a third fact reduces it again.
- On long facts (parity), v2's search needs room: 20-bit parity from 40 strings finds 1 of 20 flip facts with room 4x and
  all 20 with room 100x.

The derivation law must let a derivation GROW within a bound, keep memory bounded by DROPPING intermediate steps that lead
nowhere, and store as a fact that feeds the cells only what is a REDUCTION.

THE BODY (continuous half; owns every number, decides nothing)

Fact cells hold relations (symbol -> coefficient in {-1, +1}). There are three kinds:
- ORIGINAL: the data; never removed, always feed the cells;
- DERIVED: a reduction; feeds the cells;
- STEP: an intermediate, possibly longer than its parents; NEVER feeds the cells and is used only for further combining.

The structure law v3 moves the cells using the ORIGINAL and DERIVED facts.

Every 25 consolidation rounds there is a DERIVATION ROUND:
- For each fact cell f, the body takes the 10 fact cells sharing most symbols with f.
- For each of them it forms the combination (difference or sum) that cancels more, with coefficients staying in {-1, +1}.
- It names as partner g the one whose combination r is SHORTEST and not already held (ties: lowest index). If there is none,
  every combination bit is 0.
- The body measures the byte for every fact cell and applies all the acts at once.

The growth bound B is the longest ORIGINAL fact + 2 symbols.
ROOM means: derived facts + steps < 4 x the originals.

Acts:
  FOLLOW   nothing (not a fact cell)
  HOLD     nothing changes
  DERIVE   r is stored as a DERIVED fact (feeds the cells)
  STEP     r is stored as a STEP (does not feed the cells)
  FLAG     f and g are marked CONFLICTING (never combined again; their symbols never lock)
  SWAP     f (a STEP) is removed and r stored as a DERIVED fact (a step that produced a reduction pays for it)
  DROP     f (a STEP) is removed (a step that leads nowhere frees its room)

THE EIGHT MEASURED FACTS (bits), for one fact cell f and its partner g at one derivation round
  bit 0 FACT       this dot is a fact cell
  bit 1 STEPCELL   f is a STEP (an intermediate)
  bit 2 SHORTER    r is shorter than the SHORTER of f and g (a reduction)
  bit 3 WITHIN     r has at most B symbols (inside the growth bound)
  bit 4 NOVEL      r is not already held (nor its negation), not empty, and its coefficients are in {-1, +1}
  bit 5 CONFLICT   r holds only two answer symbols with opposite coefficients: it says two different answers are the same
  bit 6 ROOM       derived facts + steps < 4 x the originals
  bit 7 PROTECTED  f or g belongs to an old, finished skill (routing law)

Body facts:
- Without a partner, SHORTER, WITHIN, NOVEL and CONFLICT are 0.
- SHORTER => WITHIN (a reduction is inside any bound).
- CONFLICT => SHORTER (a 2-symbol r is shorter than any parent with 3 or more symbols).
You may propose replacing up to two bits if you can argue they carry more information. Every bit must stay measurable from
coefficients, lengths, overlaps, the answer symbols, counts, the cell kind and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 DERIVE, 3 STEP, 4 FLAG, 5 SWAP, 6 DROP. Every act must stay in 0..6 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
D1 Gate: ~FACT -> FOLLOW on every word.
D2 Owned is absolute: FACT & PROTECTED -> HOLD, whatever any other bit says.
D3 Contradiction is flagged, never stored: FACT & CONFLICT & ~PROTECTED -> FLAG.
D4 A reduction with room is derived: FACT & NOVEL & SHORTER & ROOM & ~CONFLICT & ~PROTECTED -> DERIVE.
D5 A reduction without room is paid for by its step: FACT & STEPCELL & NOVEL & SHORTER & ~ROOM & ~CONFLICT & ~PROTECTED -> SWAP.
D6 Growth only inside the bound and with room: FACT & NOVEL & ~SHORTER & WITHIN & ROOM & ~CONFLICT & ~PROTECTED -> STEP.
D7 Without room, a step that cannot reduce is dropped: FACT & STEPCELL & ~ROOM & ~(NOVEL & SHORTER) & ~CONFLICT & ~PROTECTED
   -> DROP.
D8 Everything else holds. In particular:
   - an ORIGINAL or DERIVED fact is never removed;
   - nothing outside the bound is stored;
   - a non-step without room holds even when it has a reduction (only steps pay for reductions).
D9 Safety, prove all:
   - DERIVE and SWAP only with NOVEL & SHORTER;
   - STEP only with NOVEL & WITHIN & ROOM & ~SHORTER;
   - SWAP and DROP only on a STEPCELL & ~ROOM, so the count of derived facts + steps never grows without ROOM;
   - FLAG only with CONFLICT;
   - nothing but HOLD on PROTECTED;
   - no act on ~FACT but FOLLOW.
   State exactly what ROOM switches: DERIVE -> SWAP or HOLD, STEP -> HOLD, HOLD -> DROP on steps.
D10 Inert where stated, each proven by the flip test:
   - every bit but FACT is ignored when ~FACT;
   - everything but PROTECTED is ignored on a PROTECTED fact;
   - SHORTER, WITHIN, NOVEL, ROOM and STEPCELL are ignored on CONFLICT;
   - WITHIN is ignored when SHORTER;
   - STEPCELL is ignored when ROOM.
D11 State your priority order and why. In particular:
   - why a reduction outranks growth;
   - why only a STEP may pay for a reduction or be dropped (originals are data; derived facts are proven reductions);
   - why CONFLICT stays above every way of storing;
   - why DROP must exist (without it the memory fills with steps and the search stalls, which is v2 at room 4x).

WHAT SUCCESS MEANS (fixed before any run; FRESH seeds; the jar = structure law v3 + combination v2's partner rule + THIS law
+ the twin guard; at most 3,000 rounds or 10 minutes per twin)
Z1 Group tables between the two thresholds: mod 307 from mean degree 12 (1.3% of the table; the facts decide at about 6,
   MOVE needs about 30): >= 90% right and <= 2% wrong on at least 2 of 3 seeds. (v2: 0%)
Z2 mod 997 from mean degree 15 (0.5% of the table): >= 90% right, <= 2% wrong on 2 of 3 seeds. (MOVE alone: 0%)
Z3 Addition 0..99 from 600 facts (6%): >= 90% right, <= 2% wrong on 2 of 3 seeds. (now 0.3%; 99.4% needs 2,000 facts)
Z4 Long facts within the same memory: 20-bit parity from 40 strings with ROOM = 4x: >= 90% right on 2 of 3 seeds. (v2 at 4x:
   abstains; it needs 100x)
Z5 No harm: v2's results hold:
   - 14 / 20 / 30-bit parity, 8-digit sums, mod 97 / 997 at 30p: >= 90%;
   - the 12-skill stream: >= 9 of 11.
Z6 Never answer what the facts leave open: mod 307 from degree 3 (the facts decide about 81% of unseen questions): <= 2% wrong.
Z7 Bounded and cheap:
   - derived facts + steps never exceed 4x the originals;
   - steps never feed the cells;
   - no gradients;
   - each run under 10 minutes on one core, twins included.
Z8 Never forget: facts of a protected skill are never combined, stepped, swapped or dropped; their positions stay bit for bit.
```
