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
