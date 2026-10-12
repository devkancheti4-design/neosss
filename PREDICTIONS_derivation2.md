# Predictions: THE DERIVATION LAW v2 (written and committed BEFORE the fresh seeds run)

**The law.** dotlaw/originals/derivation2.c (verbatim; `derivation2_paste.txt` is the paste).
- Self-check CLEAN, 0 failures.
- The "STALE" reading leaves 3 self-contradictory words, none of them reachable.
- The Python port (`derivation_law.TABLE2`) equals the compiled table on all 256 bytes.
- Prompt: `prompts/derivation_law_v2_prompt.md`.

**The body** (`RelJar(law_version=4)`):
- REMOVABLE = a step or a derived fact;
- REDUCED = shorter than the shorter parent, or no longer than the shortest original;
- STALE = a step aged >= H = 4 derivation rounds (the age resets when the step is a parent of a stored reduction);
- NOVEL also requires at most B = the longest original + 2 symbols;
- SWAP removes the step or derived fact f and stores r as derived;
- everything else as law v1.

**Tests:** `LAW=4 derivation_test.py`, fresh seeds 150-152 with twins. Z5 and Z8 run on seed 150. The stream is
`STREAM_ENGINE=rel4`. Every run is limited to one thread (VECLIB/OMP = 1), matching "one core".

## What dev seed 119 showed before this (one jar each; all of it)

| test | law v1 | law v2 | how |
|---|---|---|---|
| 20-bit parity from 40 strings, room 4x | 0% | **100%** | derived facts now SWAP for better reductions |
| 20-bit parity from 1,000 | 100%, 514 rounds | 100%, 3,000 rounds, 285 s | constant swapping keeps the cells moving |
| mod 307, degree 12 | 0% | 0% | 78 derived facts against about 3,000 new table facts needed |
| addition from 600 | 0% | 2.1% | 16 derived facts |

**v1 on its own fresh seeds (section 73):** Z1, Z3, Z4 0%; Z6 0% wrong; the stream 11 of 11. 30-bit parity hit the 10-minute
twin cap (0%) while 8 other processes ran.

## Predictions

- **Z1** mod 307 from degree 12: FAIL (≈ 0%). One partner per fact per round makes new table facts far too slowly.
- **Z2** mod 997 from degree 15: FAIL.
- **Z3** addition from 600: FAIL (<= 10%).
- **Z4** 20-bit parity from 40 strings at room 4x: PASS (>= 90% right on at least 2 of 3 seeds).
- **Z5** No harm:
  - parity 14, mod 97 / 997 at 30p: PASS;
  - parity 20: >= 90%, but it will NOT need fewer rounds than combination v2 (that sub-criterion fails);
  - parity 30 and 8-digit sums: uncertain, because of the 10-minute cap;
  - stream: >= 9 of 11.
- **Z6** mod 307 from degree 3: PASS (<= 2% wrong).
- **Z7** PASS (the cap holds; steps never feed the cells).
- **Z8** PASS (bit for bit).

A failed criterion is reported as failed.

## Results (fresh seeds 150 / 151 / 152; Z5 and Z8 on seed 150; one thread per run)

| test (criterion) | combination v2 (section 69) | DERIVATION LAW v1 | DERIVATION LAW v2 |
|---|---|---|---|
| Z1 mod 307, degree 12 | 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| Z2 mod 997, degree 15 | (not run) | 0 / 0 / 0% | 0 / 0 / 0% |
| Z3 addition from 600 | 0.3% (section 71) | 0.1 / 7.2 / 5.1% | 0.4 / 21.8 / 10.9% |
| Z4 20-bit parity from 40, room 4x | 0% (abstained) | 0 / 0 / 0% | **100 / 0 / 100%** |
| Z6 mod 307, degree 3: wrong | (not run) | 0% | 0% |
| Z5 parity 14 | 100% | 100% | 100% |
| Z5 parity 20 from 1,000 | 100%, 3,000 rounds | **100%, 225-503 rounds** | 100%, 3,000 rounds (668 s) |
| Z5 parity 30 | 100% (585 s) | **0% (10-min cap)** | 100% (560 s) |
| Z5 8-digit sums | 100% (575 s) | **0% (10-min cap)** | 100% (746 s) |
| Z5 mod 97 at 30p | 100% (1 s) | 100% (324 s) | 100% (297 s) |
| Z5 mod 997 at 30p | 100% (65 s) | **0% (cap: 76-176 rounds)** | **0% (cap: 76-101 rounds)** |
| Z5 12-skill stream (seed 150) | 9 of 11 (37 min) | **11 of 11** (465 s) | **11 of 11** (937 s) |
| Z7 cap held / steps never feed the cells | - | yes / yes | yes / yes |
| Z7 under 10 min per run | - | no (par 30, digits, mod 997 hit the cap) | no (mod 997; par 20 and digits > 10 min with twins) |
| Z8 protected skill | bit for bit | **bit for bit**, 100% -> 100% | **bit for bit**, 100% -> 100% |

Every run gave 0% wrong answers, for both laws.

**Verdicts for v2:**
- Z1, Z2 FAIL, as predicted.
- **Z3 FAIL**, as predicted, but my "<= 10%" was wrong: 21.8% and 10.9% on two seeds.
- **Z4 PASS (2 of 3)**, as predicted.
- Z6 PASS, as predicted.
- **Z5 FAIL.** mod 997 at 30p hit the time cap at 0%; I predicted a pass. Parity 20 did not need fewer rounds (as predicted).
  Parity 30, the 8-digit sums, mod 97 and the stream (11 of 11) passed.
- **Z7 FAIL on time.** The cap held.
- Z8 PASS.
