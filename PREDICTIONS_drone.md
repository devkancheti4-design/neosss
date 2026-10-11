# Predictions: the drone wind tunnel (written before the full runs)

The user's continuous-state test, small and fast. A drone holds a hover; 12 continuous readings at
100 Hz; 9 pushes (hover, thrust +/-, roll +/-, pitch +/-, yaw +/-). Day 1 calm air, Day 2 crosswinds
(steady 3 m/s, 2 m/s gusts, drag 1.0 instead of 0.3), Day 3 calm air again; 30,000 steps (5 minutes of
flight) each; an episode ends at a crash or after 1,000 steps (10 s); seeds 0 and 1. World
`drone_env.py`, test `drone_test.py`. Settings were fixed in the test's docstring before any run:
- jar: the main jar with THE ULTIMATE LAW v2 (body of `ultimate2_test.py`), the 12 numbers read
  through 5 Gaussian bumps each (60 inputs), rho 0.9, cap 4,000;
- tabular Q-learning on the binned readings (5^12 states);
- a small DQN (backprop, 12-64-64-9);
- random.
All take a random action on 10% of steps.

Checked before any learner ran (world settings only; the learners were not involved):
- Random flies ~128 steps in calm air and ~98 in crosswinds.
- A hand-written controller flies 1,000 / 1,000 in calm air. In crosswinds it needs an integral term:
  639 steps on average, half its episodes the full 1,000. With the wind first set at 4 m/s even that
  failed, so the wind was lowered to 3 m/s before any learner ran.

## Smoke already seen (3,000 steps per day, seed 0; a bug check)
Every learner was near or below random. The jar flew 48 / 90 / 162 steps (last quarter of Days 1-3),
Q-table 98 / 81 / 103, DQN 55 / 57 / 79, random 122 / 118 / 115.

## My predictions (last quarter of each day; flights in steps of 1,000)
| | jar | Q-table | DQN |
|---|---|---|---|
| Day 1 calm | 100-300 | 100-200 (the table is too big to fill) | 200-600, the best of the three |
| Day 2 crosswinds | < 200 | < 200 | < 300 |
| Day 3: first 10 episodes vs Day 1's last quarter | about equal (the jar keeps Day 1) | about equal | lower (it forgets), then recovers |
| Day-1 VERIFIED cells unchanged at Day 3 | yes | - | - |
| none reaches the hand controller (1,000 calm, 639 crosswinds) | yes | yes | yes |
