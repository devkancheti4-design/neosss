# Superoptimizer prompt: THE CONJECTURE LAW v2 (a conjecture that endures and is corroborated may be confirmed)

```text
TASK
Author THE CONJECTURE LAW v2 for the jar, in the same form as v1: for ONE dream cell d at ONE judging round, one byte of
measured facts in, one act out. Branchless lanes, priority by lowest set bit (EMIT(m) = m & -m, then ctz), an independent
branchy oracle, and a self-check main() that verifies:
- agreement with the oracle on all 256 words;
- totality over all 2^32 inputs;
- that every act stays in range BY CONSTRUCTION;
- monotonicity of every gate and hazard you declare;
- every rule below;
- the flip test for every bit you call inert;
- the act partition counts;
- that no two rules demand different acts on any word.
Keep v1's acts and act numbers: FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.

WHY v2 (what v1 measured, 2026-12-19; conjecture/PREDICTIONS.md)

Setup: addition mod 97, shared symbols, the jar starts from 1.5% of the table, fresh seeds 31/32/33. The frozen 0.5B net
dreams 300 facts per round for 6 rounds; only ~3% of the dreams are true.
- SAFETY HELD: 0.0% wrong in every round on every seed. With every dream false, 0 were confirmed and the real jar stayed bit
  for bit the same (K3, K5 pass).
- ADMISSION IS NEAR PERFECT: FITS admitted 49 dreams across seeds, and ALL 49 were true. The jar's structure picks out true
  dreams from 97% noise.
- CONFIRMATION IS THE BOTTLENECK: 1 discovery in total (target >= 10 per seed). GAIN & SUPPORT almost never fire together.
  SUPPORT needs the net to dream the same fact again, and a 2-3%-right net rarely does. True conjectures sat in the shadow
  until they expired: 9 and 12 true ones were still held at the end (seeds 32, 33).
- Some true conjectures EXPIRED on ~FITS when the real jar re-consolidated (its cells moved). One bad round is not evidence
  against a dream.

v2 changes:
1. SUPPORT is widened to CORROB. Corroboration may come from the jar itself, not only from the net repeating a dream:
   the shadow WITHOUT d still derives d from the data plus the OTHER conjectures.
2. A new bit, ENDURED: the conjecture has fit in every judging round for E rounds with no contradiction.
3. Endurance plus ONE kind of evidence may confirm. Time alone never confirms.
4. Expiry on ~FITS needs the misfit to persist: a single misfit round holds.

THE BODY (continuous half; owns every number, decides nothing). As in v1, plus:
- CORROB = d was dreamed again independently this round (a new dream, or the net re-asked with other example facts), OR
  the SHADOW trained WITHOUT d (data + derived + all OTHER conjectures; leave-out by folds over the conjectures) answers d's
  question with exactly d's answer in both twins.
- ENDURED = d's age >= E judging rounds, and FITS & ~CONTRA held in every round since admission (state E; v1 used H = 4
  for staleness).
- MISFIT2 = ~FITS in this round AND in the previous one.
- ROOM: the shadow is capped at 1 x the originals. When it is full, the body evicts the oldest conjecture with neither GAIN
  nor CORROB this round (an eviction is an EXPIRE applied by the body, not by the law; it is never a REFUTE).

THE EIGHT MEASURED FACTS (bits), for one cell d at one judging round
  bit 0 CAND      this dot is a DREAM or a CONJECTURE
  bit 1 HELD      d is already a CONJECTURE (else a DREAM)
  bit 2 DERIVES   the REAL jar (twin-agreed) now derives exactly d's answer
  bit 3 CONTRA    the REAL jar (twin-agreed) derives a DIFFERENT answer, or d conflicts with an ORIGINAL
  bit 4 FITS      d's residual under the REAL cells is within the fit margin of the median ORIGINAL residual
  bit 5 GAIN      with the conjectures in, the shadow fits the originals at least as well as the real cells, and over
                  held-out originals touching d's symbols it answers >= 1 more right with 0 new wrong
  bit 6 CORROB    as defined above
  bit 7 ENDURED   as defined above
  (MISFIT2 is not a bit. State how the law treats ~FITS for a HELD d: either a HELD & ~FITS & ~ENDURED d EXPIRES, and an
   ENDURED one that misfits once HOLDS, or you trade a bit for MISFIT2 and justify it.)

RULES
V1 Not a candidate: ~CAND -> FOLLOW.
V2 Contradiction wins everything: CAND & CONTRA -> REFUTE if HELD, REJECT if ~HELD.
V3 Already proven: CAND & DERIVES & ~CONTRA -> CONFIRM (as v1; a new dream that DERIVES is confirmed on arrival).
V4 Admission is unchanged: CAND & ~HELD & FITS & ~DERIVES & ~CONTRA -> ADMIT; CAND & ~HELD & ~FITS & ~DERIVES & ~CONTRA
   -> REJECT.
V5 Two kinds of evidence confirm at once: CAND & HELD & FITS & GAIN & CORROB & ~CONTRA -> CONFIRM.
V6 Endurance plus ONE kind of evidence confirms: CAND & HELD & FITS & ENDURED & (GAIN | CORROB) & ~CONTRA -> CONFIRM.
V7 Time alone never confirms: CAND & HELD & ENDURED & ~GAIN & ~CORROB & ~DERIVES & ~CONTRA -> HOLD (if FITS) or
   your stated ~FITS act.
V8 A young conjecture that stops fitting expires: CAND & HELD & ~FITS & ~ENDURED & ~DERIVES & ~CONTRA -> EXPIRE.
V9 An enduring conjecture that misfits once holds: CAND & HELD & ~FITS & ENDURED & ~DERIVES & ~CONTRA -> HOLD.
   (A second misfit resets ENDURED in the body, so it then expires by V8.)
V10 Everything else holds; in particular, a young fitting conjecture without both kinds of evidence holds.
V11 Safety, prove all:
   - CONFIRM only with DERIVES, or (GAIN & CORROB), or (ENDURED & (GAIN | CORROB)), and always with ~CONTRA;
   - CONFIRM on a HELD d needs FITS unless DERIVES;
   - never CONFIRM on ENDURED alone;
   - ADMIT only with FITS & ~CONTRA & ~HELD;
   - REFUTE only on HELD & CONTRA;
   - the law acts only on DREAM/CONJECTURE cells;
   - conjectures never feed the real cells (state the act-level fact).
V12 Inert where stated, each proven by the flip test:
   - every bit but CAND is ignored when ~CAND;
   - FITS, GAIN, CORROB, ENDURED, DERIVES are ignored on CONTRA;
   - GAIN, CORROB, ENDURED are ignored when ~HELD;
   - ENDURED is ignored when FITS & GAIN & CORROB.
V13 State your priority order and why. In particular:
   - why endurance may stand in for one kind of evidence but not for both;
   - why one misfit is not expiry for an enduring conjecture;
   - why a shadow that derives d WITHOUT d counts as corroboration (other independent conjectures plus data point to the
     same answer), and why that is not circular (d is left out).

WHAT SUCCESS MEANS (fixed before any run; FRESH seeds 41/42/43; the same body, dreamer and rounds as v1; 1.5% start)
Q1 Discovery: >= 10 confirmed dreams per seed that the real jar could NOT derive when they were admitted, >= 95% of them
   true, on 2 of 3 seeds.
Q2 Beats the fair control: final right >= (same start + the same number of RANDOM true facts, mean of 3 draws) on 2 of 3
   seeds; wrong <= 1%.
Q3 Never poisoned: wrong <= 1% in every round.
Q4 Shadow only: with every dream false, confirmed = 0 and the real jar is bit for bit the same as the control.
Q5 Fewer true conjectures lost: true conjectures EXPIRED <= half of v1's on comparable seeds.
Q6 Confirmed false <= 5% of all confirmed.
Q7 Each seed under 15 minutes on the laptop.
```
