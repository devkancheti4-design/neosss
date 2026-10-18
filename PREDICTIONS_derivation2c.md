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

## Results (fresh seeds 170 / 171 / 172; Z5, Z8 and the stream on seed 170)

| test | before the correction (section 73) | **corrected, seeds 170 / 171 / 172** |
|---|---|---|
| Z1 mod 307 from degree 12 (1.3% of the table) | 0% | **99.4 / 98.6 / 95.5%**, 18-26 s |
| Z2 mod 997 from degree 15 (0.5%) | 0% | 0 / 0 / 0% |
| Z3 addition from 600 (6%) | 0.4-22% | **96.5 / 95.7 / 96.0%**, 41 s |
| Z4 20-bit parity from 40, room 4x | 100 / 0 / 100% | **100 / 0 / 100%**, 16-25 s |
| Z6 mod 307 from degree 3: wrong | 0% | 0% |
| Z5 parity 14 | 100%, 227 rounds | 100%, 77 rounds, 1 s |
| Z5 parity 20 from 1,000 | 100%, 3,000 rounds, 668 s | **100%, 402 rounds, 26 s** |
| Z5 parity 30 | 100%, 560 s | 100%, 166 s |
| Z5 8-digit sums | 100%, 746 s | 100%, 175 s |
| Z5 mod 97 at 30p | 100%, 297 s | 100%, 1 s |
| Z5 mod 997 at 30p | 0% (time cap) | **100%**, 417 s |
| Z5 12-skill stream (seed 170) | 11 of 11, 937 s | **11 of 11, 174 s** |
| Z8 protected skill | bit for bit | **bit for bit**, 100% -> 100% |

Every run gave 0% wrong answers.

**Verdicts:**
- **Z1 PASS (3/3).**
- **Z2 FAIL (0/3).** I gave it about 60%.
  - 5,516-7,073 new facts were derived, against about 11,600 needed.
  - The room (4 x 4,985 = 19,940) filled, with 11,549-13,057 of it held by steps. The room cap is the limit.
- **Z3 PASS (3/3).**
- **Z4 PASS (2/3).**
- **Z5 PASS:** every check, and parity 20 in fewer rounds than combination v2 (402 against 3,000).
- **Z6 PASS.**
- **Z7 FAIL on time for mod 997 at degree 15 only** (855-872 s with both twins). Every other run was under 10 minutes; the cap
  held, and steps never fed the cells.
- **Z8 PASS.**
