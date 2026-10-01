# Superoptimizer prompt: THE FEATURE LAW (every cell is born with it)

```text
TASK
Author THE FEATURE LAW for the jar, in the same form as the dot, direction, memory, routing,
concept, relate, rule, merge and replay laws: for ONE cell at ONE replayed experience, one byte
of measured facts in, one act out. Branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that
verifies: agreement with the oracle on all 256 words, totality over all 2^32 inputs, range BY
CONSTRUCTION (no free rung), monotonicity of every gate and hazard you declare, every rule below,
the flip test for every bit you call inert, and the act partition counts.

WHY
The jar's main limit: it cannot learn its own features. It reasons exactly on whatever vectors
it is given (raw pixels, someone else's word vectors), so on real data each step is only ~70%
right, and that limits recursion, the "I don't know" guarantee, and images and text. Concept
cells on raw pixels reach 75.5% with 10 examples per digit and 95.8% on full MNIST; the jar got
32.5% on CIFAR-10.
Architecture this law serves: a MEMORY JAR keeps every experience exactly (memory and routing
laws); a THINKING JAR learns from replays of it. Every thinking-jar cell is BORN with this law,
like an instinct: during a growth period it shapes the cell's own feature from replayed
experiences, with no labels and no gradients; when the cell matures the law stops changing it,
so the concept, relate and rule cells built on top see a stable representation.
Principles it should combine (all gradient-free, all known from brains and from Hebbian learning):
  fire together, wire together   the best-matching cell moves toward the input
  lateral inhibition              close rivals move away, so cells learn DIFFERENT features
  homeostasis                     a cell that wins too often grows quieter; a silent one, eager
  birth (neurogenesis)            the most idle cell is reborn as an input nothing explains
  critical period                 a matured cell's feature never changes again

THE BODY (continuous half; owns every number, decides nothing)
Each feature cell i holds a unit feature vector w_i (same size as the input) and a threshold b_i.
For a replayed experience x (unit length) every cell's response is a_i = w_i . x - b_i; the body
ranks the responses. The thinking jar's representation of x is the sparse code of the top-k
responses (k = 20), which is what concept cells then compare. Per act the body does exactly:
  FOLLOW   ordinary jar physics (not a feature cell)
  REST     nothing changes
  GROW     w_i += 0.02 (x - (w_i . x) w_i); renormalize        (Oja's rule: toward the input)
  INHIBIT  w_i -= 0.005 (x - (w_i . x) w_i); renormalize       (away: decorrelate from the winner)
  QUIET    b_i += 0.01                                          (fires less often)
  EAGER    b_i -= 0.01                                          (fires more often)
  REBIRTH  w_i = x; b_i = 0; its win rate and age reset         (born again as this input)
The body keeps each cell's win rate (running average of being rank 1; target 1 / number of cells)
and age (wins since birth), and the fraction of recent experiences each cell won.

THE EIGHT MEASURED FACTS (bits), for cell i and experience x
  bit 0 FEATURE      fixed per dot: this dot is a feature cell
  bit 1 WINNER       rank 1 response for x (ties: lowest index); exactly one per experience
  bit 2 RIVAL        rank 2 to 7: a close competitor for x
  bit 3 BUSY         win rate > 2 x target (it wins too often)
  bit 4 IDLE         win rate < 0.1 x target (it almost never wins)
  bit 5 UNEXPLAINED  x is poorly explained: the winner's cosine with x < 0.5 (a fact about x,
                     the same for every cell)
  bit 6 NEXTBORN     this is the most idle feature cell (lowest win rate; ties: lowest index);
                     exactly one per experience
  bit 7 MATURE       the cell has won >= 500 times since birth AND its last 100 updates moved
                     its feature by < 1% in total: its critical period is over
Body guarantees: WINNER and NEXTBORN are each unique; WINNER and RIVAL are exclusive; NEXTBORN
implies IDLE unless no cell is idle (then NEXTBORN is still the lowest win rate).
You may propose replacing up to two bits if you can argue they carry more information; every bit
must stay measurable from responses, ranks, win rates, ages and feature changes.

OUTPUT
act 0 FOLLOW, 1 REST, 2 GROW, 3 INHIBIT, 4 QUIET, 5 EAGER, 6 REBIRTH. Every act in 0..6 by
construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
F1 Gate: ~FEATURE -> FOLLOW on every word.
F2 Critical period: MATURE -> REST on every word. A matured feature never changes, so concepts
   built on it never drift (the same stability the routing law gives skills).
F3 Hebb: WINNER & ~BUSY & ~MATURE -> GROW.
F4 Homeostasis down: WINNER & BUSY & ~MATURE -> QUIET (a cell that wins too much stops absorbing
   inputs and lets others win; this prevents one cell from taking over).
F5 Lateral inhibition: RIVAL & ~MATURE -> INHIBIT.
F6 Birth: NEXTBORN & UNEXPLAINED & ~WINNER & ~MATURE -> REBIRTH; at most one birth per experience
   (NEXTBORN is unique).
F7 Homeostasis up: IDLE & ~WINNER & ~RIVAL & ~MATURE and not REBIRTH -> EAGER.
F8 Rest: every other FEATURE word is REST.
F9 State your priority order and why (in particular F6 vs F7, F4 vs F3, and F2 over everything
   but F1), and prove the moving acts are pairwise exclusive.

WHAT SUCCESS MEANS (fixed before any run; features learned WITHOUT labels; labels only for the
concept cells on top, exactly as in the concept-law tests)
G1 MNIST few-shot (k labelled examples per digit, 10 fresh draws, all 10,000 test images): concept
   cells on learned features >= 82% at k = 10 (raw pixels: 75.5%; backprop conv network: 82.7%).
G2 Full MNIST: >= 97.5% with <= 2,000 concept cells on learned features (raw pixels: 95.8%).
G3 CIFAR-10: concept cells on learned features >= 42% (the jar earlier: 32.5%; backprop MLP: 43.3%).
G4 Stability: after maturity, 5 more passes of replay change no feature (bit-for-bit) and concept
   accuracy is unchanged.
G5 No dead cells: after development >= 95% of feature cells win at least once per pass.
G6 Diversity: mean |cosine| between feature cells <= 0.3.
```
