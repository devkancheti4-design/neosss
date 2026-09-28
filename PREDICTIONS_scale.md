# Predictions for the three small-scale tests, written before any run (2026-09-28)

Task: long-delay recall (one of K symbols, D noise steps, recall flag). Memory jar = jar + dot
law + direction law v2 + memory law, protocol v2 (40 rounds at delay 20, then 40 at 100), seeds
71-73 (never used before). Success fixed in advance: test recall >= 90% at delay 100.

## Test 1: more symbols, more players

Math. After CLEAR then TAKE, a memory cell sits exactly at TICKS * gain * tanh(W x_symbol), a
fixed point per symbol, and HOLD keeps it there exactly. K distinct points in general position in
d dimensions can be split by a linear readout for every labelling if d >= K - 1. Each cell gives
3 dimensions, so the readout is guaranteed to separate K symbols once

  cells >= ceil((K - 1) / 3):   K = 8 -> 3,   K = 16 -> 5,   K = 32 -> 11.

The 30 saved jars had 11-25 cells (all 30 >= 11). TAKE is applied after the wall step, so held
cells are not projected onto the wall, and no dimension is lost.

| config | predicted |
|---|---|
| 16 symbols, 64 players | 3/3 succeed, recall flat from 100 to 1,000 |
| 32 symbols, 64 players | 3/3 succeed if the laws still make >= 11 cells; the risk is a weaker practice signal (the practice readout sees 512 examples, 16 per symbol) |
| 8 symbols, 128 players | 3/3 succeed; about 2x the cost per step and 2x the settings to search, so training is slower |
| 32 symbols, 128 players | 3/3 succeed |

## Test 2: transformer and Mamba (trained with backprop)

- Transformer: attention reads the flagged token directly at any distance, so ~100% at 100 and
  1,000, for 8 and 32 symbols, if training finds it. Trained at 100 and tested at 1,000 it may
  fail (sinusoidal positions it never saw).
- Mamba: its selective step can drop to ~0 on noise steps and hold the state, so ~100% at both
  delays; it should also carry over from 100 to 1,000 (it has no positions).
- LSTM, tuned: likely solves 100 now that its learning rate is tuned; partial or chance at 1,000.
- Reservoir: 100% at 100 with 8 symbols, lower with 32; chance at 1,000 (as measured before).

Honest expectation: **the jar will not be the only model that recalls at 1,000**. Transformer and
Mamba should match it. If so, the jar's case is cost and no gradients, not accuracy.

## Test 3: cost

Operations per step once trained (multiply-adds counted as 2):

| model | per step |
|---|---|
| LSTM (128) | 4 * 128 * (128 + 11) * 2 = 142k |
| Mamba (2 layers, width 64, state 16) | ~150k, constant in time |
| transformer (2 layers, width 64) | 197k + 512 * t per token: ~710k at t = 1,000, grows with time |
| reservoir (500, 5% dense) | ~36k |
| jar (64 players) | tens of thousands (to be measured) |

Training compute: jar ~1e12 operations (80 rounds * 16 candidates * 1,024 episodes * steps);
one epoch at delay 1,000 costs ~0.85e12 (LSTM), ~0.9e12 (Mamba), ~4.3e12 (transformer).
Prediction: jar training costs about as much as 1-2 epochs of LSTM or Mamba, and less than the
transformer at delay 1,000; the reservoir is 100-1,000x cheaper than all of them.
Measured as CPU-seconds (all runs single-threaded) and wall-clock per step on one thread.
