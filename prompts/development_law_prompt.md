# Superoptimizer prompt: THE DEVELOPMENT LAW (when each cell learns, cools, locks, is recycled)

```text
TASK
Author THE DEVELOPMENT LAW for the jar, in the same form as the other laws (dot, direction,
memory, routing, concept, relate, rule, merge, replay, feature): for ONE feature cell at ONE
developmental checkpoint, one byte of measured facts in, one act out. Branchless lanes, priority
by lowest set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check
main() that verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs,
range BY CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every
rule below, the flip test for every bit you call inert, and the act partition counts.

WHAT THE FEATURE LAW DID IN REAL RUNS (why this law is needed)
1,000 feature cells, each looking at a WHOLE image, step size constant:
  MNIST, 10 examples per digit: 78.1% (raw pixels 75.5%); full MNIST 94.2% (raw pixels 95.8%);
  CIFAR-10 35.1% (target 42%). Every cell was used and cells were diverse (mean |cos| 0.11).
  But with a constant step no cell could mature (0%; 5% with a shrinking step), the features kept
  moving, and concepts built on them collapsed: 94% -> 10% after 5 more passes.
Two lessons: (1) a cell's plasticity must taper and then STOP, decided by the cell from its own
evidence, not by a fixed constant; (2) whole-image features are just more templates: real features
are SMALL (a patch: an edge, a stroke) and are built up in LAYERS, each layer learning only once
the layer below has stopped changing (as critical periods close from early visual areas upward).

THE ARCHITECTURE THIS LAW SERVES (the body; fixed)
Layer 1: feature cells see small patches (MNIST 7x7, CIFAR-10 5x5x3), every patch of every replayed
image is an experience, and each cell is one feature type used at every position. An image's layer-1
representation: at each position the top-k code of patch responses, pooled (max) over a 4 x 4 grid of
regions. Layer 2: feature cells see 2 x 2 neighbouring pooled regions of layer 1 and learn the same
way. The final representation (top-k codes of both layers, pooled) feeds the concept cells. Every
cell runs THE FEATURE LAW (unchanged) while this law lets it learn; its step size is s_c (it starts
at s_0 = 0.02 for GROW and s_0 / 4 for INHIBIT, as the feature law's body specifies).

THE BODY (continuous half; owns every number, decides nothing)
A checkpoint for cell c comes every 2,000 experiences of its layer. The body keeps, per cell: its
step s_c, a LOCKED latch, the mean cosine with x over the experiences it won in this window and in
the previous one (its fit), its wins in the window, and whether any LOCKED cell in the layer above,
or any concept cell, currently reads it (gives it non-zero weight in a winning response). Per act:
  FOLLOW   ordinary jar physics (not a feature cell)
  WAIT     the feature law is not applied to this cell (dormant: it does not learn yet)
  LEARN    the feature law applies with the current step s_c
  COOL     s_c = s_c / 2, and the feature law applies with it
  LOCK     LOCKED = 1; from now on the feature law is never applied (its MATURE bit = LOCKED)
  RECYCLE  LOCKED = 0; s_c = s_0; the cell is reborn as a recent poorly-explained experience
  HOLD     a locked cell stays exactly as it is

THE EIGHT MEASURED FACTS (bits), for cell c at a checkpoint
  bit 0 CELL        fixed per dot: this dot is a feature cell
  bit 1 READY       its input is stable: layer 1 is always READY; a layer-2 cell is READY when
                    >= 95% of layer-1 cells are LOCKED
  bit 2 LOCKED      the latch
  bit 3 STALLED     its fit did not rise by more than 0.001 between the last two windows (learning
                    at this step has stopped improving it)
  bit 4 TINY        s_c <= s_0 / 64 (six halvings): the step is already small
  bit 5 USED        it won at least once in the window
  bit 6 DEPENDED    some locked cell above, or a concept cell, reads it
  bit 7 YOUNG       fewer than 2 windows since birth (too early to judge STALLED)
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from fits, steps, wins, latches, layer counts and who reads whom.

OUTPUT
act 0 FOLLOW, 1 WAIT, 2 LEARN, 3 COOL, 4 LOCK, 5 RECYCLE, 6 HOLD. Every act in 0..6 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
D1 Gate: ~CELL -> FOLLOW on every word.
D2 Staging: ~READY & ~LOCKED -> WAIT. A cell never learns on an input that is still changing.
D3 Learn: READY & ~LOCKED & (YOUNG | ~STALLED) -> LEARN.
D4 Cool: READY & ~LOCKED & ~YOUNG & STALLED & ~TINY -> COOL (when learning stops paying, slow down).
D5 Lock: READY & ~LOCKED & ~YOUNG & STALLED & TINY -> LOCK (the critical period closes).
D6 Hold: LOCKED & (USED | DEPENDED) -> HOLD. A locked cell that is used or read never changes.
D7 Recycle: LOCKED & ~USED & ~DEPENDED -> RECYCLE. Only a locked cell nobody uses AND nobody reads
   may be reborn, so recycling can never change anything another cell or concept relies on.
D8 Monotone critical period: no act ever increases s_c except RECYCLE, and RECYCLE needs ~DEPENDED;
   so the representation that anything above depends on can only freeze, never thaw. Prove it.
D9 Exclusivity and order: prove the acts are pairwise exclusive where they must be, state your
   priority order and why (in particular D6 vs D7 and D2 vs D6/D7 for locked cells).

WHAT SUCCESS MEANS (fixed before any run; features learned WITHOUT labels; concept cells on top use
labels exactly as in the concept-law tests; settings picked on validation; test run once)
H1 Stability: after development, 5 more replay passes change no LOCKED feature (bit for bit) and
   concept accuracy on top is exactly unchanged (the whole-image run fell 94% -> 10%).
H2 MNIST: 10 examples per digit >= 82% (raw pixels 75.5%, whole-image features 78.1%); full MNIST
   >= 97.5% with <= 2,000 concept cells (raw pixels 95.8%).
H3 CIFAR-10: >= 45% with concept cells (whole-image features 35.1%).
H4 Staging: no layer-2 cell learns before layer 1 is >= 95% locked; >= 95% of layer-1 cells lock
   within the development budget (20 passes).
H5 Use: >= 90% of cells are USED at the end of development.
```
