# Superoptimizer prompt: THE DERIVATION LAW v2 (table-length facts count as reductions; steps live until stale)

```text
TASK
Author THE DERIVATION LAW v2 for the jar, in the same form as v1 and the other laws: for ONE fact cell f (and the partner g
the body pairs with it) at ONE derivation round, one byte of measured facts in, one act out. Branchless lanes, priority by
lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies:
- agreement with the oracle on all 256 words;
- totality over all 2^32 inputs;
- that every act stays in range BY CONSTRUCTION (no free rung);
- monotonicity of every gate and hazard you declare;
- every rule below;
- the flip test for every bit you call inert;
- the act partition counts;
- that no two rules demand different acts on any word.

WHAT THE JAR DID WITH v1 (why v2 is needed)
v1 (yours: CLEAN, port equal on 256 bytes) was tested on dev seed 119 (one jar) and then on fresh seeds 150-152; see
RESEARCH section 73.
- 20-bit parity from 1,000 strings: 100% in 514 rounds (v2 of the combination law needed 3,000). That is a real gain.
- Group tables and the small case, all 0%:
    mod 307 from degree 12         0%   236k STEP vs 146k DROP: steps cycle; only 51 derived facts
    addition 0..99 from 600 facts  0%   no reduction at all; steps cycle
    20-bit parity from 40 strings  0%   160 DERIVED reductions filled the room (4 x 40) for good

The faults were in MY prompt, not in your law:
(1) SHORTER compared r with the SHORTER parent. On a group table the useful outcome of elimination is a NEW TABLE FACT:
    3 symbols, made from a 4-symbol step and a 3-symbol original. It is no shorter than the shorter parent, so v1 stored it
    as a STEP, which never feeds the cells. Yet new table facts are what the cells need: they raise the degree toward the
    sqrt(p) threshold of the move dynamics (THEORY.md P1).
(2) D7 dropped EVERY step that could not reduce at once, whenever room was short. Memory filled, emptied and filled again; no
    step lived longer than one derivation round, so chains of steps never formed.
(3) DERIVED facts were never removable. A small problem (40 originals, room 160) filled up with permanent reductions, and no
    better reduction could ever enter.

THE BODY (continuous half; owns every number, decides nothing)
As v1:
- fact cells are ORIGINAL (data; never removed; feed the cells), DERIVED (feed the cells) or STEP (never feed the cells);
- partner = v2's rule (among the 10 facts sharing most symbols, the one whose combination r is SHORTEST and not held);
- B = the longest original + 2 symbols;
- ROOM means derived + steps < 4 x the originals.
New in the body:
- AGE. Every step counts the derivation rounds since it was stored. The count resets to 0 whenever the step is the f or the g
  of a stored reduction (DERIVE or SWAP). H = 4 rounds.
- The bound B merges into NOVEL (WITHIN is gone). A result outside B is "not novel", and a reduction is always inside B.

Acts:
  FOLLOW   nothing (not a fact cell)
  HOLD     nothing changes
  DERIVE   r is stored as a DERIVED fact (feeds the cells)
  STEP     r is stored as a STEP (never feeds the cells)
  FLAG     f and g are marked CONFLICTING (never combined again; their symbols never lock)
  SWAP     f (a STEP or a DERIVED fact, never an ORIGINAL) is removed and r stored as a DERIVED fact
  DROP     f (a STEP) is removed

THE EIGHT MEASURED FACTS (bits), for one fact cell f and its partner g at one derivation round
  bit 0 FACT       this dot is a fact cell
  bit 1 REMOVABLE  f is a STEP or a DERIVED fact (not an ORIGINAL)
  bit 2 REDUCED    r is shorter than the SHORTER of f and g, OR r has no more symbols than the SHORTEST ORIGINAL fact
                   (a fact as short as the data, e.g. a new table fact, is a reduction)
  bit 3 STALE      f is a STEP whose AGE >= H (an ORIGINAL or DERIVED fact is never stale)
  bit 4 NOVEL      r is not already held (nor its negation), not empty, its coefficients are in {-1, +1}, and it has at most
                   B symbols
  bit 5 CONFLICT   r holds only two answer symbols with opposite coefficients: it says two different answers are the same
  bit 6 ROOM       derived facts + steps < 4 x the originals
  bit 7 PROTECTED  f or g belongs to an old, finished skill (routing law)

Body facts:
- Without a partner, REDUCED, NOVEL and CONFLICT are 0.
- STALE => REMOVABLE (only steps are stale).
- CONFLICT => REDUCED (a 2-symbol r is no longer than any original of 2 or more symbols).
You may propose replacing up to two bits if you can argue they carry more information. Every bit must stay measurable from
coefficients, lengths, overlaps, the answer symbols, counts, the cell kind, the age and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 DERIVE, 3 STEP, 4 FLAG, 5 SWAP, 6 DROP. Every act must stay in 0..6 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
D1 Gate: ~FACT -> FOLLOW on every word.
D2 Owned is absolute: FACT & PROTECTED -> HOLD, whatever any other bit says.
D3 Contradiction is flagged, never stored: FACT & CONFLICT & ~PROTECTED -> FLAG.
D4 A reduction with room is derived: FACT & NOVEL & REDUCED & ROOM & ~CONFLICT & ~PROTECTED -> DERIVE.
D5 A reduction without room takes the place of a removable fact: FACT & REMOVABLE & NOVEL & REDUCED & ~ROOM & ~CONFLICT
   & ~PROTECTED -> SWAP.
D6 Growth needs room: FACT & NOVEL & ~REDUCED & ROOM & ~CONFLICT & ~PROTECTED -> STEP.
D7 Without room, only a STALE step that cannot reduce is dropped: FACT & STALE & ~ROOM & ~(NOVEL & REDUCED) & ~CONFLICT
   & ~PROTECTED -> DROP.
D8 Everything else holds. In particular:
   - an ORIGINAL is never removed;
   - a DERIVED fact is removed only by SWAP, for a reduction;
   - a young step is never dropped;
   - an original without room holds even with a reduction.
D9 Safety, prove all:
   - DERIVE and SWAP only with NOVEL & REDUCED;
   - STEP only with NOVEL & ROOM & ~REDUCED;
   - SWAP only on REMOVABLE & ~ROOM;
   - DROP only on STALE & ~ROOM;
   - so derived facts + steps never grow without ROOM;
   - FLAG only with CONFLICT;
   - nothing but HOLD on PROTECTED.
   State exactly what ROOM switches.
D10 Inert where stated, each proven by the flip test:
   - every bit but FACT is ignored when ~FACT;
   - everything but PROTECTED is ignored on a PROTECTED fact;
   - REMOVABLE, REDUCED, STALE, NOVEL and ROOM are ignored on CONFLICT;
   - STALE is ignored when ROOM;
   - REMOVABLE is ignored when ROOM.
D11 State your priority order and why. In particular:
   - why a data-length fact counts as a reduction;
   - why a step must be given H rounds before it can be dropped (one-round steps never chain);
   - why a derived fact may give way only to a reduction;
   - why CONFLICT stays above every way of storing.

WHAT SUCCESS MEANS (fixed before any run; FRESH seeds; the jar = structure law v3 + v2's partner rule + THIS law + the twin
guard; at most 3,000 rounds or 10 minutes per twin). These are the same targets as v1:
Z1 mod 307 from mean degree 12: >= 90% right, <= 2% wrong on 2 of 3 seeds.
Z2 mod 997 from mean degree 15: >= 90% right, <= 2% wrong on 2 of 3 seeds.
Z3 Addition 0..99 from 600 facts: >= 90% right, <= 2% wrong on 2 of 3 seeds.
Z4 20-bit parity from 40 strings at ROOM 4x: >= 90% right on 2 of 3 seeds.
Z5 No harm:
   - parity 14 / 20 / 30, 8-digit sums, mod 97 / 997 at 30p: >= 90%;
   - 20-bit parity from 1,000 strings in fewer rounds than combination v2;
   - the 12-skill stream: >= 9 of 11.
Z6 mod 307 from degree 3: <= 2% wrong.
Z7 derived facts + steps never exceed 4 x the originals; steps never feed the cells; each run under 10 minutes.
Z8 A protected skill stays bit for bit.
```
