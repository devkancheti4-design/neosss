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
