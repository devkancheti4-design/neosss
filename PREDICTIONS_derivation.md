# Predictions: THE DERIVATION LAW (written and committed BEFORE the fresh seeds run)

**The law.** dotlaw/originals/derivation.c (verbatim; `derivation_paste.txt` is the paste).
- Self-check CLEAN, 0 failures, including totality over 2^32.
- The Python port (`derivation_law.py`) equals the compiled table on all 256 bytes.
- Prompt: `prompts/derivation_law_prompt.md`.

**The body** (`combination_jar.RelJar(law_version=3)`):
- fact cells are ORIGINAL, DERIVED (feed the cells) or STEP (never feed the cells);
- partner: v2's rule (among the top-10 overlaps, the shortest novel combination);
- B = the longest original + 2;
- ROOM: derived + steps < 4 x the originals;
- the cap is kept: reductions are stored first, then steps;
- v2's 1/(n-1) weights.

**Tests:** fresh seeds 150, 151, 152, with twins (`derivation_test.py`). Z5 and Z8 run on seed 150. The stream is
`STREAM_ENGINE=rel3 stream_v2_run.py 150`.

## What dev seed 119 showed before this (one jar each; all of it)

| test | right | derived | steps | what happened |
|---|---|---|---|---|
| 20-bit parity, 1,000 strings | **100%** in 514 rounds, 33 s | 4,000 | 0 | v2: 3,000 rounds, about 111 s per twin |
| 20-bit parity, 40 strings | 0% | 160 (= the cap) | 0 | permanent DERIVED reductions filled the room |
| mod 307, degree 12 | 0% | 51 | 0 at the end | 236k STEP vs 146k DROP: steps cycle |
| addition, 600 facts | 0% | 0 | 0 at the end | 105k STEP vs 72k DROP |

**Diagnosis: these are faults in MY prompt, not in the law the superoptimizer wrote.**
1. **SHORTER is measured against the shorter parent.** A new 3-symbol table fact made from a 4-symbol step and a 3-symbol
   original is therefore not a reduction. It is stored as a STEP, and steps never feed the cells. Yet new table facts are
   exactly what group tables need: they raise the degree toward the √p threshold.
2. **D7 drops every non-reducing step whenever room is short.** Memory fills, empties, and fills again; no step lives longer
   than one round, so chains of steps never form.
3. **DERIVED facts are never removed.** With room 4 x 40 = 160, permanent reductions fill memory (20-bit parity from 40).

## Predictions

- **Z1** mod 307 from degree 12: FAIL (≈ 0% right, 0% wrong).
- **Z2** mod 997 from degree 15: FAIL (≈ 0%).
- **Z3** addition from 600: FAIL (≈ 0%).
- **Z4** 20-bit parity from 40 at room 4x: FAIL (≈ 0%).
- **Z5** No harm: PASS.
  - parity 14 / 20 / 30, 8-digit sums, mod 97 / 997 at 30p: >= 90%;
  - parity 20 needs fewer rounds than v2;
  - stream: >= 9 of 11 (v2 got 9).
- **Z6** mod 307 from degree 3: PASS (<= 2% wrong).
- **Z7** PASS: derived + steps never exceed 4 x the originals; steps never feed the cells (by construction); each run under
  10 minutes.
- **Z8** PASS: the protected skill stays bit for bit.

A failed criterion is reported as failed. The prompt's criteria Z1-Z8 stand unchanged.
