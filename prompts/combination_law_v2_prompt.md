# Superoptimizer prompt: THE COMBINATION LAW v2 (substitution, replacement, and answers only when the facts decide them)

```text
TASK
Author THE COMBINATION LAW v2 for the jar, in the same form as v1 and the other laws: for ONE fact cell f (and the partner
g the body pairs with it) at ONE derivation round, one byte of measured facts in, one act out. Branchless lanes, priority
by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies:
agreement with the oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION
(no free rung whose value could leave the range), monotonicity of every gate and hazard you declare, every rule below, the
flip test for every bit you call inert, the act partition counts, and that no two rules demand different acts on any word.

WHAT THE JAR DID WITH v1 (why v2 is needed)
v1 (a fact cell is a relation sum c_s theta_s = 0 with +-1 coefficients; each fact pairs with the fact sharing most symbols;
DERIVE r = f -/+ g when it CANCELS, is SHORTER than the SHORTER of f and g, NOVEL and within ROOM; FLAG a combination that
says two different answers are the same) broke the averaging barrier:
  14-bit parity from 4% of the strings      100% on 3 of 3 fresh seeds, 0% wrong (without combination: 0%; backprop ~50%)
                                            every bit got its 4-symbol fact "flipping bit i flips the answer"
  all laws together (lifetime + combining small jars + structure v3 + routing), a stream of 12 mixed skills through 6 slots:
                                            11 of 11 real skills on 3 of 3 seeds, 0% wrong (without combination 7-9)
But it stalled beyond, and once it answered wrong:
  20 / 30-bit parity (50 n strings)         0% (abstained). At 20 bits only 14 of 20 bits got their flip fact; 770 derived
                                            facts say "flipping bits i AND j together keeps the answer". Combining one with
                                            bit i's flip fact gives bit j's flip fact (4 symbols): the SUBSTITUTION step of
                                            elimination. v1's SHORTER (shorter than the SHORTER parent, 4) forbids it.
  8-digit sums mod 10 (2,000 numbers)       0% (abstained), the same stall.
  20-bit parity from 40 strings             ~4% right and ~4% WRONG: the facts do not determine the structure, the cells
                                            locked on one of many structures that fit them, and nothing told the jar that its
                                            solution was not unique. (The only time the jar has answered wrong above 2%.)
  v1's own note: PARTNER and CANCELS are inert on reachable words; their two slots are free.
v2 must (1) allow SUBSTITUTION: a combination that reduces the LONGER fact, or that is no longer than the shorter one, is
progress; (2) keep memory bounded without blocking progress: when there is no room, a new short fact REPLACES a derived one;
(3) together with the body's twin guard below, never answer what the facts do not decide.

THE BODY (continuous half; owns every number, decides nothing)
As v1: a FACT CELL holds a relation (symbol -> coefficient in {-1, +1}), a DERIVED flag and its LENGTH; the structure law v3
uses every fact cell; a DERIVATION ROUND every 25 consolidation rounds; flagged facts are never combined and their symbols
never lock. Two body changes:
 - PARTNER: for each fact f the body takes the 10 fact cells sharing most symbols with f, forms each combination (the
   difference or the sum, whichever cancels more, coefficients staying in {-1, +1}), and names as partner g the one whose
   combination r is SHORTEST and not already held (ties: lowest index); if none, f has no partner (every combination bit 0).
 - THE TWIN GUARD (answering; never a law act): every small jar is learned TWICE, by two TWINS that start from independent
   random positions on the same facts (and derive their own facts). An unseen question is answered only when both twins
   answer it (every part LOCKED in both, landing in both) and give the SAME whole. If the facts determine the structure,
   twins agree on every question (they may sit on different but equivalent positions); if they do not, twins disagree on
   the questions the facts leave open, and the jar abstains there.
In a derivation round the body measures the byte for every fact cell and applies the acts at once:
  FOLLOW   nothing (not a fact cell)
  HOLD     nothing changes
  DERIVE   r is stored as a new derived fact cell
  FLAG     f and g are marked CONFLICTING (never combined again; their symbols never lock)
  REPLACE  r takes f's place: f (a DERIVED fact) is removed and r stored (the count of derived facts does not change)
ROOM: derived facts are fewer than 4 times the originals.

THE EIGHT MEASURED FACTS (bits), for one fact cell f and its partner g at one derivation round
  bit 0 FACT       this dot is a fact cell
  bit 1 DERIVED    f is a derived fact (an original fact is never replaced)
  bit 2 REDUCES    r is shorter than the LONGER of f and g (one fact is reduced: the elimination step)
  bit 3 SHORT      r is no longer than the SHORTER of f and g (a substitution that keeps the short length, or better)
  bit 4 NOVEL      r is not already held (nor its negation) and r is not empty
  bit 5 CONFLICT   r holds only two answer symbols, with opposite coefficients: it says two different answers are the same
  bit 6 ROOM       derived facts are fewer than 4 times the originals
  bit 7 PROTECTED  f or g belongs to an old, finished skill (routing law)
Body facts: without a partner, REDUCES, SHORT, NOVEL and CONFLICT are 0; CONFLICT => SHORT (a 2-symbol r is never longer
than either parent).
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay measurable from
coefficients, lengths, symbol overlaps, the answer symbols, counts, the derived flag and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 DERIVE, 3 FLAG, 4 REPLACE. Every act must stay in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
D1 Gate: ~FACT -> FOLLOW on every word.
D2 Owned is absolute: FACT & PROTECTED -> HOLD, whatever any other bit says.
D3 Contradiction is flagged, never derived or stored: FACT & CONFLICT & ~PROTECTED -> FLAG.
D4 Progress is derived while there is room: FACT & ~CONFLICT & NOVEL & ROOM & (REDUCES | SHORT) & ~PROTECTED -> DERIVE.
D5 Without room, a short new fact replaces a derived one: FACT & DERIVED & ~CONFLICT & NOVEL & ~ROOM & SHORT & ~PROTECTED
   -> REPLACE.
D6 Everything else holds: no progress, a duplicate, no room for a fact that is not short, or an original fact without room.
D7 Safety, prove all: no DERIVE or REPLACE on CONFLICT; no DERIVE without NOVEL & ROOM & (REDUCES | SHORT); no REPLACE without
   DERIVED & NOVEL & SHORT & ~ROOM (an original fact is never replaced); no FLAG without CONFLICT; nothing but HOLD on a
   PROTECTED fact; ROOM never causes FLAG or REPLACE to become DERIVE wrongly (state exactly what ROOM switches).
D8 Inert where stated: every fact but FACT is ignored when ~FACT; DERIVED is ignored when ROOM (it matters only for
   REPLACE); REDUCES is ignored when ~ROOM (only SHORT may replace); everything but PROTECTED is ignored on a PROTECTED fact;
   ROOM, DERIVED, REDUCES, SHORT and NOVEL are ignored on CONFLICT. Prove each by the flip test.
D9 State your priority order and why; in particular why REDUCES alone is enough to derive (elimination reduces the longer
   fact even when the result is longer than the shorter one), why only SHORT may REPLACE (memory must only ever trade a
   derived fact for one no longer than the short parent), why an original fact is never replaced (it is data), and why
   CONFLICT stays above every way of storing a fact.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this; FRESH seeds; the combining jar =
structure law v3 + this law + the twin guard; backprop and v1 as before)
Y1 Parity past 14 bits: 20 / 30-bit parity from 50 n strings: >= 90% right and <= 2% wrong on at least 2 of 3 seeds each.
   (v1: 0%; backprop ~50%)
Y2 Never answer what the facts leave open: 20-bit parity from 40 strings: <= 2% wrong (abstaining is right here).
   (v1: ~4% wrong)
Y3 Long sums: digit sum mod 10 of 8-digit numbers from 2,000 numbers: >= 90% right, <= 2% wrong, on 2 of 3 seeds. (v1: 0%)
Y4 No harm: 14-bit parity, mod 97 / 997, 10-bit parity still >= 90%; the 12-skill mixed stream with all laws still 11 of 11.
Y5 No structure, no answer: random labels: flagged, nothing locks, >= 95% abstained, <= 2% wrong.
Y6 Bounded and cheap: derived facts never exceed 4 x the originals (REPLACE keeps the cap); no gradients; each run under 10
   minutes on one CPU core (twins included); the learned state under 50 MB.
Y7 Never forget: facts of a protected skill are never combined or replaced; its positions stay bit for bit unchanged.
```
