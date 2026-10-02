# Superoptimizer prompt: THE REOPEN LAW (plasticity on evidence, for locked cells nothing reads)

```text
TASK
Author THE REOPEN LAW for the jar, in the same form as the other laws: for ONE feature cell at ONE
developmental checkpoint, one byte of measured facts in, one act out. Branchless lanes, priority by
lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main()
that verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, and the act partition counts.

WHAT HAPPENED IN REAL RUNS (why this law is needed)
Development law alone (locked cells recycled whenever they lost a window: churn, 873 recycles on
Fashion-MNIST): full Fashion-MNIST 86.2%, CIFAR-10 45.6%, MNIST 98.3% (88.7% with 10 examples).
Tenure law + two measurement fixes (locked cells kept; STALLED = the feature only jitters; a cell
freezes once anything reads it): EXACT stability on all six runs (5 more learning passes leave every
read cell bit for bit unchanged and concept accuracy exactly unchanged), zero churn, MNIST/Fashion
95-96% locked, layer 2 starts. But accuracy fell on harder images: Fashion 84.0% / 83.8%, CIFAR-10
40.0% / 40.1% (only 77-78% of CIFAR cells lock). Forward-Forward (gradients inside each layer) gets
88.0% and 50.0% on the same full-data tests, while the jar wins every few-shot test against it.
Reading: the churn was doing useful relearning. Locked cells that were mediocre (straddling two
patterns, duplicating a neighbour, or stuck in a region the data rarely visits) stayed locked
forever, so the layer stopped improving. We want the relearning back WITHOUT the churn and WITHOUT
touching anything that is read.

WHAT THIS LAW DOES
It runs first for every LOCKED cell at each checkpoint, before the tenure law. It either hands the
cell to the tenure law unchanged (PASS) or unlocks it on evidence: REOPEN (keep its feature as the
starting point, learn again) or RESEED (start over at a recent poorly explained experience).
A cell that anything reads is never reopened, so exact stability is kept by construction. Each cell
may be reopened at most twice in its life, so churn is bounded by construction.

THE BODY (continuous half; owns every number, decides nothing)
Per feature cell: feature w, threshold b, LOCKED latch, plasticity s_c, the wins in the current
2,000-experience window and the fit (the cell's response, cosine of w with the input) of each win,
a count of consecutive windows with zero wins, a count of times it was reopened or reseeded, and
whether a locked cell above or a concept cell reads it. Per layer: the buffer of recent poorly
explained experiences (best response below the explain threshold) used for rebirth. Acts:
  PASS      the tenure law decides for this cell as before (KEEP / QUIETER / EAGER / RETIRE)
  REOPEN    unlock; w kept; s_c = s_0 / 2; the window statistics used by STALLED are reset; the
            feature and development laws decide for it from the next experience; reopen count + 1
  RESEED    unlock; reborn as a recent poorly explained experience of its layer (w = that patch,
            s_c = s_0, statistics reset, b = the layer's median b); reopen count + 1

THE EIGHT MEASURED FACTS (bits), for a cell at a checkpoint
  bit 0 CELL       fixed per dot: this dot is a feature cell
  bit 1 LOCKED     the development law's latch
  bit 2 DEPENDED   a locked cell above or a concept cell reads it
  bit 3 SPENT      it has already been reopened or reseeded 2 times
  bit 4 REDUNDANT  another locked cell of its layer has feature cosine >= 0.95 with it AND won more
                   in this window (only the weaker twin is marked; ties go to the lower index)
  bit 5 POORFIT    at least 10 wins in the window, and the mean fit of its wins is below the median
                   of the locked cells' mean fits by more than 2 standard errors of its own fits
                   (a statistical test, not a fixed margin: the noisy-STALLED mistake must not repeat)
  bit 6 NEED       its layer is short of features: in this window >= 5% of the layer's experiences
                   were poorly explained
  bit 7 STARVED    zero wins in each of the last 3 windows
Body facts: STARVED implies ~POORFIT (POORFIT needs >= 10 wins). DEPENDED implies LOCKED for the
cells this law can see (it only matters when LOCKED). REDUNDANT and POORFIT are independent.
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from wins, fits, window counts, thresholds, latches, counters and who reads whom.

OUTPUT
act 0 PASS, 1 REOPEN, 2 RESEED. Every act in 0..2 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
R1 Gate: ~CELL | ~LOCKED -> PASS on every word.
R2 Exact stability: DEPENDED -> PASS on every word (the tenure law then KEEPs it: its feature and
   threshold never move), so anything reading a cell sees exactly the same representation forever.
R3 Bounded churn: SPENT -> PASS on every word. State the consequence: no cell is unlocked by this
   law more than 2 times, so total reopens <= 2 x cells.
R4 Duplicate: LOCKED & ~DEPENDED & ~SPENT & REDUNDANT -> RESEED (a twin carries no new information;
   restart where the layer is unexplained).
R5 Poor fit, layer short of features: LOCKED & ~DEPENDED & ~SPENT & ~REDUNDANT & POORFIT & NEED ->
   RESEED.
R6 Poor fit, layer not short: LOCKED & ~DEPENDED & ~SPENT & ~REDUNDANT & POORFIT & ~NEED -> REOPEN
   (warm restart: keep what it has, let it settle again against the current competition).
R7 Starved while the layer needs features: LOCKED & ~DEPENDED & ~SPENT & STARVED & NEED -> RESEED
   (earlier than the tenure law's RETIRE, which waits until the threshold is floored).
R8 Rest: every other word is PASS (in particular STARVED & ~NEED stays with the tenure law).
R9 Safety, prove both: no word with ~LOCKED, DEPENDED or SPENT gives REOPEN or RESEED; without NEED,
   RESEED happens only for REDUNDANT.
R10 State your priority order and why (in particular R2 and R3 over R4-R7, and R4 over R5/R6).

WHAT SUCCESS MEANS (fixed before any run; same data, protocol, seeds 0 and 1, 20 passes, and
baselines as the two-fix runs: TENURE=1 STALL=stat FREEZE=1, plus this law)
K1 Stability kept: after concepts form, 5 more passes: every read cell bit for bit unchanged and
   concept test accuracy EXACTLY unchanged, on all six runs.
K2 Accuracy back: full Fashion-MNIST >= 86.2% and CIFAR-10 >= 45.6% (the churning run), while
   MNIST stays >= 98.2% full and >= 88.7% with 10 examples (seed 0).
K3 Development still finishes: layer 1 >= 95% locked at the end on MNIST and Fashion, >= 80% on
   CIFAR-10; layer 2 starts on MNIST and Fashion.
K4 Bounded churn: reopens + reseeds <= 2 x cells (by construction) and below the 873 recycles of
   the churning Fashion run.
K5 Fresh check: seed 1 within 1.5 points of seed 0 on every K2 number.
Stretch (not required): full Fashion-MNIST >= 88.0% and CIFAR-10 >= 50.0% (Forward-Forward).
```
