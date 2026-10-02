# Superoptimizer prompt: THE ONLINE LAW (stable for what is read, adaptable for what is new)

```text
TASK
Author THE ONLINE LAW for the jar, in the same form as the other laws: for ONE feature-cell SLOT at
ONE checkpoint, one byte of measured facts in, one act out. Branchless lanes, priority by lowest
set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, the act partition counts, and that no two rules demand
different acts on any word.

WHAT HAPPENED IN REAL RUNS (why this law is needed)
Best so far, the HYBRID: feature cells churn freely while they develop (the development law), and a
cell freezes the moment anything reads it (an unlocked read cell is measured as not READY, so it
WAITs; a locked read cell is held). That recovered the best accuracy (MNIST 88.7% with 10 examples
per class, 98.3% full; Fashion-MNIST 71.9-72.0% / 86.2-86.5%; CIFAR-10 44.9-45.6%), and freezing on
read gave exact stability before (5 more learning passes: every read cell bit for bit unchanged,
concept accuracy exactly unchanged, six runs out of six). Bounded unlocking of locked cells (the
reopen law) did not help. THE PROBLEM NOW: once concepts read every cell, the whole layer is
frozen. The jar is stable but no longer learns: new data, new classes or a new domain can only be
described with features learned for the old data.

WHAT THIS LAW DOES
It keeps the jar online. Every cell that is read stays exactly as it is, forever. New learning
happens in NEW cells, taken from a pool of free slots, and only when the data shows something is
new:
  FORK  a free slot becomes a plastic COPY of a read cell whose own data has drifted (the inputs it
        wins now fit it worse than when it was frozen). The parent stays frozen for everything that
        reads it; the copy adapts to the new data. Each read cell is forked at most once.
  GROW  a free slot is born as a recent poorly explained experience, when the layer as a whole meets
        inputs it explains worse than when it was frozen.
  PRUNE a new cell that nothing reads and that has starved returns its slot to the pool.
New cells learn, cool and lock under the development law like any cell; nothing reads them until a
NEW concept forms after they exist (old concepts keep reading only the cells that existed when they
formed). On data that is not new, nothing is created: no growth, no churn.

THE BODY (continuous half; owns every number, decides nothing)
Per layer: K slots (128 cells born at the start plus 128 free slots), the rate of poorly explained
experiences (winner's cosine < 0.5) measured when the layer was frozen (when concepts first read
it), and per read cell its mean fit (winner's cosine) on its wins at that moment. Checkpoint every
2,000 experiences of the layer. At most one new cell per layer per checkpoint (the lowest free slot).
Acts:
  PASS   the development and tenure laws decide for this slot as before (a read cell is held, a
         locked cell is the tenure law's, an unlocked unread cell learns, cools, locks)
  GROW   the slot is born as the most recent poorly explained experience (w = that patch,
         s_c = s_0, b = the layer's median b, statistics reset)
  FORK   the slot becomes a copy of the most-drifted read cell not yet forked (w and b copied,
         s_c = s_0 / 2, statistics reset); the parent is not touched and is marked forked
  PRUNE  the cell is removed; the slot is free again (allowed only for a cell nothing reads)
  EMPTY  the slot stays free; nothing happens

THE EIGHT MEASURED FACTS (bits), for a slot at a checkpoint
  bit 0 SLOT     fixed per dot: this dot is a feature-cell slot
  bit 1 BORN     the slot holds a cell (otherwise it is free)
  bit 2 LOCKED   the development law's latch
  bit 3 READ     a concept or a locked cell above reads it
  bit 4 NEXT     this is the lowest-index free slot of its layer (at most one per layer)
  bit 5 DRIFT    the layer has a read cell, not yet forked, with >= 10 wins in the window whose mean
                 fit is below its fit when it was frozen by more than 2 standard errors of its own fits
  bit 6 NOVEL    this window's poorly explained rate exceeds the rate when the layer was frozen by
                 more than 3 binomial standard errors (sqrt(p (1 - p) / 2,000))
  bit 7 STARVED  zero wins in each of the last 3 windows, and at least 3 windows since birth
Body facts: READ implies BORN; LOCKED implies BORN; NEXT implies ~BORN; STARVED implies BORN.
DRIFT and NOVEL are layer facts (the same for every slot of the layer). Both are statistical tests
against the frozen moment, not fixed margins: on data that is not new they stay off.
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from wins, fits, rates, latches, slot occupancy and who reads whom.

OUTPUT
act 0 PASS, 1 GROW, 2 FORK, 3 PRUNE, 4 EMPTY. Every act in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
N1 Gate: ~SLOT -> PASS on every word.
N2 Exact stability: READ -> PASS on every word, so a read cell is never pruned, overwritten or moved.
N3 Locked cells belong to the tenure law: BORN & LOCKED -> PASS.
N4 Fork first: ~BORN & NEXT & DRIFT -> FORK (a feature that drifted is a better start than a raw
   patch; the parent is untouched).
N5 Grow: ~BORN & NEXT & NOVEL & ~DRIFT -> GROW.
N6 Free and not needed: ~BORN & ~(NEXT & (DRIFT | NOVEL)) -> EMPTY.
N7 Prune: BORN & ~LOCKED & ~READ & STARVED -> PRUNE.
N8 Rest: BORN & ~LOCKED & ~READ & ~STARVED -> PASS (a new cell learns under the development law).
N9 Safety, prove all: no READ word and no LOCKED word gives GROW, FORK or PRUNE; GROW and FORK
   happen only on ~BORN & NEXT; PRUNE only on BORN; nothing is created without DRIFT or NOVEL
   (quiet when nothing is new).
N10 State your priority order and why (in particular N2 over everything that changes a slot, and
   FORK over GROW).

WHAT SUCCESS MEANS (fixed before any run; the hybrid setup plus this law; seeds 0 and 1)
Scenario A, new classes: develop and form concepts on MNIST digits 0-4, then stream digits 5-9.
Scenario B, new domain: develop and form concepts on MNIST, then stream Fashion-MNIST.
Baselines: FROZEN (the hybrid as is: no new cells; concepts for the new data on the frozen layer),
FRESH (a new jar developed on the new data alone), JOINT (scenario A: one jar on all ten digits).
K1 Stability: every cell read before the new data is bit for bit unchanged, and the old concepts'
   accuracy on the old test data (old labels only) is EXACTLY unchanged, in both scenarios.
K2 Adaptability: on the new data, accuracy with this law >= FROZEN + 2 points (A) and >= FROZEN + 5
   points (B), and within 2 points of FRESH.
K3 Overall (A): ten-digit accuracy within 2 points of JOINT.
K4 Quiet when nothing is new: more passes of the OLD data give zero GROW and zero FORK.
K5 Bounded: new cells <= free slots; report forks, growths and prunes.
K6 Fresh check: seed 1 within 1.5 points of seed 0 on every K2 and K3 number.
```
