# Superoptimizer prompt: THE TENURE LAW (the life of a locked cell)

```text
TASK
Author THE TENURE LAW for the jar, in the same form as the other laws: for ONE feature cell at ONE
developmental checkpoint, one byte of measured facts in, one act out. Branchless lanes, priority by
lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main()
that verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, and the act partition counts.

WHAT THE DEVELOPMENT LAW DID IN REAL RUNS (why this law is needed)
Patch features under the feature + development laws were a breakthrough in accuracy (MNIST with 10
examples per digit 88.7% vs a backprop CNN's 82.7%; full MNIST 98.3%; Fashion-MNIST 71.9% vs 69.0%;
CIFAR-10 45.6%), BUT the critical period never closed: after 20 passes only 68% (MNIST), 69.5%
(Fashion) and 55.5% (CIFAR) of layer-1 cells were locked, so layer 2 (which waits for 95%) never
started, and only 72-85% of cells were used. Cause, observed: a LOCKED cell freezes its threshold as
well as its feature; cells that are still learning drift toward the inputs it used to win; the
locked cell wins nothing in one 2,000-experience window; the development law's D7 then RECYCLES it
(nothing reads it yet), it relearns, locks, loses again: churn. A single empty window is also weak
evidence: 128 cells over 2,000 experiences give ~16 wins each, and a cell tuned to a rare pattern
can miss a window by chance.

WHAT THIS LAW DOES
It takes over every LOCKED cell (the development law keeps deciding for unlocked cells, and its
HOLD/RECYCLE rungs are replaced by this law for locked cells). A locked cell's FEATURE never changes
again. Its THRESHOLD stays adjustable (homeostasis) so it can keep its share of wins against cells
still learning, until something reads it; from then on nothing about it changes, so the
representation everything above depends on is fixed. It is retired (recycled) only when hopeless:
starved for several windows even at its most eager, and read by nothing.

THE BODY (continuous half; owns every number, decides nothing)
Per feature cell: its feature w (fixed once locked), threshold b, LOCKED latch, wins in the current
window (target 2,000 / number of cells), a count of consecutive windows with zero wins, and whether a
locked cell above or a concept cell reads it. Checkpoint every 2,000 experiences of its layer. Acts:
  PASS      not a locked feature cell: the development law decides as before
  KEEP      nothing changes
  QUIETER   b = b + 0.02          (wins too often: let others win)
  EAGER     b = b - 0.02          (wins too rarely: compete harder), never below b_min = -0.5
  RETIRE    unlock, s_c = s_0, reborn as a recent poorly-explained experience (a newborn)
The feature w of a locked cell is NEVER changed by any act of this law.

THE EIGHT MEASURED FACTS (bits), for a cell at a checkpoint
  bit 0 CELL       fixed per dot: this dot is a feature cell
  bit 1 LOCKED     the development law's latch
  bit 2 BUSY       wins in the window > 2 x target
  bit 3 IDLE       wins in the window < 0.5 x target (BUSY and IDLE are exclusive)
  bit 4 EMPTY      zero wins in the window
  bit 5 STARVED    EMPTY in each of the last 3 windows (a single empty window is not enough)
  bit 6 FLOORED    b <= b_min: it is already as eager as it may be
  bit 7 DEPENDED   a locked cell above or a concept cell reads it
Body facts: EMPTY implies IDLE; STARVED implies EMPTY.
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from wins, window counts, thresholds, latches and who reads whom.

OUTPUT
act 0 PASS, 1 KEEP, 2 QUIETER, 3 EAGER, 4 RETIRE. Every act in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
T1 Gate: ~CELL | ~LOCKED -> PASS on every word.
T2 Frozen feature: no act of this law changes w (structural: only QUIETER/EAGER touch b, RETIRE
   rebirths only a cell nothing reads). State this as a property of the act set.
T3 Dependence freezes everything: LOCKED & DEPENDED -> KEEP on every word (not even b moves), so
   anything reading the cell sees exactly the same representation forever.
T4 Too busy: LOCKED & ~DEPENDED & BUSY -> QUIETER.
T5 Too idle: LOCKED & ~DEPENDED & IDLE & ~FLOORED & ~STARVED -> EAGER.
T6 Retire only when hopeless: LOCKED & ~DEPENDED & STARVED & FLOORED -> RETIRE.
T7 Starving but not yet floored: LOCKED & ~DEPENDED & STARVED & ~FLOORED -> EAGER (it gets every
   chance before retirement).
T8 Rest: every other word is KEEP.
T9 Monotone safety: no word with DEPENDED gives QUIETER, EAGER or RETIRE; no word without both
   STARVED and FLOORED gives RETIRE. Prove both.
T10 State your priority order and why (in particular T3 over T4-T7, and T6 vs T7).

WHAT SUCCESS MEANS (fixed before any run; same data, protocol and baselines as the development-law
tests; plus a second seed as a fresh check)
K1 Staging: layer 1 >= 95% locked within 20 passes on MNIST, Fashion-MNIST and CIFAR-10; layer 2
   starts, and >= 80% of layer 2 locks within the same budget.
K2 Stability: after development, 5 more replay passes: every DEPENDED cell (both layers) bit for
   bit unchanged, and concept test accuracy EXACTLY unchanged.
K3 Two layers help or at least do not hurt: MNIST 10 examples >= 88.7% and full >= 98.3%;
   Fashion-MNIST 10 examples >= 71.9% and full >= 86.2%; CIFAR-10 >= 45.6%.
K4 Use: >= 90% of cells used at the end of development.
K5 Churn: recycles of locked cells fall by >= 90% compared with the development-law run.
K6 Fresh check: a second seed gives results within 1.5 points of the first on every K3 number.
```
