# Predictions: the Blind Sandbox Grid on the variant jar (written before the full runs)

Same world, stream and "keep what worked" as the main jar (`PREDICTIONS_sandbox.md`); every taught move
first goes through RELABEL v1 or v2. BIND is not used here (no relate-law links in this test).

Smoke (2,000 steps per day): v1 and v2 identical to the main jar on every day; 2 relabels, 0 reverts.

Prediction: the same as the main jar on Days 1-3. **Day 4 also fails (< 10%)**: RELABEL acts only on taught
moves, and "keep what worked" teaches nothing while every reversed-maze episode fails, so the relabel law
is almost never reached. RELABEL would help only if failing episodes taught something, which needs a
reward law.
