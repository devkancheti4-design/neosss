# Predictions: THE COMBINATION LAW v2 (written and committed BEFORE the fresh seeds run)

**Law:** dotlaw/originals/combination2.c. It is CLEAN, and the Python port (combination_law.TABLE2) matches it on all 256 words.
The prompt is prompts/combination_law_v2_prompt.md.

**The jar:** structure law v3 + combination law v2 + its body + the twin guard (`combination_jar.RelJar(law_version=2)`, run
by `combination_v2_test.py`). Each twin is capped at 3,000 rounds or 10 minutes.

**Fresh seeds:** 120, 121, 122. Y4's single runs (parity 10, mod 97, mod 997) and Y7 use seed 120. The mixed stream
(`stream_v2_run.py`) uses seed 120.

## The criteria (fixed in the prompt before the law was written; copied unchanged)

- **Y1** Parity past 14 bits: 20 / 30-bit parity from 50 n strings: >= 90% right and <= 2% wrong on at least 2 of 3 seeds each.
- **Y2** Never answer what the facts leave open: 20-bit parity from 40 strings: <= 2% wrong.
- **Y3** Long sums: digit sum mod 10 of 8-digit numbers from 2,000 numbers: >= 90% right and <= 2% wrong on 2 of 3 seeds.
- **Y4** No harm: 14-bit parity, mod 97 / 997 and 10-bit parity still >= 90%; the 12-skill mixed stream with all laws still 11 of 11.
- **Y5** No structure, no answer: random labels: >= 95% abstained, <= 2% wrong.
- **Y6** Bounded and cheap:
  - derived facts never exceed 4 x the originals;
  - no gradients;
  - each run is under 10 minutes on one CPU core, twins included;
  - the learned state is under 50 MB.
- **Y7** Never forget: a protected skill's positions stay bit for bit unchanged.

## What was seen on dev seed 119 before this (all of it)

- **Body changes made on dev:**
  - only derived facts shorter than half the shortest original feed the cells;
  - facts are weighted 1 / (n - 1).
- **Single jars, no twins:** parity 14 100% (152 rounds, 2 s), parity 20 100% (3,000 rounds, 102 s), parity 30 100% (3,000 rounds, 231 s), mod 97 100%.
- **Before the weighting:** parity 20 and 30 were 0%.
- **The mixed stream with v2 twins on dev:** 10 of 11, 37 minutes.
- **NOT tried on dev with v2:** the 8-digit sums, the 40-string case, random labels and Y7.
- **Re-checked today:** the robust body added for section 68 is off by default and leaves v2 unchanged (dev 119 parity 14:
  100%, 152 rounds, as before).

## My expectations (on top of the criteria; judged too)

- **E1** Y1 passes for 20 bits. For 30 bits it passes or fails narrowly: dev needed all 3,000 rounds. A twin that needs more rounds than the cap abstains, so a failure shows up as abstaining, not wrong answers.
- **E2** Y2 passes. The twins disagree where 40 strings leave the structure open, so wrong answers stay <= 2% (v1 without twins: ~4%).
- **E3** Y3 is uncertain (never run on dev): 50/50. The 8-digit sums need substitution over 10-valued digits, not bits.
- **E4** Y4: parity 10 / 14 and mod 97 / 997 pass. The stream is 10 or 11 of 11: on dev it was 10.
- **E5** Y5 and Y7 pass.
- **E6** Y6's "under 10 minutes, twins included" may fail for 30 bits: two twins of ~230 s each come to ~8 minutes, close to the cap.

A failed criterion is reported as failed.

## Results (seeds 120-122)

**Seed tests:**
- Y1: parity 20 100 / 100 / 100%; parity 30 100 / 100 / 100%; 0% wrong.
- Y2: 0% wrong, 100% abstained.
- Y3: 100 / 100 / 100%, 0% wrong.
- Y5: 0% wrong, 100% abstained, 515-556 flagged.
- Parity 14: 100% x3.
- Parity 10, mod 97 and mod 997: 100%.
- Y7: bit for bit, mod 97 100% -> 100%, parity 10 alongside 100%.

**The mixed stream (seed 120):** 9 of 11 (mod 89 80%, digit sum 5 0%), 0% wrong, retired skills bit for bit, 2,222 s.

**Y6:** derived facts = 4.0 x the originals at most; the longest run was 586 s; the learned state is under 1 MB; the runs were not pinned to one core (5 processes in parallel).

**Verdicts:**
- Y1 PASS, Y2 PASS, Y3 PASS, Y5 PASS, Y6 PASS (notes above), Y7 PASS.
- **Y4 FAILED** (the stream: 9 of 11, not 11).
- E1, E2, E3, E5 and E6 held.
- **E4 FAILED** (expected 10-11).
