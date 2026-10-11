# Predictions: the Blind Sandbox Grid, small (written before the full runs)

The user's test, made small and fast: one never-reset stream on one core, 4 "days" of 20,000 steps each
(Day 1 8x8 maze, Day 2 2-joint arm balance, Day 3 arm with noisy and dead sensors, Day 4 maze with
reversed controls), the day never announced; world `sandbox_env.py`, test `sandbox_test.py`, seeds 0 and 1.
The variant jar's rows are predicted separately (`variant_jar/predictions/PREDICTIONS_sandbox_variant.md`).

Checked before any learner ran: a random agent reaches the maze goal in 10% of 200-step episodes
(shortest path 14) and balances the arm ~27 steps; a hand-written controller balances the arm 200 / 200
steps from the same binned sensors, on Day 2 and on Day 3, so both arm days are solvable.

The main jar has NO reward law. It learns by "keep what worked": an episode that beats the mean of
the previous 20 has its moves taught to the concept law (reading -> action). Settings fixed before the
run, not tuned: rho 0.75, cap 2,000, epsilon 0.1, keep window 20, last 10 moves before a fall dropped.

## Smoke run already seen (2,000 steps per day, seed 0; a bug check)
- Jar: maze last quarter 100% at 16.4 steps; arm 35; noisy arm 31; reversed maze 0%. Maze probe 16 steps
  after Day 1, 18 after Day 3.
- Q-learning: maze 100% at 72 steps; arm 39; noisy arm 27; reversed maze 100% at 32 steps. Probes 0%
  (greedy Q with few visits).
- Random: arm 30, maze 50% at 153 steps.

## My predictions (last quarter of each day)
| | main jar | Q-learning |
|---|---|---|
| Day 1 maze | reaches the goal >= 90%, within 1.5x the shortest path; faster to learn than Q | 100%, near the shortest path by the end |
| Day 2 arm | above random but far from 200: 30-80 steps | 50-200 steps, better than the jar |
| Day 3 noisy arm | near random: 25-50 | 25-60 |
| Day 4 reversed maze | **fails**: < 10% (no learning from failure; every reading resonates, so it rarely explores) | recovers: >= 90% |
| Day 1 kept through Days 2-3 (greedy probe) | mostly: >= 80% reach, with a few extra steps (arm readings share sensor slots with maze readings and can move maze cells) | 100% (separate table entries) |
| power | under 10 W on one core | under 10 W |
