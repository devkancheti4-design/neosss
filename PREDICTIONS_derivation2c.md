# Predictions: THE DERIVATION LAW v2, CORRECTED BODY (written and committed BEFORE the fresh seeds run)

**The law is unchanged** (dotlaw/originals/derivation2.c). Two body corrections follow from the investigation (RESEARCH 74):
1. **REDUCED is measured against the TYPICAL (median) original length**, not the shortest. Group tables contain facts like
   a + 0 = a, which reduce to "θ_0 = 0" (1 symbol). That hid every new table fact as a step.
2. **Deriving stops once every cell of the facts is locked.** Before, the deriving never stopped, and the rounds slowed to
   120 s on mod 997.

`RelJar(law_version=4)` with `reduced_len = "median"` and `stop_when_locked = True` (`CORRECTED=1 LAW=4
derivation_test.py`; stream engine `rel4c`). One thread per run.

**Seeds and criteria.** FRESH seeds 170, 171, 172, with twins. Z5 and Z8 run on seed 170, and the stream on seed 170.
Criteria Z1-Z8 are unchanged from the prompt.

## What dev seed 119 showed before this (one jar each; all of it)

| test | law v2 as tested (section 73) | corrected |
|---|---|---|
| mod 307, degree 12 | 0% | **100%**, 302 rounds, 5 s |
| addition from 600 | 2.1% | **98.5%**, 20 s |
| 20-bit parity from 40, room 4x | 100% | 100%, 8 s |
| mod 97 at 30p | 100%, 297 s | 100%, 52 rounds, 0.3 s |
| mod 997 at 30p | 0% (time cap) | **100%**, 102 rounds, 196 s |

All of these had 0% wrong. Not run on dev: mod 997 at degree 15, parity 14 / 20 / 30, the 8-digit sums, the stream, and Z8.

## Predictions

- **Z1** mod 307 from degree 12: PASS (>= 90% right, <= 2% wrong on at least 2 of 3 seeds).
- **Z2** mod 997 from degree 15: PASS more likely than not (about 60%).
  - Reaching the dynamics threshold of degree ~50 needs about 11,600 new table facts. The room is 4 x 4,985 = 19,940.
- **Z3** addition from 600: PASS.
- **Z4** 20-bit parity from 40 at room 4x: PASS (at least 2 of 3).
- **Z5** No harm:
  - parity 14 / 20 / 30, 8-digit sums, mod 97 / 997 at 30p: >= 90%;
  - the stream: >= 9 of 11;
  - "parity 20 in fewer rounds than combination v2": uncertain.
- **Z6** mod 307 from degree 3: <= 2% wrong.
- **Z7** The cap holds and steps never feed the cells: PASS. Under 10 minutes with both twins: PASS for the group tables and
  mod 997 at 30p (about 400 s); it may FAIL for the 8-digit sums (746 s before the correction).
- **Z8** The protected skill stays bit for bit: PASS.

A failed prediction is reported as failed.
