# Predictions: THE ULTIMATE LAW on the Blind Sandbox Grid (written before the full runs)

Law: `dotlaw/originals/ultimate.c`, self-check CLEAN (partition PASS 26, REINFORCE 10, HOLD 192, SWITCH 6,
SHELVE 6, WAKE 16). The paste as received is kept as `ultimate_paste.txt`; the chat had eaten comment
asterisks and added markdown fences, and only those were restored (the repaired copy equals the paste
apart from asterisks, spaces and one newline). Port `ultimate_law.py` matches the compiled table on all
256 bytes. Test `ultimate_test.py`: the K1-K7 stream (Days 1-5 of 20,000 steps; Day 5 = the normal maze
again) and the control (maze only, 80,000 steps), seeds 0 and 1, with Q-learning and random on the same
streams. rho 0.75, cap 2,000, 10% random steps for every learner (as in the sandbox).

## Body choices (stated before the runs)
- Candidates are recruited latest first, so a reading visited twice keeps the move that left it (loops
  erased; the prompt does not fix the order). In smoke, first-first recruiting never learned the maze.
- Dormant cells do not block recruiting: the law says shelving frees their readings for exploration.
- BETTER / WORSE need at least 5 previous episodes; SHIFT needs at least 20 before the last 10.

## Two runs
- **As specified** (the primary result).
- **PROPOSALS=1**: the law's own two proposals, which its text states but did not apply (risks a and b).
  STREAK counts only R <= m - 1 s; SHIFT is two-sided. The law itself is unchanged.

## Smoke already seen (6,000 steps per day, seed 0; a bug check, not a result)
- As specified: the maze reached 27% of episodes in Day 1's first quarter and 9% in the last; 0% on
  Days 4 and 5. The control went 0% -> 75-85% -> 0% and stayed at 0%. Chance STREAKs switch good cells,
  and once every episode scores -200 nothing is BETTER or WORSE, so nothing changes again.
- Proposals: Day 1 33% -> 93%; Days 4 and 5 0%; the control reached 96% at one point, then collapsed
  to 0%.

## K1-K7 (fixed in the prompt) and my prediction (as specified / proposals)
| | target | prediction |
|---|---|---|
| K1 | Day 4 reversed: last quarter >= 90%, both seeds | **fail / fail** (0-20%) |
| K2 | Day-1 VERIFIED cells bit for bit unchanged at Day 5, and Day 5 first quarter >= 90% | bit-for-bit **pass** (prototypes cannot move: no other reading is that close), Day 5 recall **fail / fail** |
| K3 | Day 2 arm >= Q-learning (57 / 46) | **fail / fail** |
| K4 | Day 3 noisy arm >= 35, both seeds | **fail / fail** (25-40, a coin flip at best) |
| K5 | control: never below 80% after reaching 90%; SWITCH + SHELVE < 2% of cells | **fail / fail** (collapse) |
| K6 | Day 1 first quarter >= 95% | **fail / fail** (it learns more slowly than "keep what worked") |
| K7 | under 10 W | pass (measured with sudo afterwards) |
