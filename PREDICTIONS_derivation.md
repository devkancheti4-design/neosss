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

## Results (fresh seeds 150 / 151 / 152; Z5 and Z8 on seed 150)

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

**Verdicts for v1:**
- Z1, Z2, Z3, Z4 FAIL, as predicted.
- Z6 PASS and Z8 PASS, as predicted.
- **Z5 FAIL.** I predicted a pass. 30-bit parity, the 8-digit sums and mod 997 at 30p all hit the 10-minute twin cap
  (several runs shared the machine). The stream (11 of 11) and parity 20 in fewer rounds both passed.
- **Z7 FAIL on time.** The cap held, and steps never fed the cells.
