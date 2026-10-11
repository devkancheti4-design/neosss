# Predictions: THE BIND LAW v2 (written before the full runs)

Law: dotlaw/originals/bind2.c, saved verbatim, self-check CLEAN (partition PASS 158, BIND 2, DROP 32,
HOLD 32, UNBIND 32). Port `laws_extra.bind2_act` / `BND2` matches the compiled table on all 256 bytes.
Body: bind2_test.py. Same stream as v1 (bind_test.py): Fashion-MNIST quarters, 2 objects per window,
a quarter missing with probability 1/4, CAP 1500, RHO 0.6, 10,000 windows; control = 8 random objects.

## Body choices (stated before the runs)
- **Which slots are evaluated.** The slots of every cell active in the window. Each evaluation therefore
  carries a new observation of cell i. M = the number of linked slots evaluated in this window, and
  z_M = Phi^-1(1 - 0.001/M). PERSIST = BEYOND at the slot's previous evaluation (its cell's previous
  active window). v1 evaluated every slot every window; that schedule also runs, as a sensitivity check
  (EVAL=all), and is reported but is not the primary result.
- **Counts are measurements.** n_ij, n_i, n_j, N keep accruing for HOLD slots. HOLD freezes the weight,
  the target and the latch (the relate law skips the slot through `protect`).
- **Resets.** DROP, or the relate law forming, replacing or pruning a slot, resets that slot's counts,
  latch and prev_beyond. UNBIND clears the latch and keeps the counts.

## Smoke run already seen (2,000 objects, 1,000 test images; a bug check, not a result)
- Seed 0: purity 41.1% vs 45.7% with no links; NMI 0.443 vs 0.456; cross-class 32.8%; completion 45.1%.
- Control: 1 bound link of 613 (0.16%).

## K1-K5 (fixed in the v2 prompt) and my prediction
| | target | v1 | my prediction for v2 |
|---|---|---|---|
| K1 | purity > 52.1% and NMI > 0.44 (seed 0) | 10.1%, 0.003 | **fail**, purity just under no-links (the giant fusion is gone, but bound groups still mix classes) |
| K2 | completion via a bound link >= 50% | 31.7% / 27.5% | **borderline**, 40-50% |
| K3 | bound links joining two classes < 10% | 48% | **fail**, 25-35% (shared quarters: shirt / pullover / coat, sandal / sneaker) |
| K4 | control < 1% bound | 9.6% | **pass** |
| K5 | seed 1 within 5 points of seed 0 | yes | **pass** |
