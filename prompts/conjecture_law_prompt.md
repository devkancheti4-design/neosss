# Superoptimizer prompt: THE CONJECTURE LAW (hold a dream you cannot prove yet; confirm or refute it later)

```text
TASK
Author THE CONJECTURE LAW for the jar, in the same form as the other laws: for ONE dream cell d (a fact the net dreamed,
not given as data) at ONE judging round, one byte of measured facts in, one act out. Branchless lanes, priority by lowest
set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies:
- agreement with the oracle on all 256 words;
- totality over all 2^32 inputs;
- that every act stays in range BY CONSTRUCTION;
- monotonicity of every gate and hazard you declare;
- every rule below;
- the flip test for every bit you call inert;
- the act partition counts;
- that no two rules demand different acts on any word.

WHY THIS LAW (what the goal-dreaming tests showed, 2026-12-19)

Structured hallucination: a frozen net dreams candidate facts toward an open goal, and the jar judges them.
Test: addition mod 97, shared symbols, the jar starts from 1.5% of the table (141 facts, 50.2% right, 0% wrong). Each round
the net dreams 300 facts, of which only 2-3% are true.
- Rule used: keep a dream only if the jar ALREADY derives the same answer. Result: 24 of 24 kept were true, 0% wrong, and
  the jar grew from 50.2% to 74-81% right.
- Fair control: the same start plus 24 RANDOM true facts reached 62-95% (mean ~83%).
- So the dreams added no more than random true facts. The jar keeps only what it can already prove, so a dream never
  brings knowledge the jar could not reach alone.
- The opposite rule (feed every dream in, and let the robust body set aside what does not fit) failed: 97% false dreams
  swamped the true facts, and wrong rose to 4%.

Missing: a way to hold a dream the jar CANNOT yet derive, but that FITS its current structure, as a CONJECTURE.
- A conjecture is tried in a SHADOW: it never touches the originals or the locked cells.
- It is PROMOTED to a fact only when later evidence confirms it.
- It is REFUTED when the jar derives a different answer or it conflicts with data.
- It EXPIRES when it neither earns support nor fits.
Discovery means a dream that is unprovable today and true tomorrow.

THE BODY (continuous half; owns every number, decides nothing)

Fact kinds:
- ORIGINAL: the data; never removed, always feeds the cells.
- DERIVED: a reduction (derivation law); feeds the cells.
- CONJECTURE: a held dream; feeds ONLY the shadow cells, never the real ones.
- DREAM: a new candidate from the net, not yet judged.

The SHADOW is a copy of the cells that moves (structure law v3) on ORIGINAL + DERIVED + CONJECTURE facts. The real cells
move on ORIGINAL + DERIVED only. Nothing locks because of a conjecture.

Every 25 consolidation rounds there is a JUDGING ROUND. For each DREAM or CONJECTURE cell d the body measures the byte, and
all acts apply at once.

Definitions the body uses:
- FIT: the residual of d under the REAL cells is within the fit margin of the median ORIGINAL residual.
- GAIN: with the conjectures in, the shadow fits the ORIGINALS at least as well as the real cells do (median residual not
  higher), and it answers at least 1 more held-out original correctly with no new wrong answer on any original (leave-one-out
  over the originals of d's symbols).
- SUPPORT: d was dreamed again independently in a later round (another prompt, or another twin dreamer), or another held
  conjecture combines with d into an ORIGINAL or DERIVED fact.
- AGE: judging rounds since d was admitted.

Acts:
  FOLLOW    nothing (not a dream or conjecture cell)
  HOLD      nothing changes
  ADMIT     a DREAM becomes a CONJECTURE (enters the shadow only)
  REJECT    a DREAM is discarded (never admitted)
  CONFIRM   a CONJECTURE becomes a DERIVED fact (feeds the real cells)
  REFUTE    a CONJECTURE is removed and marked FALSE (the same dream is never admitted again)
  EXPIRE    a CONJECTURE is removed (no evidence either way; it may be admitted again later)

THE EIGHT MEASURED FACTS (bits), for one cell d at one judging round
  bit 0 CAND       this dot is a DREAM or a CONJECTURE
  bit 1 HELD       d is already a CONJECTURE (else a DREAM)
  bit 2 DERIVES    the REAL jar (twin-agreed) now derives exactly d's answer
  bit 3 CONTRA     the REAL jar (twin-agreed) derives a DIFFERENT answer, or d conflicts with an ORIGINAL (two different
                   answers made equal)
  bit 4 FITS       FIT holds (defined above)
  bit 5 GAIN       GAIN holds for the shadow with d in (defined above)
  bit 6 SUPPORT    SUPPORT holds (defined above)
  bit 7 STALE      AGE >= H judging rounds (state H and why) and still no CONFIRM

ROOM is NOT a bit: conjectures are capped at 1 x the originals, and the body admits the best-fitting dreams first. State
whether your law needs ROOM; if it does, replace a bit and justify the trade.

RULES
C1 Not a candidate: ~CAND -> FOLLOW, whatever any other bit says.
C2 Contradiction wins everything: CAND & CONTRA -> REJECT if ~HELD, REFUTE if HELD.
C3 Already proven: CAND & DERIVES & ~CONTRA -> CONFIRM if HELD; ADMIT is not enough for a DREAM the jar already derives, so it
   is stored at once. State the act you choose for a ~HELD dream that DERIVES, and why (a new act is NOT allowed; pick ADMIT
   or CONFIRM-on-arrival and prove the consequences).
C4 A dream that fits is admitted: CAND & ~HELD & FITS & ~DERIVES & ~CONTRA -> ADMIT.
C5 A dream that does not fit is rejected: CAND & ~HELD & ~FITS & ~DERIVES & ~CONTRA -> REJECT.
C6 A conjecture is confirmed by GAIN together with SUPPORT: CAND & HELD & GAIN & SUPPORT & ~CONTRA -> CONFIRM.
   GAIN alone or SUPPORT alone is not enough; state why (one lucky shadow move, one repeated wrong dream).
C7 A stale conjecture without evidence expires: CAND & HELD & STALE & ~(GAIN & SUPPORT) & ~DERIVES & ~CONTRA -> EXPIRE.
C8 A held conjecture that stops fitting expires early: CAND & HELD & ~FITS & ~DERIVES & ~CONTRA -> EXPIRE.
C9 Everything else holds; in particular a young conjecture that fits, waiting for evidence, holds.
C10 Safety, prove all:
   - CONFIRM only with (DERIVES or (GAIN & SUPPORT)) and ~CONTRA;
   - ADMIT only with FITS & ~CONTRA;
   - nothing is stored as a fact from a dream with CONTRA;
   - REFUTE only on HELD & CONTRA;
   - an ORIGINAL or DERIVED fact is never removed by this law (it only acts on DREAM/CONJECTURE cells);
   - conjectures never feed the real cells (state the act-level fact that guarantees it).
C11 Inert where stated, each proven by the flip test:
   - every bit but CAND is ignored when ~CAND;
   - FITS, GAIN, SUPPORT, STALE, DERIVES are ignored on CONTRA;
   - GAIN, SUPPORT, STALE are ignored when ~HELD;
   - STALE is ignored when GAIN & SUPPORT.
C12 State your priority order and why: why CONTRA sits above CONFIRM, why a conjecture needs two kinds of evidence, why
    expiry is not refutation (a dream with no evidence yet may be true).

WHAT SUCCESS MEANS (fixed before any run; FRESH seeds; the jar = structure law v3 + derivation law v2 (corrected) + THIS law
+ the twin guard; the dreamer = frozen Qwen2.5-Coder-0.5B, 300 dreams per round, 6 rounds)
K1 Discovery: addition mod 97 from 1.5% (141 facts), shared symbols. At least 10 confirmed dreams per seed that the real jar
   could NOT derive when they were admitted, and >= 95% of all confirmed dreams true, on 2 of 3 seeds.
K2 Beats the fair control: final right >= (same start + the same number of RANDOM true facts) on 2 of 3 seeds, mean of
   3 random draws per seed; wrong <= 1%.
K3 Never poisoned: wrong <= 1% in every round, even though >= 95% of the dreams are false.
K4 No harm: mod 97 from 2% stays >= 97% right; the 12-skill stream >= 9 of 11; derivation law targets Z1-Z3 hold.
K5 Shadow only: with every dream false (random answers), confirmed facts = 0 and the real jar ends bit for bit the same as
   the control.
K6 A protected skill stays bit for bit.
K7 Each run under 10 minutes on the laptop.
```
