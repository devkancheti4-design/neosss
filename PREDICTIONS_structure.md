# THE STRUCTURE LAW: predictions (written before the first run of structure_test.py)

The law: dotlaw/originals/structure.c (verbatim from the user's superoptimizer), compiled with -Werror, self-check CLEAN
(0 checks failed, totality over 2^32 inputs); Python port structure_law.py equal to the compiled C on all 256 bytes.
The body is built exactly as prompts/structure_law_prompt.md specifies (m = 16 phases, MOVE half way to the consensus,
FITS <= 0.05, AGREE >= 0.9, IMPROVING >= 0.01, STUCK 5 rounds, <= 200 rounds per batch, answer only when every part is
LOCKED and the composition LANDS at mean cosine >= 0.9). Each skill's facts arrive as ONE batch. 5 seeds.
A flaw I see in MY body before running: the trivial position (every symbol at the same phases) also has zero residual
(0 + 0 = 0; in parity "even" and "odd" coincide), and nothing in the body keeps the symbols apart. If all 16 coordinates
collapse there, every composition lands on every whole and the jar answers wrong; if at least one coordinate settles on
a true structure (theta_x = 2 pi k x / 97 with k != 0; parity: "bit is 1" = "bit is 0" + pi), the true whole is the
closest and the answers are right.

| test | prediction |
|---|---|
| T1 a + b mod 97, half learned, other half answered | uncertain: >= 90% right if no seed collapses fully; I expect 2-4 of 5 seeds to reach >= 90% |
| T2 10-bit parity, half learned | lower than T1 (10 parts per fact, more frustrated); <= 2 of 5 seeds >= 90% |
| T3 a + b mod 97 from 20% | below T1 |
| T4 random wholes: <= 5% of cells lock, >= 95% abstain; unseen symbol: 100% abstain | right (the law cannot LOCK without FITS) |
| T5 skill 1's locked positions bit for bit unchanged after mod 89 | right (PROTECTED -> HOLD, by the law) |
| T6 <= 1/10 of the MLP's multiply-adds, <= 60 s, <= 1 MB | right |
| wrong answers | whenever a seed collapses, far above 2% |

## Results (structure_results.json, structure_mlp20_results.json; 11 s for all tests)
- T1 a + b mod 97, half learned: seeds 1-4 100% right, 0% wrong (12-14 rounds, 0.1 s); seed 0 72.4% right, 0% wrong,
  27.6% abstained (7 of 97 cells never locked). 4 of 5 seeds >= 90%: inside the predicted 2-4. Verified: no fact shared
  between halves; every coordinate settled on theta_x = 2 pi k x / 97 with k != 0 (seed 1: k = 51, 28, 91, 45, mean cos
  0.998-0.9998), the Fourier structure backprop networks find when they "grok"; held-out residual 0.007. No collapse.
- T2 parity: 0 cells locked, 100% abstained, 0% wrong on all seeds (predicted <= 2 of 5 >= 90%: right, but by abstaining).
- T3 mod 97 from 20%: 100 / 100 / 100 / 98.1 / 100% right, 0% wrong - WRONG prediction (better than T1, not worse).
  Backprop MLP on the same 20%: 0.0% on 3 seeds (memorizes, never generalizes in 5,000 steps).
- T4: random wholes 0% locked, 0% answered; unseen symbol 100% abstained - right.
- T5: skill 1 positions bit for bit unchanged after mod 89, its accuracy unchanged, skill 2 100% - right.
- T6: 9.0e7 operations (MLP 4.7e12 multiply-adds: 52,000x fewer), 0.3 s, 12 KB - right.
- Wrong answers: 0.0% in every test and seed (predicted far above 2% if a seed collapsed; none did).

# Body version 2 (the user: "fix parity and test again"): predictions, written before its run
Changes (the law unchanged): MOVE 0.5 / (cells in a fact) of the way; STUCK = no new best mean residual for 5 rounds;
at most 1,000 rounds. Same tests, same seeds.
| test | prediction |
|---|---|
| T2 parity | >= 90% right, <= 2% wrong on at least 3 of 5 seeds |
| T1 / T3 mod 97 | still >= 90% on at least 4 of 5 seeds, more rounds than version 1 (about 3x smaller steps) |
| T1 seed 0 | its 7 unlocked cells now reseed or settle: >= 90% |
| T4, T5, T6 | unchanged: nothing locks without structure; skill 1 bit for bit; cost under 1/1,000 of the MLP |

## Body version 2 results (structure_results_v2.json)
T1 99.7 / 100 / 94.9 / 100 / 100% right, 0% wrong (5 of 5 >= 90%: right; seed 0 fixed: right); T3 99.6 / 85.8 / 90.7 /
93.3 / 93.4% (lower than version 1); T2 parity 0 / 0 / 40.8 / 79.5 / 0% right, 0% wrong (WRONG: predicted >= 90% on 3).
Diagnosis: parity's structure WAS found on every seed (7-11 of 16 coordinates where every bit flips by exactly pi); the
mean residual fell from 1.0 to 0.048-0.055 and stayed there, against FITS <= 0.05, so few cells locked. T4-T6 as before.

# Body version 3: predictions, written before its run (judged on FRESH seeds 5-9; also run on 0-4)
Change: FITS tolerance 0.05 x (cells in a fact) / 3. 
| test | prediction (seeds 5-9) |
|---|---|
| T2 parity | >= 90% right, <= 2% wrong on at least 4 of 5 seeds |
| T1 / T3 mod 97 | as version 2 (tolerance unchanged for 3-cell facts) |
| T4 random wholes | still nothing locks (their residual stays near 1) |
| T5, T6 | unchanged |

## Body version 3 results (fresh seeds 5-9, structure_results_v3_s5.json)
T1 100 / 91.4 / 100 / 100 / 100%, T3 91.5-99.6%, T4-T6 as before; T2 parity 0% locked, 100% abstained on all 5 (WRONG:
predicted >= 90% on 4). Cause, mine: the looser FITS broke the body fact FITS => AGREE; parity cells fitted with agreement
under 0.9, the law answered S4b (HOLD) as specified, every cell waited, and the rounds stopped (101-740).

# Body version 4: predictions, written before its run (judged on FRESH seeds 10-14)
Change: AGREE >= 1 - 0.1 x (cells in a fact) / 3 (unchanged 0.9 for a + b; 0.633 for parity).
| test | prediction (seeds 10-14) |
|---|---|
| T2 parity | >= 90% right, <= 2% wrong on at least 3 of 5 seeds |
| T1 / T3 | as versions 2-3 (both margins unchanged for 3-cell facts) |
| T4 | nothing locks on random wholes |

## Body version 4 results (fresh seeds 10-14, structure_results_v4_s10.json)
T1 97.1-100%, T3 91.5-99.9%, T4-T6 as before; T2 parity: 91-100% of cells LOCKED, but 92-99% abstained, 0.6-7.6% right,
0% wrong (WRONG: predicted >= 90% on 3). On seeds 10-11 the closest whole was right on 100% of held-out strings, at mean
cosine ~0.77 (other whole ~0.17), under the fixed landing margin 0.9.

# Body version 5: predictions, written before its run (judged on FRESH seeds 15-19)
Change: LANDS at mean cosine >= 1 - 0.1 x (cells in the question + its whole) / 3 (0.9 for a + b; 0.633 for parity).
| test | prediction (seeds 15-19) |
|---|---|
| T2 parity | >= 90% right, <= 2% wrong on at least 4 of 5 seeds |
| T1 / T3 / T4 / T5 / T6 | as version 4 (margins unchanged for 3-cell facts; random wholes still lock nothing) |

## Body version 5 results (fresh seeds 15-19, structure_results_v5_s15.json)
T2 parity 47.7 / 95.5 / 27.1 / 49.6 / 98.8% right, 0% wrong (WRONG: predicted >= 90% on 4; it is 2). T1 99.0-100%, T3
90.9-99.3%, T4-T6 as before (right). On the 3 failing seeds 1-2 cells never locked, each at mean residual 0.184 against
the 0.183 tolerance: their partners locked first with small errors and never move again, so the last cells inherit an
error floor just above the bar; their facts AGREE, so the law keeps them moving (S6) and never reseeds them (S10), and a
reseed would return to the same place anyway. Body iterations stop here (no threshold nudging to pass).

# THE STRUCTURE LAW v2: predictions (written before its first run; FRESH seeds 20-24)
The law: dotlaw/originals/structure2.c (verbatim from the user's superoptimizer), compiled -Werror, self-check CLEAN
(totality over 2^32 inputs); port structure_law.structure2_act equal to the compiled C on all 256 bytes. The body exactly as
prompts/structure_law_v2_prompt.md: margins grow with the cells per fact (body v5), MOVE 0.5 / n, STALLED = no new best for 5
rounds, LOCK waits for STALLED, the body BLAMES for each trapped cell its locked, unprotected partner with the highest own
residual reopened fewer than 2 times, REOPEN keeps the position, <= 1,000 rounds.
| test | prediction |
|---|---|
| T1 a + b mod 97 half | >= 90% right, <= 2% wrong on all 5 seeds |
| T2 10-bit parity half | >= 90% right, <= 2% wrong on 4 of 5 seeds (v1 with the fixed body: 2 of 5) |
| T3 mod 97 from 20% | >= 80% on all 5 |
| T4 / T5 | nothing locks without structure; protected positions bit for bit unchanged |
| T6 bounded | every run ends within 1,000 rounds; no cell reopened more than twice; a few reopens per parity run, ~0 on mod 97 |
| T7 cost | under 1/10 of the MLP; < 60 s; < 1 MB |
| wrong answers | 0% everywhere |

## THE STRUCTURE LAW v2 results (fresh seeds 20-24, structure2_results_s20.json; 55 s)
- T1 mod 97 half: 100% right, 0% wrong on all 5 (right). T3 from 20%: 100% on all 5 (right).
- T2 parity: 100 / 0.2 / 100 / 100 / 98.0% right, 0% wrong: 4 of 5 >= 90% (right).
- T4, T5 as before (right). T7 cost 2.4e8 operations (19,000x under the MLP), 0.8 s, 12 KB (right).
- T6 bounded: every run ended within 1,000 rounds, no cell reopened more than twice (right) - but REOPEN never fired at
  all (WRONG: predicted a few per parity run). The gain came from LOCK waiting for STALLED (no early, error-carrying locks).
- Seed 21 (parity): residual flat at ~0.166 from round 300; 9 cells keep MOVING because each round still brings a
  vanishingly small "new best" (my body counts any improvement > 1e-9), so they are never STALLED: never lock, never
  trapped, never blamed. A body measurement fault: a new best should need a real improvement (e.g. >= 0.001).
- Wrong answers: 0% in every test and seed (right).
