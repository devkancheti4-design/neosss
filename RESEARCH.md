# The jar: complete research record

Everything done in this project, in one place: the idea and how it evolved, every
experiment and number, the math (derived before the tests), the five laws and how they
were verified, what held up, what failed, and how to reproduce it all.
Research ran 2026-09-26 to 2026-09-28. The per-experiment tables are also in
[README.md](README.md); this file is the complete record.

---

## 1. One-paragraph summary

A jar of players (dots) moves in 3D; everyone hunts one free player; tags, catches and the
energy of movement are the computation. Used as a learner on its own, the jar never beat
backprop. Used as a **gradient-free trainer governed by five verified discrete laws** (dot,
direction v2, memory, routing, written by the user's superoptimizer), it built a working
memory that **held a symbol perfectly for 1,000 steps on 30 of 30 fresh seeds**, and the
routing law gave **exactly zero forgetting** across three skills learned in sequence. The
limits, each predicted by math before the test: noise mixed into the control flags breaks
memory above σ ≈ 0.17, and later skills form fewer memory cells.

## 2. How the idea evolved (the user's design, in order)

1. **Tag network**: like a neural network, but the nodes are tag players that keep
   changing by distance and speed in vector space. No winner; an endless recursive loop.
2. **Players are weights**; the input is a player that takes the *logical* path through
   the others, which are moving too (not static). They are not opponents; the journey matters.
3. **Recursive**: tag networks inside neural networks inside tag networks; the core is
   progressive, a sub-sub level network that inputs never touch directly.
4. **The core is in control**: the neural network only reads inputs; the core decides.
5. **Time as a length**: tags pass at "infinite speed" within one instant; learning
   recurses forever and the core never stops.
6. **All taggers but one**: everyone hunts one free player (the endgame for backprop).
7. **Fluid**: the core is a recurrent fluid that controls how to control a neural network.
8. **Hive**: a small LLM-like controller of the tag network (Claude stood in as the hive).
9. **Raw computing**: movement emits energy (like quarks); the energy is the output.
10. **The jar**: many players in a 3D space; a jar inside a dot, like an electron in an atom.
11. **The jar as a fine-tuner/training tool**, not a model.
12. **Laws**: the user's superoptimizer writes exact discrete laws for the jar
    (dot law → direction law v1 → v2 → memory law → routing law).

## 3. What is solidly established

| claim | evidence |
|---|---|
| Memory law makes working memory reliable | 30/30 fresh seeds ≥ 90% at delay 100 (95% CI 89–100%); mean recall 100.0 / 99.9 / 100.0% at 100 / 500 / 1,000 steps; controls at chance |
| Without the memory law it was unreliable | protocol v1 6/10, protocol v2 7/10 |
| Routing law gives zero forgetting | 9/9 re-tests of old skills with their original readout returned exactly their learned accuracy; without it skill A fell 100% → 13% |
| Memory jar scales to 32 symbols and 128 players | 12/12 fresh seeds, 99.8-100% at 100 / 500 / 1,000 (section 11) |
| Learns at 100, holds at 1,000, every seed, no gradients | transformer fails that (2-15%), Mamba is unreliable (52-100%) (section 11) |
| Two fixes make new skills learn reliably | 9/9 skills 100% on seeds 61-63 (was 7/9), zero forgetting kept |
| Forgetting without routing was a routing problem, not lost info | refitted readout recovered skill A 13% → 100% |
| The math predicts the mixed-noise failure | predicted 19.3% / 12.5%, measured 16.3% / 12.2% at σ = 0.3 / 0.6 |
| All five laws are exactly as written | each original compiles and passes its own exhaustive self-check (dot 0 violations, direction 0 violations, direction v2 / memory / routing CLEAN) |

## 4. All experiments and results

### 4.1 Early tag-network learners (vs backprop)

| experiment | result | backprop |
|---|---|---|
| tag network (tagnet.py), 4 toy/digit sets | moons 95.6, circles 98.3, spirals 99.3, digits 96.8% | MLP 97.4 / 99.4 / 97.0 / 97.2% |
| recursive tag (brains on brains) | spirals 85.0 → 89.8% with learned brain | 97.4% |
| reader + core (core_tag.py) | within ~0.5 pt of backprop on streams; passing adds ≤ 0.3 pt | — |
| real benchmarks, reader + core | MNIST 96.4%, CIFAR-10 32.5% | MLP 97.9%, 43.3% |
| live tag (my design, 2 min race) | MNIST 94.91% | same arch 96.72%, MLP 98.37% |
| fluid (2 min race) | MNIST 95.25% | same arch 96.64% |
| tag network + hive | MNIST 95.67%, CIFAR-10 27.10% | — |
| chase game as features (ridge readout) | MNIST 93.66%, CIFAR 43.23% | random features 97.15%, 50.00% |
| input net → chase game → output net | MNIST 97.54%, CIFAR 51.22% | no game 97.70%, 52.56% |
| small real tabular (5 splits) | jar positions: cancer 96.1, wine 93.3, digits 93.8, forest 69.7% | backprop 97.2 / 99.4 / 97.2 / 79.5% |
| few-shot MNIST (k = 1/5/10/50) | jar 15.7 / 28.2 / 35.9 / 52.9% | conv net 52.4 / 75.2 / 82.7 / 92.2% |

Verdict: as a learner, the game never beat backprop on static data; the chase added
little or hurt.

### 4.2 Time series and language (where the jar is a reservoir)

Chaotic prediction, normalized error (lower is better), 3 seeds:

| model | MG 1 ahead | MG 20 ahead | Lorenz 1 | Lorenz 10 |
|---|---|---|---|---|
| standard reservoir | 0.0001 | 0.0002 | 0.0000 | 0.0030 |
| jar, positions | 0.0002 | 0.0027 | 0.0003 | 0.0554 |
| jar, energy | 0.0006 | 0.0178 | 0.0009 | 0.0876 |
| LSTM (BPTT) | 0.0016 | 0.0036 | 0.0008 | 0.0031 |

Chase on vs off: 15–60× better with the chase (1 seed). Tipping point (chase 0.02):
memory capacity peaks (5.93 of 40); a light chase (0.005) predicts best.
Character LM (20 Newsgroups): jar 34.2% vs LSTM 48.5%, reservoir 35.8%; nested jars worse.

### 4.3 The jar as a gradient-free fine-tuner, with laws

MNIST 0–4 → 5–9, 30,000 forward runs, 3 seeds, test accuracy:

| method | answer layer (645 w) | last two layers (33,541 w) |
|---|---|---|
| backprop | 94.3% | 98.3% |
| MeZO forward-only | 88.3% | 93.5% |
| jar + dot law + direction v2 | **85.9%** | **91.1%** |
| plain jar | 84.8% | 89.6% |
| jar + dot law | 84.7% | 88.2% |
| jar + dot law + direction v1 | 82.1% | 84.8% |

Direction v2 real lane shares: paired 59.8%, explore 17.3%, chase 13.0%, winner 6.1%,
repeat 3.9%, contrast 0.0%; steps shrink 87%, grow 13%.

### 4.4 Long-delay recall (8 symbols, chance 12.5%)

| delay | 20 | 100 | 500 | 1,000 |
|---|---|---|---|---|
| standard reservoir | 100% | 100% | 14.0% | 12.2% |
| LSTM (untuned) | 100% | 15.0% | 12.2% | — |
| jar told the goal, no opt-out | 88.6% | 16.2% | — | — |
| opt-out jar told the goal | 100% | 100% | — | — |
| opt-out jar trained at 100 (then 500) | — | 98.8% | 91.6% (98.4%) | 98.6% (99.6%) |

Cost at delay 100, same CPU: jar training 5.8 min (~1e12 ops), LSTM 1 min (~3e12),
reservoir 1 s (~1e9). Running cost per step: jar ~6,000 ops, reservoir ~25,000, LSTM ~140,000.
**Measured in section 11.5:** in real time, streaming, the compiled jar runs 3-6x slower than the LSTM (which fails the task) and 2.7-4.2x faster than a transformer with cache (which solves it).

### 4.5 Replication

| protocol | seeds | success (≥ 90% at 100) | mean recall 100 / 500 / 1,000 |
|---|---|---|---|
| v1: 60 rounds at 100 | 1–10 | 6/10 (CI 31–83%) | 89.6 / 84.7 / 82.4% |
| v2: 40 at 20, then 40 at 100 (pilot on failed) | 2, 3, 5, 7 | 4/4 | — |
| v2, no memory law | 11–20 | 7/10 (CI 40–89%) | 92.3 / 83.5 / 80.8% |
| v2 + memory law | 21–30 | 10/10 (CI 72–100%) | 100.0 / 99.9 / 100.0% |
| **v2 + memory law, final** | **21–50** | **30/30 (CI 89–100%)** | **100.0 / 99.9 / 100.0%** |

Failure modes without the memory law: old memories not cleared (35–37% of wrong answers
= previous symbol; weaker bowl pull 0.025–0.029 vs ≥ 0.032), and no stable memory cell.

### 4.6 Realistic tests (predictions made first)

Mixed noise (every line noisy), delay 50:

| noise σ | 0 | 0.1 | 0.3 | 0.6 |
|---|---|---|---|---|
| best any system can do (theory) | 100% | 100% | 95.2% | 60.8% |
| memory jar, predicted | 100% | 100% | 19.3% | 12.5% |
| memory jar, measured | 100% | 100% | 16.3% | 12.2% |
| jar without memory law | 100% | 18.0% | 16.6% | 9.2% |
| reservoir | 100% | 100% | 18.7% | 12.7% |

Forgetting, skill A then skill B, 3 seeds: memory jar A after B 13.0% with old readout,
100% with refitted readout; reservoir 100% (never trains).

### 4.7 Routing law: three skills in sequence (seeds 61–63)

| seed | A | B | C | A after B / C (orig. readout) | B after C | claimed A/B/C | owned |
|---|---|---|---|---|---|---|---|
| 61 | 100% | 100% | 100% | 100 / 100% | 100% | 20 / 6 / 4 | 30/64 |
| 62 | 100% | 73.8% | 100% | 100 / 100% | 73.8% | 16 / 8 / 3 | 27/64 |
| 63 | 100% | 100% | 62.0% | 100 / 100% | 100% | 14 / 5 / 6 | 25/64 |

Zero forgetting; alarms 0; pool never ran out. Weak point: later skills claim fewer cells.

### 4.8 Two fixes for new-skill learning (run 2026-09-28, `FIXES=1`)

Fix 1: reset every unowned player to fresh settings before each new skill.
Fix 2: the optimizer searches only free players' settings (owned coordinates never proposed).
Same seeds 61-63 as the baseline, so the comparison is paired. Result: **all 9 skills 100%**,
zero forgetting kept, later skills claim 2x more cells. Details in section 10.

## 5. The five laws

All five were authored by the user's superoptimizer ("the sphere"). Each is a
branchless priority ladder over one measured byte: lanes are computed, the lowest set
mask bit wins (EMIT(m) = m & -m, then ctz), one act out. Each file includes an
independent branchy oracle and a self-check over all 256 words. Verbatim originals:
`dotlaw/originals/`; trimmed copies with a `table` mode: `dotlaw/*.c`.

| law | decides | bits (0..7) | acts |
|---|---|---|---|
| dot (`dot.c`) | WHEN a dot acts | BEAT, DEAD, KEEPALIVE, CONVERGED, CAPPED, NEARFREE, CROWDED, RESEEDED | RESTART, DRIFT, PREDICT, (reserved), PROMOTE |
| direction v1 (`direction.c`) | WHERE / how far | IMPROVED, WINFRESH, PAIRED, SPREAD, STALE, NEARFREE, AGREE, LATE | 6 lanes × 3 steps |
| direction v2 (`direction_v2.c`) | WHERE / how far | IMPROVED, WINNING, ESTIMATE, SPREAD, STALE, NEARFREE, CONFIRMED, LATE | ladder REPEAT > PAIRED > WINNER > CONTRAST > EXPLORE > (reserved) > CHASE, × SHRINK/HOLD/GROW |
| memory (`memory.c`) | per dot, per step in the running jar | MARK, ASK, CELL, LOADED, DRIFTED, NEARFREE, NOISY, RECENT (k = 4) | CLEAR > HOLD > TAKE > RELEASE > (reserved) > FOLLOW |
| routing (`routing.c`) | per player, per optimizer round | OWNED, CELL, HELPS_NOW, HELPS_OLD, CONSOLIDATE, POOL_LOW, STALLED, CLAIMED | KEEP > FREE > CLAIM > (reserved) > TUNE |

Verification (2026-09-28, originals, `cc -O2`, the later four with `-Wall -Wextra -Werror`):
dot TOTAL 0 violations; direction TOTAL 0 violations; direction v2, memory, routing CLEAN
0 checks failed.

Implementation notes that matter:
- Memory law hard precondition: the body presents the symbol's input for the whole RECENT
  window (k = 4); with k = 1 every symbol after the first is silently lost.
- Routing law HELPS_NOW: the law's "ablate one and see" definition claimed nothing because
  memory cells are redundant (pilot: 17 cells, 0 claims). Measured instead as individual
  relevance: a player alone (3-coordinate readout) decodes the skill above
  0.125 + 3·SE on held-out data. **The superoptimizer should formalize this in the next version.**
- POOL_LOW and STALLED are inert by design (they appear in no term).

## 6. Mathematics

### 6.1 Mixed-noise recall (derived before the test)

Setup: 8 one-hot symbols, Gaussian noise of strength σ on every line (symbols and flags),
delay D, flag threshold τ = 0.5, Q(x) = P(N(0,1) > x), φ and Φ the standard normal pdf/cdf.

**Best any system can do** (symbol seen once through noise, ideal decode):

  P_dec(σ) = ∫ φ(z) · Φ((1 + σz)/σ)^7 dz

i.e. the true line (1 + noise) beats the maximum of 7 noise lines.

**Memory survival under the memory law**: the real "remember" flag must be seen, and no
false flag may fire in any of the D delay steps (a false flag clears the cells and stores junk):

  P_s(σ, τ, D) = (1 − Q((1 − τ)/σ)) · (1 − Q(τ/σ))^D

**Predicted recall** (a destroyed memory answers at chance):

  recall = P_s · P_dec + (1 − P_s)/8

**Jar without the memory law**: noise piles up in the cells as a random walk, so the effective
noise is σ√D, giving recall ≈ P_dec(σ√D).

Numbers at D = 50:

| σ | P_dec (ceiling) | memory law τ = 0.5 | memory law, best τ | no memory law |
|---|---|---|---|---|
| 0 | 100% | 100% | 100% | 100% |
| 0.1 | 100% | 100% | 100% (τ = 0.54) | 52.5% |
| 0.3 | 95.2% | 19.3% | 63.8% (τ = 0.82) | 22.8% |
| 0.6 | 60.8% | 12.5% | 14.2% (τ = 0.97) | 17.2% |

**Noise bound** (largest σ with P_s ≥ 0.9, τ = 0.5): σ ≤ **0.174** (D = 50), **0.162**
(D = 100), **0.135** (D = 1,000). Longer delays give more chances for a false flag.

Conclusion: holding is immune to noise; flag detection is the weak point. Detection over
several steps or by episode timing could in principle approach the P_dec ceiling.

### 6.2 Forgetting (derived before the test)

- The jar's learned settings θ_i (gain, bowl, friction, gates, chase) are **shared** across
  skills. The state that stores skill A depends on exactly those numbers.
- **Zero forgetting iff** learning B leaves the settings of A's memory cells unchanged: then
  A's state trajectories are identical, so A's old readout is still exact. Nothing in plain
  training protects them, so forgetting with the old readout was predicted (measured: 13%).
- **Recoverability**: A's input lines are fixed and never trained. While any memory cell
  remains, the 8 symbols still map to distinct states, so a refitted linear readout recovers A
  (predicted ≈ 100%, measured 100%). A linear readout cannot create information, so the
  information was intact: forgetting was a routing problem.
- Reservoir: body never trains, so zero forgetting by construction.
- The routing law makes the zero-forgetting condition hold **by construction**: owned players
  are never changed (KEEP is top priority) and each skill's readout reads only its owned
  players, so its input to the readout is bit-identical after any later training.
  Measured: exact equality on 9/9 re-tests.

### 6.3 Statistics

Success rates use the Wilson 95% interval:
  center = (p + z²/2n)/(1 + z²/n),  half-width = z·√(p(1−p)/n + z²/4n²)/(1 + z²/n),  z = 1.96.
30/30 → 89–100%; 10/10 → 72–100%; 7/10 → 40–89%; 6/10 → 31–83%.

## 7. What did not work (kept on purpose)

- As a standalone learner, the game never beat backprop, kNN or random features on static data.
- Tag passing / chase often added nothing (≤ 0.3 pt) or hurt (features, few-shot).
- Direction law v1 made fine-tuning worse (82.1% vs 84.7%); NEARFREE was the normal state
  and sent dots exploring with shrinking steps.
- Jar LM is 14 points behind an LSTM; nested jars are worse than one.
- Mixed noise ≥ 0.3 destroys memory (flag detection).
- A transformer trained at delay 1,000 also gets 100%, in 80-120 s of one thread, 7-10x cheaper than the jar's 799 s (section 11).
- The jar trains 5-8x slower than a transformer run at delay 1,000 (612 s compiled vs 80-120 s). Running, fairly measured (section 11.5), it is the fastest model that solves delay 1,000 but 3-6x slower than an LSTM, which cannot.
- Later skills under the routing law formed fewer cells (2 of 6 below 90%); fixed by the two fixes (section 10).

## 8. Open problems and next steps

1. Two fixes worked (9/9, section 10): make them default; replicate on fresh seeds; test 5+ skills until the pool runs out.
2. Flag-detector law: read the flag over several steps / by timing, to approach the P_dec ceiling.
3. Routing law v2: HELPS_NOW as individual relevance, formally.
4. Scale: 32 symbols and 128 players done (12/12). Next: several items at once, 256+ symbols, real sequence data.
5. Rivals and fair speed test done (sections 11.4-11.5). Next: compile the jar's training loop end to end; a hand-written kernel; train-short/test-long on real sequence data.
6. Reddit post: drafted with honest numbers, **not posted**; needs the subreddit and explicit OK.

## 9. Reproduce

```bash
python3 pool_results.py replicate_mem 21 50
```
```bash
cd dotlaw/originals && cc -O2 -Wall -Wextra -Werror -o /tmp/routing routing.c && /tmp/routing
```
```bash
PROTOCOL=v2 JAR=memory OUT=replicate_mem python3 replicate.py 21
```
```bash
python3 realistic.py
```
```bash
python3 routed.py 3 61 62 63
```
```bash
FIXES=1 OUT=routed_fixes python3 routed.py 3 61 62 63
```

```bash
SYMBOLS=32 PLAYERS=128 PROTOCOL=v2 JAR=memory OUT=scale/K32_N128 python3 replicate.py 2 71 72 73
```
```bash
SYMBOLS=32 OUT=race_models python3 race_models.py 2 100,1000 71,72,73
```
```bash
python3 summarize_scale.py
```

Needs Python 3, numpy, torch, scikit-learn. All runs are seeded.

## 10. Two-fixes results (run 2026-09-28, 64 min, `routed_fixes/`)

| seed | A | B | C | A after B / C (orig. readout) | B after C | claimed A/B/C | owned |
|---|---|---|---|---|---|---|---|
| 61 | 100% | 100% | 100% | 100 / 100% | 100% | 20 / 10 / 10 | 40/64 |
| 62 | 100% | **100%** (was 73.8) | 100% | 100 / 100% | 100% | 16 / 13 / 12 | 41/64 |
| 63 | 100% | 100% | **100%** (was 62.0) | 100 / 100% | 100% | 14 / 19 / 9 | 42/64 |

- Every skill learned to 100%: 9/9, against 7/9 without the fixes. Both failures are gone.
- Zero forgetting still holds: 9/9 re-tests with original readouts are exact. Alarms: 0.
- Why it worked: later skills claim far more memory cells (B 10-19, was 5-8; C 9-12, was 3-6),
  because free players start fresh and every optimizer move lands on a free player.
- New cost: more players are used per skill (40-42 of 64 owned after 3 skills, was 25-30).
  At about 10-13 cells per skill, a 64-player jar has room for roughly 2 more skills; pool
  exhaustion (POOL_LOW) becomes the next limit to test.
- Caveat: 3 seeds. It is a paired comparison on the same seeds, but it is not a replication study.

## 11. Scale, rival models and cost (2026-09-28, small scale)

Predictions: `PREDICTIONS_scale.md`, committed (d4b7235) before any run. Code: `replicate.py`
(env SYMBOLS, PLAYERS), `race_models.py`, `summarize_scale.py` (rebuilds every table below from
the saved files), `cost_bench.py`. Results: `scale/K*_N*/`, `race_models/`.

### 11.1 More symbols, more players (memory jar, protocol v2, seeds 71-73)

| symbols | players | success | recall 100 / 500 / 1,000 | controls (chance) | cells | CPU-min/seed |
|---|---|---|---|---|---|---|
| 16 | 64 | 3/3 | 100.0 / 99.9 / 100.0% | 6.1-6.4% (6.3%) | 17-22 | 27 |
| 32 | 64 | 3/3 | 99.9 / 100.0 / 100.0% | 2.9-3.3% (3.1%) | 16-25 | 29 |
| 8 | 128 | 3/3 | 100.0 / 100.0 / 100.0% | 12.7-14.7% (12.5%) | 19-23 | 50 |
| 32 | 128 | 3/3 | 99.9 / 99.9 / 100.0% | 2.7-3.1% (3.1%) | 34-36 | 53 |

12/12 succeeded (Wilson 95% CI 76-100% pooled), lowest single score 99.8%.

**Why it works (the math, checked):** after CLEAR then TAKE a cell sits exactly at
TICKS * gain * tanh(W x_symbol), and HOLD keeps it there, so K symbols are K fixed points. K points
in general position in d dimensions are linearly separable under every labelling when
d >= K - 1; each cell gives 3 dimensions, so a readout is guaranteed once
cells >= ceil((K - 1) / 3): 3 (K = 8), 5 (K = 16), 11 (K = 32). Measured cells: 16-36, all above
the bound. TAKE is applied after the wall step, so held cells lose no dimension to the wall.

### 11.2 Rivals trained with backprop (same task; seed s uses the jar's own test episodes)

| model | at 100 | trained at 100, tested at 1,000 | trained at 1,000 |
|---|---|---|---|
| memory jar | 100% | 100% on every seed (8, 16, 32 symbols; 12/12 plus 30/30 earlier) | not needed |
| transformer (2 layers, width 64, ~100k weights) | 100% | fails: 17.9% (8 sym), 3.7% (32 sym) | **100%, 6/6 seeds** (2-3 epochs at the chosen rate) |
| Mamba-style SSM (2 layers, ~67k weights) | 100% | unreliable: 100 / 39 / 52% (8 sym), 52 / 99 / 97% (32 sym) | fails: chance, 6/6 seeds |
| LSTM, tuned (128 hidden) | chance | chance | chance |
| reservoir (500 units) | 100% | - | chance |

All cells are 3 seeds (71-73); learning rate picked on seed 71's validation.

- The transformer solves the task outright when trained at the length it is tested on, and
  cheaply (80-120 s of one CPU thread at delay 1,000). It cannot carry a delay-100 skill to 1,000.
- Mamba is the reverse: it cannot learn at 1,000 from scratch, and a delay-100 skill carries
  over on only 3 of 6 seed/symbol pairs at >= 90%; it depends on seed and learning rate.
- The jar is the only model tested that learns at 100 and holds at 1,000 on every seed, with no
  gradients. It is **not** the only model that can solve delay 1,000: the transformer can, if
  trained there, faster and cheaper.
- Fairness notes: backprop models reset per episode while the jar runs continuously (harder for
  the jar); every backprop model got a learning-rate search, the jar used fixed settings.

### 11.3 Predictions vs results

| prediction | result |
|---|---|
| jar 3/3 at 16 and 32 symbols (needs >= 5 / >= 11 cells) | correct: 3/3 and 3/3, 16-25 cells |
| jar 3/3 at 128 players, ~2x cost | correct: 3/3 and 3/3, 1.9x CPU per seed |
| transformer ~100% at 100 and 1,000 | correct when trained at that length |
| transformer may fail trained at 100, tested at 1,000 | correct: fails (2-15%) |
| Mamba ~100% at both delays | **wrong** at 1,000 from scratch: chance |
| Mamba carries 100 -> 1,000 | mostly correct: 100% (8 sym), 52-99% (32 sym) |
| tuned LSTM solves 100 | **wrong**: chance everywhere |
| reservoir 100% at 100, lower with 32 symbols | half wrong: 100% with 32 symbols too |
| reservoir chance at 1,000 | correct |
| the jar will not be the only model that recalls at 1,000 | correct: the transformer does |
| jar training costs about 1-2 epochs of LSTM or Mamba, less than the transformer at 1,000 | **wrong**: jar 799 s = ~12 Mamba epochs at 1,000, 7-10x a successful transformer run (80-120 s) |
| reservoir 100-1,000x cheaper to train | correct: ~6 s at delay 100, ~130x cheaper than the jar |
| jar cheapest to run once trained (fewest operations per step) | **half right** (fair retest, 11.5): fastest of the models that solve delay 1,000 (45.8 ms vs transformer 124.6 at batch 1), but 3-6x slower than LSTM and reservoir, which fail |

### 11.4 Cost (clean: one CPU thread, idle machine, `cost_bench.py`)

Training, per unit and per run:

| model | unit cost | units used | one successful run | incl. learning-rate search |
|---|---|---|---|---|
| memory jar (protocol v2) | 3.6 s per round at 20, 16.4 s at 100 | 40 + 40 rounds | **799 s** | none needed (fixed settings) |
| transformer at 1,000 | 40.1 s per epoch | 2-3 (chosen rate) | **80-120 s** | 13 epochs, 521 s |
| transformer at 100 | 1.3 s per epoch | 2-5 | 3-7 s (but fails at 1,000) | ~15 s |
| Mamba at 100 | 7.1 s per epoch | 7 | 50 s (carry-over unreliable) | ~210 s |
| Mamba at 1,000 | 65.5 s per epoch | 13-19 | fails | fails |
| LSTM at 1,000 | 9.2 s per epoch | 9-19 | fails | fails |
| reservoir | - | - | ~6 s at 100 | 4 settings |

### 11.5 Speed retest (flaws fixed; `speed_retest.py`, `jar_fast.py`)

Flaws in the first cost test (`cost_bench.py`): (1) different jobs: LSTM, transformer and Mamba
processed whole episodes in parallel while the jar stepped one input at a time in a Python loop;
(2) different batch sizes (jar 200, rivals 50); (3) no warm-up and a single sample for training
units; (4) unequal optimization: one jar step launches ~340 separate small tensor operations
(331 us per step at batch 1, ~1 us each, almost all overhead), while the LSTM step is one fused
kernel; (5) the Mamba-style model was also unfused.

Fixes: every model runs STREAMING (one step at a time, state carried) at batch 1 and 200, plain
and compiled with torch.compile, warm-up first, median of 3. The jar step was rewritten as one
fixed tensor program (`jar_fast.py`) so it can be fused. Checks: plain fused jar vs original,
300 steps x 200 streams: difference exactly 0 (bit-identical). Compiled: rounding differs by
1e-7 at step 0, then a catch decision flips in 1% of games at step 1 and the chase diverges
(chaotic), while memory cells stay exactly identical, so recall at delay 100 is unchanged (100%).

Running cost, streaming, ms per 1,000-step episode per stream, one thread (best of plain and
compiled for each model):

| model | solves delay 1,000? | batch 1 | batch 200 |
|---|---|---|---|
| **jar, fused + compiled** | **yes, every seed** | **45.8** | **6.8** |
| jar, original code | yes | 322 | 11.1 |
| transformer with key/value cache | yes, if trained at 1,000 | 124.6 | 28.3 |
| Mamba-style, compiled | unreliable (3 of 6) | 65.6 | 5.7 |
| LSTM | no (chance) | 15.1 | 1.2 |
| reservoir | no (chance) | 12.7 | 1.7 |

Whole episode at once (offline reference, batch 50): LSTM 1.6, transformer 6.7, Mamba 12.0.

- Among models that solve delay 1,000, the compiled jar is the fastest when streaming:
  2.7x faster than the cached transformer at batch 1, 4.2x at batch 200. Offline, a transformer
  processing whole episodes in parallel (6.7) matches it.
- LSTM and reservoir are 3-6x faster than the jar but cannot do the task.
- Compiling cut the jar's latency 7x (322 -> 45.8); the first test measured Python overhead.

Training, re-timed with warm-up (seconds, one thread):

| | jar, original | jar, fused + compiled | transformer at 1,000 | Mamba at 100 |
|---|---|---|---|---|
| unit | 3.57 / 16.45 per round (20 / 100) | 2.71 / 12.60 | 39.7 per epoch | 6.8 per epoch |
| one working model | 800 | **612** | **80-120** (2-3 epochs) | 48 (carry-over unreliable) |
| including learning-rate search | - | - | ~516 on the first seed | ~200 |

Compiled practice losses match the original to within 1.1e-4. Training stays the jar's weak
side: 5-8x a transformer run once its learning rate is known; about equal if the transformer's
learning-rate search is counted (the jar used fixed settings).

**Correction to 11.4 and to section 4.4:** "the jar runs 7.6x slower than an LSTM" came from the
flawed test. Fairly measured, the jar runs 3-6x slower than an LSTM (which fails the task) and
2.7-4.2x faster than the only model that reliably solves delay 1,000 (a transformer trained there).

## 12. The jar as the memory part of a text-writing system (2026-09-30)

Predictions: `PREDICTIONS_memory_module.md` (commit ca4364f, before the run). Test:
`memory_module_test.py`, results in `memory_module_results.json`. Jar: trained 128-player,
32-symbol memory jar (seed 71, 36 memory cells). A writing system would hand it a word
embedding (unit vector in R^32) instead of a one-hot symbol; 50,000 random word embeddings.

| test | prediction | result |
|---|---|---|
| keep: 1,000 words held 1,000 noisy steps | exactly unchanged | **max difference 0.0** |
| store: nearest-template decode, exact reads | 100% at 32 / 1k / 10k / 50k words | **100% at all four** |
| noisy reads, 50,000 words, r = 0.5 / 1.0 / 1.5 / 2.0 | fine to 0.5, failing near 1.0 | **100 / 100 / 90.9 / 56.0%** |
| noisy reads, 1,000 words, r = 1.5 / 2.0 | - | 99.4 / 89.3% |
| look up value by key, 4 pairs, jar + linear readout | ~25% (one fixed slot) | **31.8%** |
| same, host compares query with stored keys | 100% | **100%** |

Math that held: storage is exact (HOLD copies the cell), and nearest-template decoding is an
affine linear readout, argmax_k (t_k . z - |t_k|^2 / 2), so any number of distinct stored words
can be decoded; key -> value lookup is a selection, not an affine function, so the jar's linear
readout cannot do it (memory cells never meet the query inside the jar).

Math that was wrong: I predicted the stored words would span only 32 dimensions (the embedding
size), making noisy reads fail near r = 1. The tanh bends the 32-dim embedding into all 108
dimensions (matrix rank 108 of 108), so noise tolerance was better than predicted (100% at
r = 1 with 50,000 words). The union bound using the full 108 dimensions is too optimistic at
r >= 1.5 (predicted <= 2.4% error at 50k, measured 9.1%), because neighbouring words on the
32-dim surface sit closer than typical pairs.

Verdict: yes as exact, compact word storage (108 numbers per word, any delay, 50,000-word
vocabulary, robust to read noise up to about one coordinate spread); no as a memory that can
look things up by itself: a host model must do the lookup (as attention does). Untested: an
actual writing model using it.

## 13. Generalization, step 1: the concept law (experiment branch, 2026-10-01)

The user's idea: treat the jar like a brain and give each cell more laws, so cells form
concepts (vector generalization) instead of exact copies. Step 1 of 3 (then partial-cue recall,
then rule generalization). Law: `dotlaw/originals/concept.c`, written by the user's
superoptimizer from `prompts/concept_law_prompt.md`; self-check CLEAN (all 2^32 inputs);
Python port `concept_jar.py` matches the compiled C on all 256 bytes. Predictions:
`PREDICTIONS_concept.md` (commit 6b9c3e2, before any run). Test: `concept_test.py`, results in
`concept_results.json`. MNIST pixels centred by the mean unlabelled training image; the
fewshot.py protocol (settings on 3 practice draws, 10 fresh test draws, all 10,000 test images).

S1, learning from k examples per digit (test accuracy, mean of 10 draws):

| model | k = 1 | k = 5 | k = 10 | k = 50 |
|---|---|---|---|---|
| **jar with concept cells** | **48.3%** | **67.8%** | **75.5%** | **86.9%** |
| nearest neighbour (pixels) | 45.2% | 64.3% | 72.7% | 85.5% |
| backprop neural network | 47.7% | 69.1% | 76.6% | 87.7% |
| backprop conv network | 52.4% | 75.2% | 82.7% | 92.2% |
| jar before (energy + positions) | 15.7% | 28.2% | 35.9% | 52.9% |

S2, full data: picked on validation (rho 0.6, 3 passes): **95.8% test with 2,000 cells**,
27x fewer cells than the 55,000 training images (target >= 95% with <= 2,000: met).

S3, digits 0-4 then 5-9 (follow-up with room for both phases, 4,000 cells):
- digits 0-4: 99.4% -> 97.3% overall; reading only the old concepts: 99.4% -> **99.4%**;
- digits 5-9 learned to 95.7%; 661 of 1,974 old concepts moved (REPEL); frozen variant: 0
  moved, same 97.3%, so the drop is not drift: new digits that resemble old ones (4/9, 3/8)
  capture some old test images, as with any classifier given new classes.
- In the run as first specified (2,000 cells shared), digits 0-4 used 1,974 cells, so 5-9 only
  reached 62.4%: a pool-size limit, not forgetting (0-4: 99.4% -> 99.1%).

Predictions vs results: P1 (72-78% at k = 10, about NN at k = 1): correct (75.5%, 48.3%). P2
(93-96% with <= 2,000 cells): correct (95.8%). P3 (S3 not exactly unchanged; drift > 0; a few
points lost; freezing gives zero drift but keeps the competition): correct, and the law's own
claim that S3 follows from the ladder was not right, because REPEL moves old winners.

Verdict: concept cells turn the jar from the worst few-shot learner tested (35.9%) into one
level with a backprop network (75.5% vs 76.6% at k = 10), above nearest neighbour at every k,
behind a convolutional network. This is prototype learning (in the family of LVQ / ART), now as
an exhaustively verified per-cell law.

## 14. Generalization, step 2: the relate law (experiment branch, 2026-10-01)

Concept cells recognize; this law lets them RELATE through sparse directed links (8 per cell).
Law: `dotlaw/originals/relate.c` (user's superoptimizer, from `prompts/relate_law_prompt.md`),
self-check CLEAN with no dead rung (range by construction); Python port `relate_jar.py` matches
the compiled C on all 256 bytes. Predictions: `PREDICTIONS_relate.md` (commit 4bace66, before any
run). Test: `relate_test.py`, results `relate_results.json`.

A flaw in my prompt, found before running: STALE = "unused for 50 windows". Counted over all
windows, a pair rehearsed every ~1,000 windows is pruned between showings (its link reaches only
0.657, never STRONG). Both versions were run; the law is identical, only the body's count differs:
global (as specified) and own (counted only in windows where the cell itself is active).

| test (target) | global fade | own fade |
|---|---|---|
| T1 key -> value, 1,000 word pairs (>= 90%; chance 0.1%) | 4.9% (predicted ~5%) | **100%** |
| T3 chains A->B->C->D from separate pairs, 2 / 3 hops (90% / 80%) | 0.5% / 0% | **100% / 100%** |
| T4 500 old pairs kept after 500 new (>= earlier) | 9.8% -> 9.8% | **100% -> 100%** |
| T2 top half -> completed digit recognized (>= 85%) | 80.0% (only 4.9% of tops kept a link) | **85.1%** |
| T2 bottom-half pixel error (< average fill 0.753) | 0.750 | 0.749 |

T2 references (same fixed classifier, 1-NN on full training images): true test images 96.8%;
filling with the average bottom half 79.6% (error 0.753); nearest-neighbour completion (the
training image with the closest top half) 89.6% (error 0.713).

Predictions vs results: 7 of 8 cells correct. Wrong: T2 with global fade. I predicted top cells
are active often enough for their links to become STRONG and survive; but each individual
top -> bottom pairing recurs rarely (2,000 x 2,000 possible pairs), so those links were pruned
too (80.0%, mostly the average-fill fallback).

Verdict: with use-it-or-lose-it fading, the relate law gives the jar exact associative memory
(key -> value 100%, up from 31.8% without relations), multi-step chains it was never shown
(A -> C, A -> D: 100%), and protected old relations (100% kept). Partial-cue completion passes its
targets only barely (85.1%; error 0.749 vs 0.753) and loses to plain nearest-neighbour completion
(89.6%, 0.713): a link to an averaged bottom-half prototype is a blurry completion.

## 15. Generalization, step 3: the rule law (experiment branch, 2026-10-01)

A rule is what many pairs share: the same shift in concept space. A rule cell holds that shift
(the mean offset of the examples it won) and applies it to inputs it never saw, answering only
on evidence: the rule must fit the context, have >= 3 supporting examples, and land on a known
concept; otherwise the jar abstains. Law: `dotlaw/originals/rule.c` (user's superoptimizer, from
`prompts/rule_law_prompt.md`), self-check CLEAN, every rung live, range by construction; port
`rule_jar.py` matches the compiled C on all 256 bytes. Predictions: `PREDICTIONS_rule.md`
(commit 451f6bc, before any run). Test: `rule_test.py`, results `rule_results.json`.

Setup (synthetic, as the targets specify): 200 base concepts in R^64, 5 hidden rules (random
shifts of length 1); vocabulary of 3,200 concepts (bases, one-step and two-step targets), each
its own concept cell; 20 example pairs per rule, shuffled, rule identity never given; test cues
are 100 bases never in any pair. rho_r = 0.8, rho_c = 0.9, fixed.

| test (target) | predicted | result |
|---|---|---|
| U1 unseen cues, 500 queries (>= 90% right, <= 2% wrong) | >= 99%, 0% wrong | **100% right, 0% wrong**; exactly 5 rule cells, 20 examples each |
| U2 context fits no learned rule (>= 95% abstain) | ~100% | **100% abstain** |
| U3 example noise 10% (>= 85% right) | >= 99% | **100%** |
| U4 50 exceptions (>= 95% own partner), regular cues still U1 | ~100% / ~100% | **100% / 100%**; the 50 exceptions made 50 one-example rule cells, none confirmed, none ever answered |
| U5 two rules in a row, never shown (>= 80%) | ~100% | **100%** |

Noise sweep (not a target): right 100 / 98 / 0 / 0 / 0% at noise 30 / 50 / 75 / 100 / 150%, and
**wrong 0% at every level**: past ~75% noise (where offset cosines fall to the 0.8 vigilance, as
the math predicted) examples stop agreeing, each makes its own unconfirmed rule cell, and the jar
falls silent instead of answering wrongly.

Predictions vs results: all correct. Honest caveat: these tests are idealized, because the rules
are exact shifts, so near-perfect scores were the mathematical expectation; they confirm the
machinery and the no-hallucination guarantee. Real data, where relations are only approximately
shifts (for example word analogies), is the real test and has not been run.

Steps 1-3 together: concept cells generalize to unseen inputs (few-shot 35.9% -> 75.5%), relate
links connect concepts and chain them (key -> value 100%, 3-hop chains 100%), and rule cells
abstract shifts and apply them to new inputs, compose them, honour exceptions, and abstain rather
than hallucinate. Each is one exhaustively verified per-cell law.

## 16. The rule law on real data: word analogies (experiment branch, 2026-10-01)

Data (downloaded with the user's permission, kept out of git in data/): GloVe 100-d vectors
(Wikipedia + Gigaword; 30,000 most frequent words, unit length) and Google's analogy set (14
categories). Every word is its own concept cell. Each category's distinct pairs: 50% train /
25% validation / 25% test (231 train pairs; 336 validation and 384 test queries, each test pair
asked 3 times with different context pairs). The jar learns rules from all training pairs mixed
together, never told the category; cue and context words are excluded from answers (standard).
Predictions: `PREDICTIONS_analogy.md` (commit df35e84, before any run). Test: `analogy_test.py`,
results `analogy_results.json`. The rule law and body are unchanged (the body gained the answer
exclusion and records which cell took each example).

| test set, 384 queries | right | wrong | abstain |
|---|---|---|---|
| **jar, best effort** (rho_r 0.4, picked on validation) | **65.4%** | **19.8%** | 14.8% |
| 3CosAdd, the classic method (one context pair) | 65.9% | 34.1% | 0 |
| **jar, careful** (rho_r 0.4, landing 0.85; follow-up grid) | 31.0% | **1.3%** | 67.7% |
| 3CosAvg, mean offset of the category, category GIVEN (oracle) | 78.9% | 21.1% | 0 |

- Same right answers as the classic method (65.4% vs 65.9%, within noise: ~2.4 points standard
  error) with 42% fewer wrong answers: precision when answering 76.8% vs 65.9%.
- The jar discovered the categories by itself: 48 rule cells (16 confirmed), and 92% of training
  pairs sit in a cell whose majority category is their own.
- Careful mode answers a third of the questions at 96% precision (31.0% right, 1.3% wrong).
- It does not reach the oracle that is told the category (78.9%): its rules fragment (48 cells
  for 14 categories, only 16 with >= 3 examples), so fewer examples back each rule.

Pre-registration note: the planned grid had NO setting with <= 2% wrong on validation (lowest
6.0%), so "careful" did not exist as planned. A stricter landing grid (0.75-0.9) was added
afterwards, chosen on validation only, and the test was run once; it is labelled a follow-up.

Predictions vs results: 3CosAdd 55-70% (65.9%, right); 3CosAvg 60-75% (78.9%, wrong: higher);
jar best effort right 50-70% (65.4%, right), wrong 25-45% (19.8%, wrong: better), abstain <= 10%
(14.8%, wrong); jar careful 5-25% right, <= 3% wrong (planned grid: no such setting; follow-up
31.0% / 1.3%). Whether the jar beats 3CosAdd on right answers: no, it ties; it beats it on wrong
answers.

## 17. The merge law: consolidating fragmented rules (experiment branch, 2026-10-01)

Why: on real analogies the rule law split 14 categories into 48 rule cells. The merge law runs in
a consolidation ("sleep") phase: each rule cell looks at its most similar rule; mutual nearest,
close, agreeing, unprotected pairs merge, the larger ABSORBing (exact pooled mean) and the smaller
DISSOLVing. Law: `dotlaw/originals/merge.c` (user's superoptimizer, from
`prompts/merge_law_prompt.md`), self-check CLEAN; "one absorber, one dissolver" is a source
identity (both acts are one shared condition times SMALLER / not SMALLER). Port in `rule_jar.py`
matches the compiled C on all 256 bytes; body `RulePool.consolidate`. Predictions:
`PREDICTIONS_merge.md` (commit ec1b681, before any run). Test: `merge_test.py`, results
`merge_results.json`.

A flaw in my prompt, found before running: with AGREE as specified (merged shift within cosine
rho_r of both parts), M2 and M3 conflict: at 75% noise two examples of ONE rule have cosine ~0.64,
below the 0.7 of M3's two DIFFERENT rules, and that AGREE passes any pair above cosine ~0.28. Both
versions were run (law identical): cos (as specified) and stat (the two shifts differ no more than
two samples of one rule would, using the pooled within-cell spread).

| test (target) | cos AGREE | stat AGREE |
|---|---|---|
| M2 noise 75%: cells (<= 10) | 100 -> 32 | 100 -> 71 |
| M2 right / wrong (>= 80% / <= 2%) | 0% -> **70.0%** / 0% | 0% -> 23.0% / 0% |
| M3 close rules (cos 0.7) kept apart, each >= 95% | merged: 61% / 39% right | **kept apart: 100% / 100%** |
| M4 protected cells bit-for-bit unchanged | yes | yes |
| M1 real analogies, best effort (>= 72% right, <= 20% wrong) | **70.6% / 15.9%** | 65.4% / 19.8% (1 merge) |
| M1 cells (<= 25), category purity (>= 90%) | 41, 81% | 47, 91% |
| M1 careful (>= 35% right, <= 2% wrong) | 30.7% / 2.3% | 31.0% / 1.3% |

Reference, no merging: 65.4% / 19.8%, 48 cells, purity 92%; careful 31.0% / 1.3%. Classic 3CosAdd:
65.9% / 34.1%.

- The as-specified merge improves the jar on real data: +5.2 points right and -3.9 points wrong,
  so it now beats the classic method on right answers too (70.6% vs 65.9%, ~2 standard errors),
  with half its wrong answers. The price: some categories over-merge (purity 92% -> 81%).
- The statistical version never false-merges (M3 perfect) but barely merges at all. Diagnosed
  cause: the first merges are the closest pairs, so the pooled spread they give underestimates
  the real noise, and the test then refuses most later merges (selection bias in my estimator).
- Why M2 stalls at 32 cells (cos): once a rule's fragments have merged, single stray examples sit
  at cosine ~0.8 from it, exactly the AGREE threshold, so about a quarter of them stay unmerged and
  unconfirmed; queries whose context is such a stray abstain (30%). Wrong answers stayed 0%.
- Targets met: M4 (both), M3 (stat). Not met: M2 (both), M1 cells / 72% / careful (both).

Predictions vs results: correct on M3 (both), M4 (both), M1 best effort ranges and careful ranges;
wrong on M2 cell counts (predicted 5-8: got 32 / 71), M2 right (predicted 40-60%: got 70% / 23%),
M1 cells (predicted <= 25: got 41 / 47), and the stat version's behaviour on real data (predicted
permissive: it was strict).

Next: an unbiased noise estimate for the statistical AGREE (so it can merge like the cos version
while keeping M3's protection), which would combine both versions' strengths.

## 18. Merge law v2: each rule's own spread decides (experiment branch, 2026-10-01)

v2 replaces v1's fixed merge threshold with each rule's own measured spread: a fragment joins a rule
if it FITS the larger rule's scatter; two confirmed rules merge only if CONSISTENT (their
difference explained by their spreads). Law: `dotlaw/originals/merge2.c` (user's superoptimizer,
from `prompts/merge_law_v2_prompt.md`), self-check CLEAN; "no false merges" (K5) is structural (with
both rules confirmed the law's mux reads only CONSISTENT). Port in `rule_jar.py` matches the
compiled C on all 256 bytes. Predictions: `PREDICTIONS_merge2.md` (commit 075d272, before the run;
follow-up prediction committed before the follow-up). Test: `merge2_test.py` (same tests and data
as v1).

| test (target) | v2 as specified | follow-up (singleton fit vs background) | v1 (cos) for reference |
|---|---|---|---|
| N1 75% noise: cells (<= 10) | 100 -> 100 (no merge) | 100 -> 48 | 100 -> 32 |
| N1 right / wrong (>= 70% / <= 2%) | 0% / 0% | 25.8% / 0% | 70.0% / 0% |
| N2 close rules kept apart (each >= 95%) | **yes, 100% / 100%** | **yes, 100% / 100%** | no, merged |
| N4 protected cells unchanged | yes | yes | yes |
| N3 real analogies best effort (>= 72% / <= 16%) | 65.9% / 19.8% (1 merge) | 65.9% / 19.8% | **70.6% / 15.9%** |
| N3 careful (>= 35% / <= 2%) | 31.0% / 1.3% | 31.0% / 1.3% | 30.7% / 2.3% |

Diagnosis (measured, not assumed): at 75% noise, same-rule examples have cosine 0.631 with spread
0.055 (I had assumed ~0.1), so the closest pairs reach only 0.786; yet every fragment's nearest
neighbour is the same rule (100%): the information to merge is there. v2 as specified asked two
single examples to pass the very vigilance (0.8) they failed when they became fragments, so
merging could never start. The follow-up let singletons merge against the background of
unrelated-rule cosines; pairs then formed (48 cells), but the next step uses the variance of
those two-example cells, which is biased low because they were formed from the closest pairs, so
growth stopped again. The same selection bias stalled v1's statistical version.

Predictions vs results: N2 and N4 right (both runs); N1 wrong (predicted 15-40 cells and 55-75%
right as specified; 65-75% for the follow-up); N3 wrong (predicted 68-73%: no gain).

Where this leaves merging: v1 as specified gives the real-data gain (70.6% / 15.9%, beating the
classic method) with a known risk of merging close but different rules; v2 gives the safety
guarantee with no gain. The open problem is an unbiased estimate of a rule's noise from small,
selected fragments (for example a shrinkage prior across rules); further measurement tweaks
after seeing these tests risk tuning to them, so the next attempt should be pre-registered with a
fresh check.

## 19. The replay law: sleep replay with leave-one-out (experiment branch, 2026-10-01)

Rules fragmented for two reasons the merge laws could not reach: ORDER (early examples split off
from half-formed rules and are never re-checked) and SELF (a fragment matches its own example
perfectly). The replay law re-homes every stored example in sleep-like sweeps, comparing it with
every rule's average WITHOUT that example; examples move to the best-fitting rule, emptied
fragments dissolve. Law: `dotlaw/originals/replay.c` (user's superoptimizer, from
`prompts/replay_law_prompt.md`), self-check CLEAN; "no example lost or duplicated" is a source
identity. Port in `rule_jar.py` matches the compiled C on all 256 bytes; body `RulePool.replay`
asserts conservation on every example and after every sweep. Protocol and predictions:
`PREDICTIONS_replay.md` (commit 1c58ff6, before any run), including FRESH synthetic worlds
(seeds 200-204) and a FRESH split of the analogy pairs, with settings chosen only on separate
development worlds / the fresh split's validation. Test: `replay_test.py`, results
`replay_results.json`. Pipeline: learn (rule law) -> replay -> merge (merge law v2).

Synthetic, fresh worlds (rho_r = 0.75, picked on development worlds; mean of 5 worlds):

| task | cells learn -> replay -> merge | right learn -> replay -> merge | wrong | target |
|---|---|---|---|---|
| 5 rules, 50% noise | 5 -> 5 -> 5 | 99.9% -> 100% -> **100%** | 0% | met |
| 5 rules, 75% noise | 81 -> 30 -> 20 | 15.3% -> 74.5% -> **84.3%** | **0%** | right / wrong met; cells (<= 10) not |
| two rules at cosine 0.7 | 5 -> 5 -> 5 | **100%** each | 0% | met: kept apart in 5/5 worlds |

Converged in <= 5 sweeps (synthetic) and <= 7 (real); conservation held on every example and sweep;
protected cells and their examples unchanged. At 75% noise the jar went from answering 15% to 84%
with zero wrong answers and never merged the close rules: the fragmentation problem that merge v1
(false merges) and v2 (no merges) could not solve is largely solved by replay plus merge v2.

Real analogies (384 test queries each split):

| split | method | right | wrong | abstain | cells, purity |
|---|---|---|---|---|---|
| fresh | **learn + replay + merge, best effort** | **68.8%** | 29.4% | 1.8% | 15, 86% |
| fresh | learn only, best effort | 66.1% | 27.3% | 6.5% | 29, 84% |
| fresh | 3CosAdd | 61.7% | 38.3% | 0 | - |
| fresh | learn + replay + merge, careful | 38.3% | 5.2% | 56.5% | 25, 93% |
| old | learn + replay + merge, best effort | 68.5% | 19.8% | 11.7% | 42, 93% |
| old | learn + replay + merge, careful | 31.0% | 1.8% | 67.2% | 42, 93% |

- On the fresh split the jar beats the classic method by 7.1 points and its own no-replay version
  by 2.7 points; on the old split replay + merge v2 gives 68.5% (no merging: 65.4%; merge v1:
  70.6% with false-merge risk).
- But P3's targets were not met: validation picked a loose vigilance (0.2) that answers almost
  everything, so wrong answers rose to 29.4%; and the careful setting, <= 2% wrong on validation,
  was 5.2% wrong on the fresh test: with ~100 validation pairs, a 2% guarantee does not transfer.
- The two splits differ a lot (3CosAdd 61.7% vs 65.9%), so comparisons are only fair within a split.

Predictions vs results: right on the picked vigilance (0.75), P1 at 50% noise, P2, P4, P5, P6, and
the fresh best-effort right (68.8% in 66-72%) and purity (86% in 85-92%). Wrong on 75%-noise cells
(predicted 5-12: 20) and right (predicted 60-80%: 84.3%, better), fresh best-effort wrong
(predicted 15-19%: 29.4%) and careful (predicted <= 2% wrong: 5.2%).

## 20. The feature law: cells born with feature learning (experiment branch, 2026-10-01)

Main problem found by then: the jar cannot learn its own features. Design: a memory jar keeps
experiences exactly; a thinking jar's cells are BORN with the feature law (Hebbian growth, lateral
inhibition, homeostasis, rebirth, critical period) and learn features from replay, no labels.
Law: `dotlaw/originals/feature.c` (user's superoptimizer, from `prompts/feature_law_prompt.md`),
self-check CLEAN; it resolved an overlap the prompt did not name (rebirth beats inhibition for the
one newborn cell) and made lateral inhibition hold on all 256 words. Port `feature_jar.py` matches
the compiled C on all 256 bytes. Protocol and predictions: `PREDICTIONS_feature.md` (commit e8e8e1e,
before any run). Test: `feature_test.py` (1,000 cells, each looking at the WHOLE image; concept
cells on the top-20 response codes; steps "as specified" (constant) and "decaying").

| target | as specified | decaying |
|---|---|---|
| G1 MNIST, 10 examples per digit (>= 82%; raw pixels 75.5%) | 78.1% | 77.8% |
| G1 k = 1 / 5 / 50 (raw pixels 48.3 / 67.8 / 86.9%) | 50.7 / 70.3 / 86.9% | 50.6 / 70.4 / 86.9% |
| G2 full MNIST, <= 2,000 concepts (>= 97.5%; raw pixels 95.8%) | 94.2% | 94.1% |
| G3 CIFAR-10 (>= 42%) | 35.1% | 35.3% |
| G4 5 more passes: features unchanged / concept test | 0% / 94.2% -> 10.2% | 5.1% / 94.1% -> 26.6% |
| G5 cells that won in the last pass (>= 95%) | 100% | 100% |
| G6 mean abs cosine between features (<= 0.3) | 0.111 (MNIST), 0.156 (CIFAR) | 0.113, 0.158 |
| cells matured | 0% | 5.1% (MNIST), 0.1% (CIFAR) |

- Homeostasis and diversity worked (every cell used, features distinct).
- Learned whole-image features help a little with few examples (+2.6 points at k = 10) but hurt on
  full data (94.2% vs 95.8%) and stay far below target on CIFAR-10 (35%).
- The critical period is essential: features that keep moving destroy the concepts built on them
  (94% -> 10%). As flagged before the run, the constant step made maturity impossible (my prompt).
- Diagnosis: a cell looking at a whole image learns another whole-image template, not a feature.
  Real features are small (patches) and built in layers, each locking before the next learns.
  This led to the development law (section 21).
- Predictions: right on maturity (0%), G1/G2 ranges, G3 failing, G5, G6; G4 failing as predicted.
- CIFAR-10 raw-pixel concept baseline: not completed (the run was stopped by a session restart).

## 21. The development law: patch features in layers with a critical period (experiment branch, 2026-10-01)

Law: `dotlaw/originals/develop.c` (user's superoptimizer, from `prompts/development_law_prompt.md`),
self-check CLEAN; HOLD/RECYCLE and LOCK/COOL are each one shared condition times a bit; RECYCLE (the
only act that raises a step) provably never touches a cell anything reads. Port in `develop_jar.py`
matches the compiled C on all 256 bytes. Predictions: `PREDICTIONS_develop.md` (commit 12c19c1,
before any run). Test: `develop_test.py` (+ `develop_eval.py`, which finished the concept
evaluations from saved representations after a session restart killed the first runs).
Architecture: 128 layer-1 feature cells (feature law, unchanged) on 7x7 patches (CIFAR 5x5x3),
pooled codes; layer 2 waits until layer 1 is >= 95% locked; concept cells on top (640 numbers).

| result | MNIST | Fashion-MNIST | CIFAR-10 |
|---|---|---|---|
| layer 1 locked after 20 passes (H4 target >= 95%) | ~68% | 69.5% | 55.5% |
| layer 2 started | never | never | never |
| cells used at the end (H5 target >= 90%) | 84% | 85% | 72% |
| 1 / 5 / 10 / 50 examples per class | **59.9 / 82.1 / 88.7 / 94.8%** | **53.6 / 67.9 / 71.9 / 77.5%** | - |
| backprop CNN, same protocol | 52.4 / 75.2 / 82.7 / 92.2% | 47.4 / 63.4 / 69.0 / 78.0% | - |
| backprop MLP, same protocol | 47.7 / 69.1 / 76.6 / 87.7% | 47.4 / 65.9 / 70.8 / 77.6% | - |
| concept cells on raw pixels | 48.3 / 67.8 / 75.5 / 86.9% | 46.5 / 62.4 / 66.3 / 74.1% | - |
| full data, concept cells | **98.3%** (1,776 cells; pixels 95.8%) | **86.2%** (pixels 84.0%) | **45.6%** (whole-image 35.1%; backprop MLP 43.3%) |
| H1: 5 more passes (Fashion) | - | locked cells unchanged (100%); concept test 86.19% -> 84.98% | - |

- Small patch features are the breakthrough the feature law alone was not: with no labels and no
  gradients, concept cells on them beat a backprop convolutional network at every few-shot size on
  MNIST and at 1-10 examples on Fashion-MNIST, reach 98.3% on full MNIST and 45.6% on CIFAR-10.
- The critical period did not close: layer 1 plateaued at 55-70% locked, so layer 2 never started
  (H4, H5 fail). Cause: a locked cell's threshold freezes too, so still-plastic cells out-compete
  it; it wins nothing in a window, is recycled (nothing read it yet), relearns, locks, and loses
  again. Locked cells never changed (H1 part met), but the ~30% still learning shifted the
  representation (86.19% -> 84.98%), so H1 as a whole fails.
- Predictions: right on full MNIST (96-98.5%: 98.3%), CIFAR (38-48%: 45.6%); k = 10 above the range
  (75-85%: 88.7%); wrong on staging (predicted lock within 1-2 passes), H1 and H5.

## 22. Big tests on bigger datasets (experiment branch, 2026-10-01)

Downloaded with permission (data/, not in git): BATS 3.0 (40 relation types), MSR (grammar
analogies), Fashion-MNIST. Predictions: `PREDICTIONS_big.md` (commit ab0202a, before any run).
Tests: `big_words_test.py` (fresh split seed 1, GloVe 100k vocabulary, settings on validation, test
once), Fashion through `develop_test.py` and `fashion_baselines.py`. The laws ran together where a
dataset gives them work (words: concept, rule, replay, merge v2; images: feature, development,
concept); they were run as task pipelines, not yet packaged as one literal jar object.

| words, test | jar (learn + replay + merge), best effort | jar careful | jar learn only | 3CosAdd | 3CosAvg, category given |
|---|---|---|---|---|---|
| BATS (1,443 queries) right / wrong | **29.5% / 60.8%** | 10.9% / 1.0% | 25.4% / 40.8% | 26.3% / 73.7% | 33.5% |
| BATS by group (inflectional / derivational / encyclopedic / lexicographic) | 69 / 7 / 34 / 7% | 32 / 1 / 11 / 0% | 58 / 8 / 33 / 2% | 61 / 11 / 24 / 9% | - |
| MSR (1,014 queries) right / wrong | **68.2% / 27.7%** | 26.6% / 3.2% | 63.7% / 30.1% | 59.3% / 40.7% | 74.3% |

- The jar beats the classic analogy method on both big sets (BATS +3.2, MSR +8.9 points) with far
  fewer wrong answers, and replay + merge add 4-5 points over learning alone. It does not reach the
  oracle that is told the category (BATS 33.5%, MSR 74.3%).
- Where offsets are consistent (inflections, encyclopedic facts) the jar gains most (69% vs 61%, 34%
  vs 24%); derivational and lexicographic relations (synonyms, antonyms, hypernyms) are not
  consistent shifts, and every method stays near 10% there.
- The careful mode's 2% promise again did not fully transfer to fresh test data (MSR 3.2%).
- Fashion-MNIST: in section 21 (patch features beat backprop at 1-10 examples, tie at 50; full 86.2%).
- Predictions: BATS 3CosAdd 30-40% (wrong: 26.3%); jar +2-8 (right: +3.2); careful 15-30% (wrong:
  10.9%); MSR 3CosAdd 55-65% (right: 59.3%); jar +0-6 (wrong: +8.9, better); Fashion all five ranges
  right.

## 23. The tenure law: keeping locked cells in the competition (experiment branch, 2026-10-01)

Law: `dotlaw/originals/tenure.c` (user's superoptimizer, from `prompts/tenure_law_prompt.md`),
self-check CLEAN. The law proved my rules contradict each other only on 12 unreachable words, and
reported its EMPTY bit as inert (STARVED subsumes it), proposing a RISING bit instead (not
implemented; the law runs as written). Port in `develop_jar.py` matches the compiled C on all 256
bytes; it replaces the development law's HOLD/RECYCLE for locked cells. Predictions:
`PREDICTIONS_tenure.md` (commit 127be4a, before any run). Six runs: MNIST, Fashion-MNIST,
CIFAR-10 x seed 0 (as the development-law runs) and seed 1 (fresh check). A bookkeeping bug in my
K2 code stopped three runs after all other measurements were logged (layer 2 was born during the
extra passes, after the snapshot); their result files were rebuilt from the logs and are marked so.

| | development law (seed 0) | tenure seed 0 | tenure seed 1 | target |
|---|---|---|---|---|
| MNIST layer 1 locked after 20 passes | ~68% | 92.2% | **95.3%** (layer 2 started at pass 15; 26.6% of it locked) | >= 95%; layer 2 >= 80% |
| Fashion layer 1 locked | 69.5% | 78.1% | 82.0% | >= 95% |
| CIFAR-10 layer 1 locked | 55.5% | 70.3% | 78.1% | >= 95% |
| locked-cell recycles | 873 (Fashion) | **0** | **0** | -90% |
| cells used, layer 1 (MNIST / Fashion / CIFAR) | 84 / 85 / 72% | 94 / 91 / 90% | 97 / 91 / 87% | >= 90% |
| MNIST 10 examples / full | 88.7% / 98.3% | 84.3% / 97.2% | 86.0% / 97.5% | >= 88.7% / >= 98.3% |
| Fashion 10 examples / full | 71.9% / 86.2% | 70.6% / 85.3% | 69.9% / 85.0% | >= 71.9% / >= 86.2% |
| CIFAR-10 full | 45.6% | 40.0% | 41.3% | >= 45.6% |
| concept test before -> after 5 more passes (MNIST / Fashion / CIFAR) | Fashion 86.19 -> 84.98% | 97.20 -> 96.96 / 85.33 -> 83.38 / 40.00 -> 37.33% | 97.51 -> 97.18 / 85.00 -> 83.09 / 41.27 -> 34.83% | exactly unchanged |

- Churn is gone: zero locked-cell recycles (K5 met), and far more cells lock (MNIST 68% -> 92-95%,
  Fashion 69.5% -> 78-82%, CIFAR 55.5% -> 70-78%); cells used rose to ~90% (K4 met on MNIST and
  Fashion, CIFAR 87-90%). On one MNIST seed, layer 2 started for the first time.
- But accuracy FELL (K3 fails everywhere): the churn had been doing useful work. Recycled cells were
  relearning from fresh data; with tenure, cells lock early and stay locked with features frozen at
  a less refined state. Root cause: STALLED is noisy (fit wobbles ~0.025 per window against a 0.001
  threshold, as computed before the development-law run), so cells cool and lock prematurely, and
  tenure now makes premature locks permanent.
- K2 fails: locked cells never changed, but concepts also read cells that are still unlocked, which
  keep learning (the development law does not freeze an unlocked cell that is read), so the
  representation shifts (-0.3 to -6.4 points; the CIFAR seed-1 drop also includes layer 2 being
  born during the extra passes).
- CORRECTION (found while preparing the next run): in the three runs where layer 2 was born during
  the extra passes (MNIST s0, Fashion s0, CIFAR s1), my test code built the "after" representation
  with a RANDOM placeholder layer 2 instead of the real one, so their drops (-0.24, -1.95, -6.44
  points) are partly my bug. The other three drops (MNIST s1 -0.33, Fashion s1 -1.91, CIFAR s0
  -2.67 points) are genuine (unlocked cells kept learning). The bug is fixed in develop_test.py.
- K6: seeds agree within 1.5 points except MNIST 10 examples (84.3% vs 86.0%).
- Predictions: right on K5, K4 (MNIST, Fashion), K2 failing; wrong on K1 (predicted 90-100% locked,
  got 70-95%) and on K3 (predicted roughly equal; accuracy fell).
- Next: measure STALLED statistically (a fit change smaller than its own noise over several
  windows) so cells lock only when learning has truly stopped, and let a read, unlocked cell freeze
  (or lock) before concepts depend on it.

## 24. Two measurement fixes: statistical STALLED and freezing read cells (experiment branch, 2026-10-01)

No law changed. Fix 1: STALLED = the cell's feature only jitters (net movement over the window
<= 2 x random-walk jitter, >= 10 updates), instead of "fit rose by <= 0.001". Fix 2: an unlocked
cell that something reads is measured as not READY, so the development law gives it WAIT (frozen),
evaluated as soon as concepts form; concepts read only the representation that existed when they
formed. Also fixed: the placeholder-layer-2 bug in my test code (section 23 correction).
Predictions: `PREDICTIONS_tenure_fix.md` (commit 9904630, before any run). Six runs as in
section 23 (TENURE=1 STALL=stat FREEZE=1, seeds 0 and 1).

| | MNIST s0 / s1 | Fashion s0 / s1 | CIFAR-10 s0 / s1 | target |
|---|---|---|---|---|
| layer 1 locked after 20 passes | **96.1 / 95.3%** | **95.3 / 95.3%** | 78.1 / 76.6% | >= 95% |
| layer 2 started (pass) / locked | 4 / 39%; 9 / 45% | 11 / 23%; 15 / 18% | never | starts; >= 80% |
| K2: 5 more passes, depended cells / concept accuracy | **unchanged / exactly unchanged** | **unchanged / exactly unchanged** | **unchanged / exactly unchanged** | exact |
| locked-cell recycles | 0 / 0 | 0 / 0 | 0 / 0 | -90% |
| cells used, layer 1 | 96.9 / 97.7% | 96.9 / 95.3% | 85.9 / 86.7% | >= 90% |
| 10 examples per class | **88.7** / 86.9% | 70.4 / 69.4% | - | MNIST >= 88.7, Fashion >= 71.9 |
| full data | 98.2 / 97.8% | 84.0 / 83.8% | 40.0 / 40.1% | 98.3 / 86.2 / 45.6 |

Reference, best earlier (development law, with churn): MNIST 88.7% / 98.3%, Fashion 71.9% / 86.2%,
CIFAR 45.6%; tenure alone: MNIST 84.3-86.0% / 97.2-97.5%, Fashion 69.9-70.6% / 85.0-85.3%, CIFAR
40.0-41.3%.

- Stability is now exact everywhere: after 5 more replay passes every read cell is bit-for-bit
  unchanged and concept accuracy is exactly the same, on all six runs (first time: K2 met).
- The critical period now closes on MNIST and Fashion (95-96% locked), layer 2 starts on all four of
  those runs, and churn stays at zero.
- Accuracy: MNIST seed 0 is back at the best level (88.7% with 10 examples; 98.2% full), but Fashion
  (84%) and CIFAR (40%) stay below the churning development-law run (86.2%, 45.6%), and layer 2,
  only 18-45% locked within the budget, has not added accuracy. CIFAR still locks only ~77%.
- Reading: a stability-plasticity trade-off. The churn that the tenure law removed acted as extra
  relearning that produced better features for natural images; exact stability costs some of it.
- Predictions: right on K2 (exact), K5, K1 for MNIST/Fashion, K6 (one miss allowed: MNIST 10
  examples, 88.7 vs 86.9); wrong on CIFAR locking (predicted >= 80%: 77-78%), Fashion and CIFAR
  accuracy (predicted back near the development-law levels: they were not).

## 25. Rematch vs MeZO with the newer laws, and Forward-Forward (Hinton 2022) (experiment branch, 2026-10-01)

Predictions: `PREDICTIONS_rivals2.md` (commit 44776a5, before any run), plus an addendum written
before any TEST run (commit ac4759f) correcting the Forward-Forward setup (see B).

### A. Fine-tuning rematch: concept law vs MeZO (finetune_v2.py, finetune_v2_mezo_wide.py)
Same task, splits, seeds (0-2) and budget (30,000 network runs) as finetune.py: a backprop network
(784-256-128) pretrained on MNIST digits 0-4, adapted to digits 5-9. The concept law replaces the
tuned part on frozen features (no gradients, no weight changes; rho and passes picked on validation;
cap 2,000 cells). Concept-cell budget = feature runs + all concept multiply-adds / 59.9 M.

| test, mean of 3 seeds | answer layer | last two layers |
|---|---|---|
| **concept law (newer laws)** | **89.9%** (89.9 / 89.7 / 90.1) | **95.9%** (95.9 / 95.6 / 96.3) |
| budget used by concept cells (of 30,000) | 194 / 198 / 424 runs | 402 / 436 / 533 runs |
| MeZO, committed grid (1e-5 .. 1e-3) | 88.4% | 93.3% |
| MeZO, wide grid (1e-5 .. 3e-2), follow-up | 89.7% (89.9 / 88.7 / 90.7) | 93.3% (93.4 / 93.0 / 93.6) |
| backprop fine-tuning | 94.2% | 98.4% |
| earlier jar optimizer (dot + direction laws) | 85.9% | 91.1% |

- Follow-up (not in the predictions, labelled): MeZO's best rate was the top edge of its committed
  grid, so it was rerun with rates up to 3e-2. On the answer layer MeZO improves to 89.7% (best 3e-3):
  the jar's win there shrinks to a TIE (+0.2 points; per seed 0.0 / +1.0 / -0.6). On the last two
  layers rates above 1e-3 blow up (14-28%), MeZO stays at 93.3%: the jar WINS by 2.6 points on every
  seed. (The 1e-3 rerun differs by up to 0.2 points from the first run: CPU thread nondeterminism.)
- The jar uses 1-2% of the budget (194-533 of 30,000 run-equivalents), MeZO and backprop all of it.
- On the answer layer the concept cells hit the 2,000-cell cap; best rho 0.5-0.9.
- Predictions: answer layer "90-94%, jar wins": 89.9%, wins only against the committed grid, ties a
  fully tuned MeZO (miss). Last two layers "93-96%, coin flip": 95.9%, jar wins (right). Backprop
  still best: right. Budget far below 30,000: right.

### B. Forward-Forward, a strong supervised version (ff_test.py)
4 hidden layers x 2,000 ReLU units, layer-normalized inputs, label in the first 10 inputs, goodness =
mean squared activity, softplus loss per layer, its own Adam per layer (no backprop between layers),
prediction = label with the highest goodness summed over layers 2-4 (Hinton's rule).
Correction (addendum, before any test run): with the committed rates (<= 3e-3) FF sat BELOW chance on
validation (0.7%; deeper layers first prefer wrong labels and climb out slowly). On validation only,
Adam lr 0.03-0.1 (as in the widely used public FF code) and Hinton's hard negatives fixed it. Final
setup: hard negatives, batch 100; full data: lr {0.03, 0.1, 0.3} x theta {1, 2} judged after 2
epochs, then 60 epochs (Hinton's MNIST run) with his schedule (constant, then linear decay), best
validation epoch kept; few-shot: lr {0.03, 0.1} x theta {1, 2} x {300, 1000, 2000} steps on 3 practice
draws (validation), then 10 fresh test draws.

| test | Forward-Forward | jar (patch features + concept cells, no gradients) | winner |
|---|---|---|---|
| MNIST full | 97.5% (epoch 47, lr 0.1, theta 2) | **98.2-98.3%** | **jar** |
| Fashion full | **88.0%** (epoch 47, lr 0.1, theta 2) | 84.0-86.2% | FF |
| CIFAR-10 full (fully connected) | **50.0%** (epoch 37, lr 0.1, theta 1) | 40.0-45.6% | FF |
| MNIST 1 / 5 / 10 / 50 per class | 34.9 / 58.0 / 68.1 / 83.3% | **59.9 / 82.1 / 88.7 / 94.8%** | **jar, all four** (+25 / +24 / +21 / +11) |
| Fashion 1 / 5 / 10 / 50 per class | 34.1 / 59.8 / 65.8 / 73.9% | **53.6 / 67.9 / 71.9 / 77.5%** | **jar, all four** (+20 / +8 / +6 / +4) |

Few-shot spreads over 10 draws: FF 0.9-4.4 points.
- The jar wins all 8 few-shot points and MNIST full; Forward-Forward wins the harder full-data
  image sets (Fashion +1.8, CIFAR-10 +4.4 points).
- Fairness notes: our FF MNIST (97.5%) is below Hinton's reported 98.6% (his code adds extras such as
  peer normalization); for Fashion few-shot and 1-shot MNIST, FF's best step count was the top of its
  grid (2,000), so more steps might narrow those gaps. FF uses gradients inside each layer (it removes
  backprop only BETWEEN layers); the jar uses none.
- Predictions: MNIST full coin flip (97.5-98.6%): 97.5%, jar wins. Fashion full "85-89%, FF": 88.0%,
  right. CIFAR-10 "45-52%, FF": 50.0%, right. MNIST 10-shot "60-75%, jar": 68.1%, right. Fashion
  10-shot "55-68%, jar": 65.8%, right. All five right (the FF setup itself needed the addendum).

Reading: with few examples the jar is the stronger learner (beats Forward-Forward by 4-25 points
everywhere, beats or ties MeZO at 1-2% of its compute); with lots of data, gradient learning (even
layer-local, as in FF) still wins on harder images, and backprop wins every fine-tuning race.

## 26. The reopen law: plasticity on evidence for locked cells nothing reads (experiment branch, 2026-10-02)

Law: `dotlaw/originals/reopen.c` (from `prompts/reopen_law_prompt.md`), self-check CLEAN; a 3-line
fragment of its header comment had landed above the file in the paste (kept verbatim in
`reopen_as_pasted.c`; moved back into the comment in `reopen.c`, no code changed). Ladder: PASS for
~(CELL & LOCKED), DEPENDED, SPENT; RESEED for REDUNDANT, STARVED & NEED, POORFIT & NEED; REOPEN for
POORFIT; PASS otherwise. The law proves its spec consistent on all 256 words, exact stability
(no DEPENDED word unlocks) and bounded churn (<= 2 unlocks per cell) by construction. Port in
`develop_jar.py` matches the compiled C on all 256 bytes. Predictions: `PREDICTIONS_reopen.md`
(commit a02a081, before any run). First launch: a bug in my body code (the per-window sum of
squared fits was never reset, so POORFIT never fired); stopped after pass 1, logs in
`logs/reopen_bug/`, fixed (commit a2d4f36), relaunched. Runs: the two-fix setup (section 24) plus
this law, seeds 0 and 1.

| | MNIST s0 / s1 | Fashion s0 / s1 | CIFAR-10 s0 / s1 |
|---|---|---|---|
| layer-1 unlocks (REOPEN + RESEED) | 52+156 / 169+25 | 0+207 / 0+197 | 16+168 / 18+171 |
| layer 1 locked after 20 passes | 95.3 / 88.3% | 92.2 / 96.1% | 67.2 / 69.5% |
| layer 2 started (pass) | 20 / never | never / 7 | never |
| K1: 5 more passes, read cells / concept accuracy | **unchanged / exactly unchanged** | **unchanged / exactly unchanged** | **unchanged / exactly unchanged** |
| 1 / 5 / 10 / 50 per class | 55.3 / 78.1 / 85.4 / 92.5%; 56.5 / 79.4 / 86.6 / 93.5% | 50.8 / 65.3 / 68.7 / 74.5%; 54.2 / 68.5 / 70.8 / 76.5% | - |
| full data | 97.5 / 97.8% | 83.2 / 84.3% | 40.7 / 40.7% |
| two fixes without this law (section 24) | 10 per class 88.7 / 86.9%; full 98.2 / 97.8% | 70.4 / 69.4%; 84.0 / 83.8% | 40.0 / 40.1% |

- The law works as written: it unlocks only locked cells nothing reads (exact stability held on all
  six runs, K1), never more than twice each (184-208 layer-1 unlocks, at most 256; K4), and NEED was
  on in almost every window on Fashion and CIFAR (so REOPEN never fired there: all RESEEDs).
- It did not bring the accuracy back (K2 fails): full Fashion 83.2 / 84.3% (target 86.2%), CIFAR-10
  40.7 / 40.7% (target 45.6%), MNIST slightly worse on seed 0 (97.5%, 10 per class 85.4%). Fewer
  cells end locked (CIFAR 67-70% vs 77-78%), and layer 2 started on only two of six runs.
- Why (as predicted): POORFIT is relative to the median, so many cells qualify at once; the budget
  of 2 unlocks per cell is spent in the first ~5 passes, after which the law is quiet. The churning
  run's useful relearning was spread over all 20 passes.
- Predictions: right on K1, K4, the early spending of the budget, REOPEN rarely firing, K2 failing
  (Fashion 83.5-86 predicted: 83.2 / 84.3; CIFAR 39-44: 40.7); wrong on K3 (layer 1 >= 95% on MNIST
  and Fashion: only 2 of 4 runs).

## 27. The hybrid: churn while developing, freeze on read (experiment branch, 2026-10-02)

No new law: the development law exactly as in section 21 (locked cells recycled when they lose a
window; original STALLED) plus fix 2 of section 24 (an unlocked cell that something reads is
measured as not READY, so it WAITs; evaluated as soon as concepts form). No tenure, no reopen law.
Idea: the churn helped only while nothing depended on the cells; exact stability matters only once
something reads them. Predictions: `PREDICTIONS_hybrid.md` (commit 56b119c, before any run).
Runs: STALL=fit FREEZE=1 SEED=s python3 develop_test.py (results develop_results_*_fix_hybrid.json).

| | MNIST s0 / s1 | Fashion s0 / s1 | CIFAR-10 s0 / s1 |
|---|---|---|---|
| layer 1 locked after 20 passes / locked-cell recycles | 68.0% / 923; 73.4% / 1,104 | 69.5% / 873; 57.8% / 1,100 | 55.5% / 638; 53.9% / 504 |
| 1 / 5 / 10 / 50 per class | **59.9 / 82.1 / 88.7 / 94.8%**; 59.1 / 81.7 / 88.3 / 94.5% | **53.6 / 67.9 / 71.9 / 77.5%**; **53.8 / 69.0 / 72.0 / 77.5%** | - |
| full data | **98.3%**; 98.0% | **86.2%**; **86.5%** | **45.6%**; 44.9% |
| 5 more passes: read cells / concept accuracy | **unchanged / exactly unchanged** (98.27 -> 98.27; 97.96 -> 97.96) | **unchanged / exactly unchanged** (86.19 -> 86.19; 86.51 -> 86.51) | **unchanged / exactly unchanged** (45.62 -> 45.62; 44.92 -> 44.92) |

- The stability-plasticity trade-off of sections 23-26 is gone for this setting: best accuracy AND
  exact stability on all six runs. Seed 0 reproduces section 21 exactly (Fashion: 69.5% locked,
  873 recycles, 71.9%, 86.19%), and where section 21 lost accuracy after 5 more passes (86.19% ->
  84.98%) the hybrid stays exactly at 86.19%. Seed 1 agrees within 0.7 points (Fashion 86.5%, a new
  best).
- Limitation: every layer-1 cell is read by concepts, so after concept formation the whole layer is
  frozen; the jar no longer learns new features (addressed next by the online law). The critical
  period still does not close (54-73% locked) and layer 2 never starts during development.
- Predictions: all right (K2 exact on six runs; seed 0 = section 21 within 0.5; seed 1 within 1.5;
  locking 55-70%: 53.9-73.4%, slightly outside on both ends; no layer 2; hundreds of recycles).

## 28. The online law: new cells for new data, read cells frozen (experiment branch, 2026-10-02)

Law: `dotlaw/originals/online.c` (from `prompts/online_law_prompt.md`), self-check CLEAN (its 32
conflicting words are all unreachable); ladder PASS ~SLOT / READ / LOCKED, FORK ~BORN & NEXT & DRIFT,
GROW ~BORN & NEXT & NOVEL, PRUNE BORN & STARVED, PASS BORN, EMPTY floor. Port in `online_jar.py`
matches the compiled C on all 256 bytes. Predictions: `PREDICTIONS_online.md` (commit e07376a, before
any run). Test: `online_test.py`. The hybrid layer (section 27) gets 128 free slots; old concepts read
the OLD VIEW (the top-20 code among the old cells only, so every old cell counts as read); new
concepts read the view of every cell born when they form. Arms: FROZEN (no new cells), SPEC (body as
specified), FIXED (labelled follow-up decided before any run: family-wise DRIFT test, fork one EAGER
step lower than its parent). Scenario A: hybrid on digits 0-4, then 20 passes of 5-9. Scenario B:
the hybrid MNIST jar of section 27, then 20 passes of Fashion-MNIST. Seeds 0 / 1.

| | A: old digits 0-4 | A: new digits 5-9 | A: all ten digits | B: old MNIST | B: Fashion |
|---|---|---|---|---|---|
| before the new data | 99.47 / 99.59% | - | - | 98.27 / 97.96% | - |
| FROZEN | unchanged | 98.60 / 98.70% | **97.72 / 97.72%** | unchanged | **86.09** / 85.41% |
| SPEC | **exactly unchanged** | **99.05** / 98.85% | 84.09 / 86.33% | **exactly unchanged** | 85.50 / 84.98% |
| FIXED | **exactly unchanged** | 98.79 / 98.66% | 97.64 / 89.77% | **exactly unchanged** | 85.52 / 84.54% |
| FRESH (new data alone) / JOINT | - | 98.70 / 98.81% | JOINT 98.27 / 97.96% | - | FRESH 86.19 / 86.51% |

| creations | SPEC A | FIXED A | SPEC B | FIXED B |
|---|---|---|---|---|
| K4: 3 passes of OLD data, GROW / FORK | 105 / 59; 109 / 42 | **2 / 4; 1 / 5** | 258 / 53; 281 / 48 | **1 / 10; 0 / 8** |
| new cells at the end (locked) | 90 (77); 85 (71) | 19 (15); 71 (58) | 93 (82); 88 (77) | 77 (67); 86 (75) |
| GROW / PRUNE over the 20 passes | ~1,000 / ~970 | 29 / 37; 1,056 / 991 | ~2,130 / ~2,110 | ~2,140 / ~2,120 |

- K1 holds everywhere (8 of 8 law runs): every old cell bit for bit unchanged, the old view
  identical, the old concepts EXACTLY as before (99.47, 99.59, 98.27, 97.96%).
- The law adds features that help a little on new digits (SPEC 99.05% vs FROZEN 98.60% and FRESH
  98.70%, seed 0), but K2 fails: the frozen layer already describes the new data almost as well as a
  fresh jar (digits 5-9 98.6-98.7% vs 98.7-98.8%; MNIST features on Fashion 85.4-86.1% vs 86.2-86.5%),
  so there was little to gain; on Fashion the new cells even cost 0.4-0.9 points.
- All ten digits (K3) fails when many cells are added (84-90%), passes only when few are (FIXED s0,
  19 cells: 97.64%). Likely cause, my combination rule rather than the law: old concepts score in the
  old view and new concepts in the larger new view, and raw cosines are compared across the two.
- K4: SPEC is not quiet on old data (as predicted: chance DRIFT across ~128 cells -> stray forks,
  then growth cascades as new cells win patches they fit poorly and push the poorly-explained rate
  up). FIXED is nearly quiet (1-10 creations in 168-330 windows) but not exactly zero.
- GROW and PRUNE churn heavily on genuinely new data (~1,000-2,100 each over 20 passes): NOVEL stays
  on because winners are chosen by response (w.x - b), so eager new cells keep winning patches
  they fit poorly.
- Predictions: right on K1, on SPEC failing K4, on K2 failing (no room), on B within 2 of FRESH for
  FIXED (84.5-85.5 vs 86.2-86.5: within 2 on both seeds); wrong that FIXED forks dominate on
  Fashion (GROW dominates) and on SPEC fork/prune churn (it is GROW/PRUNE churn).

## 29. Forward-Forward vs the jar on learning new data without forgetting (experiment branch, 2026-10-02)

Test: `ff_continual.py`, sequential, no replay, the jar's online scenarios: A = digits 0-4 then 5-9;
B = MNIST then Fashion-MNIST (Fashion as labels 10-19, so labels never collide). Forward-Forward as
in section 25 (4 x 2,000, hard negatives, its validation-picked full-data settings lr 0.1, theta 2),
20 epochs per phase (the jar: 20 passes), schedule restarted per phase. Note on the premise:
Forward-Forward uses gradients inside each layer; the jar uses none. Predictions:
`PREDICTIONS_ff_continual.md` (commit 008aac8, before any run) and two addenda written before each
follow-up ran (commits 5ee657c, 88bd7e5).

How the protocol evolved (all recorded, all labelled):
1. As committed (wrong labels from ALL labels, phase-2 lr 0.1 restarted): scenario A collapsed on
   both seeds: old 98.50 / 98.54% -> 19.91 / 19.44%, new 18.35% = the share of the digit 5 (one label
   for everything). B was stopped (same setting).
2. Follow-up, phase-2 lr picked on NEW-data validation from {0.003, 0.01, 0.03}: still fails (new
   validation 0.33-29%, often BELOW chance: in phase 1 every label 5-9 was a negative, so the network
   learned "labels 5-9 are bad" before seeing such a digit). Final A: old 4.61 / 19.40%, new 29.09 /
   18.35%. B stopped after phase 1 (MNIST 95.90 / 96.36%).
3. Fair mirror of the jar (its concept pools never compete across tasks): wrong labels only from the
   current task's labels; phase-2 lr from {0.01, 0.03, 0.1} on new-data validation. This is the
   comparison below.

| after learning the new data | Forward-Forward (task-only negatives) | jar (section 28) |
|---|---|---|
| A: old digits 0-4 (old labels only) | **62.35 / 60.87%** (was 99.05 / 98.83%) | **99.47 / 99.59%, exactly unchanged** |
| A: new digits 5-9 | 97.47 / 97.14% | 98.60-99.05 / 98.66-98.85% |
| A: all ten digits | 47.95 / 50.48% | 97.64-97.72% (frozen; fixed s0); 84-90% when many cells are added |
| B: old MNIST (MNIST labels only) | **42.21 / 80.10%** (was 96.53 / 96.34%) | **98.27 / 97.96%, exactly unchanged** |
| B: Fashion | 63.28 / 37.72% (lr 0.1 / 0.03; at 0.1 seed 1 collapsed) | 84.54-86.09% |
| B: everything together | 48.66 / 54.87% | - |

- Forward-Forward forgets heavily (A: -37 to -38 points; B: -16 to -54 points) and, after MNIST,
  learns Fashion poorly (38-63% vs 88.0% from scratch in section 25). The jar forgets nothing,
  exactly, by construction, and still learns the new data (98.6-99.1% new digits; 84.5-86.1% Fashion).
- Forward-Forward is fragile under sequential training: a restarted high rate kills it, low rates
  leave it below chance, and which label set its negatives come from decides whether it learns at
  all.
- Predictions: right on A old (60-95%: 60.9-62.4%, at the low edge), A all ten (45-75%: 48-50%), B
  old (30-90%: 42-80%), the jar winning on keeping old knowledge; wrong on B Fashion (predicted
  86-89% for Forward-Forward: 38-63%) and on "Forward-Forward ahead on the new data by 1-3 points"
  (the jar is ahead: A by ~1.5, B by 22-48 points); A new slightly below the predicted 98-99%.

## 30. Judging old and new concepts together: appended view and two stages (experiment branch, 2026-10-02)

Follow-up to section 28 (labelled; law, streams and seeds unchanged, so the same new cells). Problem:
"all ten digits" fell to 84-90% when many cells were added, because old and new concepts were scored
in different views and raw cosines were compared across them. Change (VIEW=union): new cells get
their OWN top-20 code block, appended to the old view; new concepts form on [old view, new block].
Two judging rules: SINGLE SPACE (every concept on the appended vector) and TWO STAGES (stage 1: old
task or new task, compared in the old view that every concept contains; stage 2: the chosen pool
decides in its own space, so old concepts decide exactly as before). Two stages was designed on smoke
runs only. Predictions: `PREDICTIONS_online_union.md` (commit 96ebcbc, before any run).

| | A: new digits | A: all ten digits, two stages | A: single space | B: Fashion | B: MNIST + Fashion together, two stages | B: single space |
|---|---|---|---|---|---|---|
| FROZEN | 98.60 / 98.70% | 97.72 / 97.72% | 97.72 / 97.72% | 86.09 / 85.41% | 92.15 / 91.65% | 92.15 / 91.66% |
| SPEC | 98.83 / 98.75% | **97.96 / 97.89%** | 48.04 / 48.00% | 85.46 / 85.65% | **91.83 / 91.76%** | 42.73 / 42.83% |
| FIXED | 98.85 / 98.64% | **97.85 / 97.78%** | 48.05 / 47.95% | 85.94 / 85.81% | **92.07 / 91.86%** | 42.97 / 42.90% |
| reference | FRESH 98.70 / 98.81% | JOINT 98.27 / 97.96%; section 28: 84.09-97.64% | - | FRESH 86.19 / 86.51% | Forward-Forward 48.66 / 54.87% | - |

- Two stages fixes it: with the new cells, all ten digits are back at 97.78-97.96%, above FROZEN
  (97.72%) and within 0.4 of a jar trained on all ten at once; MNIST + Fashion judged together
  91.76-92.07% (Forward-Forward after the same sequence: 48.66 / 54.87%).
- K1 again exact in all 8 law runs (old concepts 99.47 / 99.59 / 98.27 / 97.96% unchanged). In A the
  old pool's decisions on the appended vector equal its old-view decisions (checked); in B they do
  not, only because the appended vector is computed with Fashion's patch threshold, so the two-stage
  rule always lets the old pool decide on its own old view.
- A single shared space fails badly (42-48%): the new block is active for every image, so new
  concepts gain on every image and take the old classes.
- The appended view also slightly helps the new data itself compared with section 28's view (Fashion
  85.5-85.9% vs 84.5-85.5%), but the gain over FROZEN stays within about +/-0.5 points.
- Predictions: right on A two stages (97.0-98.3%), A new digits (98.5-99.2%), B together (85-92%: at
  the top), K1; single space fell further than predicted (predicted 80-95%: 42-48%).

## 31. The memory jar as its own product: memjar (2026-10-08)

The user's request: manufacture memory jars (memory law only: hold exactly) and keep the full jar
private. Built as a standalone package in a separate PRIVATE repo,
https://github.com/devkancheti4-design/memjar (commit 734294b): the memory law (verbatim law/memory.c,
self-check CLEAN, Python port matching the compiled C on all 256 bytes), the jar physics it runs in,
and three pretrained jars (K32_N128 seeds 71-73, theta and W_in copied from scale/). Nothing from the
concept, relate, rule, merge, replay, feature, development, tenure, reopen, online or routing laws,
and no training code. API: MemoryJar(batch).write / idle / read / template / recall.
Verified against this repo's memory_jar.MemoryJar: same 322-step sequence -> every player's position
and velocity identical, identical memory-law act counts. Package tests (6, all pass): law vs C table;
held state unchanged bit for bit over 1,000 noisy steps; held = template exactly; overwrite exact;
jars independent; 1,000 items held 1,000 steps recalled 100% among 50,000 candidates.

## 32. CPU benchmark: compute and time on this Mac (experiment branch, 2026-10-10)

Predictions: `PREDICTIONS_cpu_bench.md` (commit 417ca3a, before any run). Script `bench_cpu.py`,
results `bench_cpu_results.json`, log `logs/bench_cpu.log`. Apple M4 Pro (12 cores), macOS 26.5.2,
torch 2.12.0, 8 threads, AC power, nothing else running. MNIST; settings picked on validation earlier
(no tuning here). Multiply-adds counted from the work done (backprop backward = 2 x forward;
Forward-Forward weight gradients = 1 x forward plus the 10-label passes that pick hard negatives;
jar: every response, update, code and concept comparison).

| full data | jar (no gradients) | backprop MLP | backprop CNN | Forward-Forward |
|---|---|---|---|---|
| test accuracy | 98.19% | 97.99% | **98.77%** | 97.67% |
| training multiply-adds | **0.284 T** | 0.387 T | 0.547 T | 694.7 T |
| training wall-clock | 606 s | **8 s** | 36 s | 1,661 s |
| inference multiply-adds per image | 4.18 M | **0.23 M** | 0.66 M | 135.7 M |
| latency: 1 image / 10,000 images | 1.82 ms / 4.17 s | **0.04 ms / 0.01 s** | 0.22 ms / 0.21 s | 4.21 ms / 1.25 s |

| 10 examples per class (10 draws) | jar | backprop CNN | Forward-Forward |
|---|---|---|---|
| test accuracy | **88.93%** | 82.82% | 69.33% |
| labelled training multiply-adds | **0.33 G** | 29.8 G | 5,699 G |
| labelled training wall-clock | **0.12 s** | 2.13 s | 13.4 s |
| unlabelled feature learning (once, no labels) | 28.5 G (554 s) | - | - |

- Fewest training multiply-adds of all four on full data: 2,448x fewer than Forward-Forward at higher
  accuracy, 1.4x fewer than the MLP, 1.9x fewer than the CNN (which is 0.6 points more accurate).
- With 10 examples per class: 90x fewer labelled multiply-adds than the CNN and ~17,000x fewer than
  Forward-Forward, 18x faster than the CNN, and 6.1 / 19.6 points more accurate; even counting the
  one-off unlabelled feature learning (28.8 G total) it uses no more than the CNN.
- Wall-clock is the jar's weakness: 606 s vs 8 s (MLP) and 36 s (CNN), because its code presents one
  patch at a time in Python (4.4 M presentations), not because it does more work. Inference costs
  more per image than the MLP/CNN (4.18 M vs 0.23 / 0.66 M multiply-adds).
- Predictions: right on all accuracies (jar 98.19 vs 98.27 reproduced within 0.1: thread count changes
  float order; 69.5% locked vs 68.0%), MLP / CNN / FF multiply-adds, FF time, inference costs; the jar
  was faster than predicted (10 min vs 15-30) and its multiply-adds a little lower (0.28 vs 0.3-0.5 T);
  its 10-per-class labelled cost was 0.33 G, above the predicted < 0.1 G (the 100 images' feature codes
  count too).

## 33. Adapting a language model: the jar vs LoRA (Soup's method) (experiment branch, 2026-10-11)

Predictions: `PREDICTIONS_lm_adapt.md` (commit 0b6d23e, before any run). Script `lm_adapt.py`, results
`lm_adapt_results.json`, log `logs/lm_adapt.log`. Qwen2.5-Coder-0.5B (494 M parameters, frozen) on the
Mac's GPU, IMDB sentiment, first 256 tokens per review; settings picked on validation.

| | full data (25,000 test) | 16 per class (5,000 test, 10 draws) |
|---|---|---|
| zero-shot prompting (no training) | - | **87.06%** |
| linear probe, ridge (no gradients) | **90.41%** (layer 12) | 78.30% |
| jar, concept cells (no gradients) | 81.38% (layer 20, 2,000 cells) | 66.71% +- 2.00 |
| LoRA (gradients) | not run (stopped by the user's request) | practice validation 66.57% (lr 1e-4) / 71.92% (lr 1e-3); test draws not run |

- The jar lost here: below the linear probe and below simply asking the model; both its numbers fell
  below the predicted ranges (84-89%, 68-82%). The probe (88-92%: 90.41%) and the 16-per-class probe
  (60-80%: 78.30%) matched predictions; zero-shot beat its range (65-85%: 87.06%).
- Likely cause, a body choice: concept cells compare raw cosines, and a language model's hidden states
  have a few very large dimensions that dominate them; the probe standardizes every dimension. Section
  34 standardizes GPT-2's features and the jar reaches ~80% there; standardized Qwen features are not
  yet tested directly.
- The user stopped LoRA after ~1.6 hours to start the test of section 34.

## 34. A big model teaches, a small student replaces it on the laptop (experiment branch, 2026-10-11)

The user's idea: the jar as the part that gives a laptop a big model's ability without downloading or
running the big model. Tested as distillation: the big model answers once, a small no-gradient student
learns the answers, afterwards only the student runs. Predictions: `PREDICTIONS_distill.md` (commit
ee5a69f, before any run). Script `distill.py`, results `distill_results.json`, log `logs/distill.log`.
Teacher: Qwen2.5-Coder-0.5B asked zero-shot, labelling 25,000 UNLABELLED IMDB reviews (31 min on the
Mac's GPU); no human label is used to train students or to choose their settings (agreement with the
teacher on 2,500 held-out teacher-labelled reviews). Test: 5,000 human-labelled test reviews.

| on the laptop | test accuracy | share of teacher's | memory to run | multiply-adds per review |
|---|---|---|---|---|
| teacher, 0.5 B model | 87.06% | 100% | 0.99 GB | 72.8 G (0.085 s on the CPU) |
| **ridge on words**, taught by the teacher | **84.44%** | **97%** | **< 0.1 MB** | **16 k** |
| naive Bayes on words, taught | 79.30% | 91% | < 0.1 MB | 16 k |
| jar on words, taught | 63.10% | 72% | 66 MB | 16.4 M |
| ridge on GPT-2 (124 M), taught | 85.32% | 98% | 0.25 GB | 17.1 G |
| jar on GPT-2, taught | 79.72% | 92% | 0.25 GB | 17.1 G |
| same students on HUMAN labels | ridge words 85.40, NB 79.16, jar words 63.00, ridge GPT-2 86.86, jar GPT-2 80.12% | | | |

- The idea works: a student with NO neural network at all (ridge on hashed words) keeps 97% of the
  big model's accuracy with ~1/10,000 of its memory and ~1/4,500,000 of its multiply-adds, learning
  only from the big model's answers. Learning from the teacher cost only 0-1.5 points against learning
  from human labels.
- The jar is not the best student here: on words it keeps only 72% (prototype comparison of whole
  reviews' word vectors is weak; it hit the 2,000-cell cap at the loosest setting); on standardized
  GPT-2 features 92%, still 5.6 points below ridge on the same features.
- Predictions: right on the teacher, ridge on words (82-86%: 84.44), jar on GPT-2 (76-84%: 79.72), jar
  memory and multiply-adds; wrong on the jar on words (76-83%: 63.10) and naive Bayes (82-86%: 79.30),
  and the human-label advantage was smaller than predicted (0-1.5 vs 1-4 points).

## 35. Many domains around one LLM oracle; the jar without lookahead (both stopped early) (experiment branch, 2026-10-11)

Many domains (`domains_test.py`, predictions `PREDICTIONS_domains.md`, commit 1a86112, before any run):
Qwen2.5-Coder-0.5B as the oracle, 8 examples per class, features standardized per domain (label-free),
settings on practice draws. Stopped by the user after LoRA per domain; LoRA-in-sequence (forgetting)
not run. Results (test accuracy):

| 8 per class | prompt (oracle alone) | jar | probe (ridge) | LoRA per domain |
|---|---|---|---|---|
| IMDB | **86.90%** | 67.53% | 73.87% | 63.18% |
| AG News | 58.05% | 78.49% | **82.36%** | 78.22% |
| emotion | **31.30%** | 22.27% | 26.63% | 22.57% |
| TREC | 20.40% | 50.48% | **65.76%** | 51.93% |

- Jar vs LoRA (Soup's method) with 8 examples: jar ahead on IMDB (+4.4), level on AG News, emotion
  and TREC, with ~100x less compute per new domain and no gradients. Jar's old domains: identical
  predictions after all four were learned (checked).
- Jar vs probe: the probe was higher on all four domains (by 3.9-15.3 points); the prediction "within
  +-4 points" was wrong against the jar.
- A small learner around the oracle beats the oracle alone where label names are unclear (AG News
  +20, TREC +30-45 points); prompting wins on IMDB and emotion.

The jar without lookahead (`LEAD=0`, `PREDICTIONS_nolead.md`, commit 0fe8519): 10 memory jars were
retrained without lookahead (seeds 21-30); stopped by the user ~20 minutes into ~1 hour of training
(the Mac was crowded; each run had ~10-15% of a core). No result. `recall_trained.py` keeps LEAD = 3
by default; `connect_test.py` (who catches whom) is written but was not run.

The user's view, recorded: these benchmarks undersell the jar, which is something completely new and
should be judged on its own terms.

## 36. The user's four tests (experiment branch, 2026-10-11)

The user's tests of what the jar is meant to be (never-ending sequence, logic flip, power cap,
fragmented input). Predictions: `PREDICTIONS_jar_tests.md` (commit 52ed11a, before any run).

### Test 1: the never-ending sequence (`seq_test.py`, `seq_results_s*.json`), seeds 0 / 1
10 tasks seen once each, no replay: Split-MNIST {0,1} .. {8,9}, then Split-Fashion (labels 10-19).
Jar: feature cells developed on task 1's images only, then frozen; one concept pool per task;
all classes judged together by the strongest concept over all pools.

| after all 10 tasks | jar | CNN trained in sequence | CNN trained on everything at once |
|---|---|---|---|
| task 1 (its own classes) | **99.95 / 100.00%, bit-for-bit identical** after every task | 57.16 / 54.75% (was 99.95 / 99.91%) | - |
| mean over tasks, own classes | **99.46 / 99.37%** | 60.78 / 61.94% | - |
| all 20 classes together | **86.33 / 86.59%** | 9.97 / 9.94% (only the last task survives) | 92.80 / 92.97% |

- PASSED: zero degradation of task 1 after tasks 2-10 (identical predictions on both seeds), as
  predicted; the CNN forgot (predicted 50-95%: 55-57%) and, judged on all classes, kept only the last
  task (predicted 9-20%: ~10%); the jar on all 20 classes 86.3-86.6% (predicted 70-90%), 6.4 points
  below a CNN that sees all data at once.

### Test 2: the logic flip (`flip_test.py`, `flip_results.json`)
MNIST on the jar's patch features; rule even -> RIGHT; 20,000 examples, then inverted for 20,000,
then back for 20,000; predict then learn each example.

| | before | first 100 after the flip | examples to 90% (rolling 100) | after flipping back |
|---|---|---|---|---|
| jar (concept law) | 97.6% | 4% | 19,587 | never (25.6% at the end; the 4,000-cell cap was reached) |
| logistic regression (SGD) | 96.5% | 8% | 1,329 | 1,088 |
| MLP (SGD) | 97.8% | **78%** | **113** | **117** |

- FAILED: the jar does not flip; it needed ~20,000 examples and could not flip back. Cause in the law:
  the concept law has no act that changes a cell's answer; a contradiction only RECRUITs a new cell at
  that one example and REPELs the old one slightly, so the old cells keep answering the old rule
  everywhere else. Predictions wrong on the jar (100-1,000; faster on the flip back); right that no
  learner flips in a single step. A RELABEL act (flip a concept's answer on enough contradicting
  evidence) would be the missing law.

### Test 4: fragmented input (`fragment_test.py`, `fragment_results.json`)
Fashion-MNIST objects shown only as quarters, 2 objects per window shuffled together, a quarter missing
with probability 1/4, no labels; concept cells on quarters, relate-law links within windows.

| whole unseen images grouped by | groups | purity | NMI |
|---|---|---|---|
| the jar's linked macro-concepts | 46 | 15.4% | 0.09 |
| no links (top-left quarter's concept) | 93 | 52.1% | 0.44 |
| spectral clustering of co-occurrence counts | collapsed to 1 | 10.0% | 0.00 |

- FAILED: 737 quarter concepts, 1,955 links (106 strong), but strong links joined quarters across
  classes; macro-concepts near chance, worse than no links. Completion from one quarter: the strongest
  link pointed to the same class 29.8% (chance 10%). Linking by "close in time" with another object in
  every window is too noisy for the relate law and for spectral clustering alike. Predictions wrong
  (purity 45-65%).

### Test 3: the power cap (`power_test.c`, `run_power.sh`)
The concept law's online learning step in plain C (float32, fixed arrays), learning 8 sensor gestures
(3 axes x 16 samples) from a stream, a new gesture appearing halfway; vs an MLP with per-sample backprop.

| | jar | MLP (backprop) |
|---|---|---|
| accuracy, first half / last quarter (new gesture included) | 99.6% / 100.0% | 99.3% / 100.0% |
| new gesture learned (45 of its last 50 right) after | 50 examples (the earliest measurable) | 50 |
| multiply-adds per step (predict + learn) | **2,093** | 5,632 |
| time per step, one core | 663 ns | 698 ns |
| memory | 50 KB (20 of 128 cells used) | 7 KB |
Power, measured by the user with `sudo sh run_power.sh` (powermetrics, 1-second samples; results
`power_results.json`, logs `logs/power_metrics.txt`, `logs/power_phases.txt`):

| one core, 20 s each | CPU power | time per step | energy per learning step |
|---|---|---|---|
| idle (baseline) | 0.11 W | - | - |
| jar learning | **5.24 W** | 625 ns | **3.28 uJ** (3.21 uJ above idle) |
| MLP learning (backprop) | 5.37 W | 640 ns | 3.43 uJ |

- PASSED as specified: the jar learns on the fly within a 10 W cap (5.2 W on one laptop core), in
  50 KB, using about 3 micro-joules per learning step; predictions right (memory < 100 KB, 1-50 uJ,
  under 10 W, same order as the MLP). But it is only ~4% less energy per step than a small backprop MLP:
  its 2.7x fewer multiply-adds do not show up as 2.7x less energy at this tiny size (fixed per-step
  costs dominate). Measured on a laptop core, not on a microcontroller.

## 37. The relabel law (Test 2 again) and the bind law (Test 4 again) -- variant jar (experiment branch, 2026-10-11)

Laws: `dotlaw/originals/relabel.c`, `bind.c` (from `prompts/relabel_law_prompt.md`, `bind_law_prompt.md`),
self-checks CLEAN; ports `laws_extra.py` match the compiled C on all 256 bytes. Predictions:
`PREDICTIONS_relabel_bind.md` (commit e3dec5f, after smoke runs, before any full run).

### Relabel law (`relabel_test.py`, `relabel_results.json`): the Test-2 flip stream
| | before the flip | after the flip | examples to 90% | after flipping back | examples to 90% |
|---|---|---|---|---|---|
| jar, concept law only (section 36) | 97.6% | 66.5% | 19,587 | 21.5% | never |
| **jar + relabel law** | 97.2% | **95.6%** | **687** | **94.9%** | **931** |
| logistic regression (SGD) | 96.5% | 93.9% | 1,329 | 94.2% | 1,088 |
| MLP (SGD) | 97.8% | 98.7% | 113 | 98.8% | 117 |
943 relabels, 1,520 cells. K1 (<= 300) FAIL; K2 FAIL on speed, PASS on cells (< 2,000); K3 PASS (-0.49
points); K4 FAIL: with 5% wrong labels and no flip, 90.3% vs 92.7% for the concept law alone and 1,516
relabels (more than its 1,229 cells); K5 PASS: 5% of cells protected after phase A stayed bit for bit
unchanged, and the flips were still followed (717 / 890 examples).
- The missing act worked: the jar now follows a rule flip ~28x faster and flips back, faster than
  logistic regression and more accurate in every phase; still ~6x slower than the MLP, and it
  over-reacts to label noise (3 of 4 wrong wins happens by chance in noisy regions). Predictions:
  K1/K2 coin flips (both missed), K3, K4 (fail) and K5 right.

### Bind law (`bind_test.py`, `bind_results_s*.json`): the Test-4 fragment stream, seeds 0 / 1, control
| | seed 0 | seed 1 |
|---|---|---|
| links / bound | 1,955 / 590 (30%) | 2,068 / 620 (30%) |
| bound links joining two classes | 48.3% | 48.7% |
| macro-concepts from bound links: groups, purity, NMI | 9, 10.1%, 0.003 | 31, 10.4%, 0.008 |
| no links (top-left quarter's concept): purity, NMI | 52.1%, 0.44 | 54.0%, 0.45 |
| completion via a bound link, same class | 31.7% | 27.5% |
| control (no real objects): links bound | 9.6% of 2,016 | - |
- FAILED K1-K4 (K5 consistent across seeds): the chance test lets coincidences through. It is applied
  at every window, so a chance pair's brief excursion above E + 3 sqrt(E) binds it for ever; even with
  no real objects 9.6% of links bind. Bound links then fuse classes into a few giant groups. The law's
  own V-proposal named exactly this (PERSIST: BEYOND at two successive evaluations; EXCESS2: n_ij >= 2E).
  Predictions right on K1-K3 (fail), K4 fail (predicted coin flip), K5.

## 38. The relabel law v2 (Test 2 again) -- variant jar (experiment branch, 2026-10-11)

Law: `dotlaw/originals/relabel2.c` (from `prompts/relabel_law_v2_prompt.md`), self-check CLEAN (adds body
fact B6 UNDONE => WINNER); port in `laws_extra.py` matches the compiled C on all 256 bytes. Predictions:
`PREDICTIONS_relabel2.md` (commit 9fdbde1, before the full run). Test `relabel2_test.py`, results
`relabel2_results.json`; same streams as v1.

| | before | after the flip | to 90% | after flipping back | to 90% | cells |
|---|---|---|---|---|---|---|
| concept law only | 97.6% | 66.5% | 19,587 | 21.5% | never | 4,000 |
| relabel v1 | 97.2% | 95.6% | **687** | 94.9% | **931** | 1,520 |
| **relabel v2** | **97.5%** | 95.1% | 1,241 | 90.3% | 3,006 | 2,636 |
| MLP (SGD) | 97.8% | 98.7% | 113 | 98.8% | 117 | - |

| 5% wrong labels, no flip | accuracy (true rule) | relabels / reverts |
|---|---|---|
| concept law only | 92.67% | - |
| relabel v1 | 90.25% | 1,516 / - |
| **relabel v2** | **92.58%** | 168 / 7 (net 7.4% of cells) |

- v2 fixed the noise cascade (accuracy -0.09 points instead of -2.4; 9x fewer relabels) but made flips
  SLOWER (1,241 / 3,006 vs 687 / 931): contagion now waits for a relabel to be confirmed (2 more right
  wins of that cell), and with ~2,000+ cells each cell wins rarely, so confirmations and the REGIME
  count (3 confirmed within 50 examples) build up too slowly. Reverts were rare (7 under noise, 0 in
  the flip stream).
- K1 FAIL, K2 FAIL (and cells 2,636 > 2,000), K3 PASS (-0.1), K4 PASS on accuracy / FAIL on net relabels
  (7.4% vs < 2%), K5 PASS (protected cells unchanged). Predictions: K1 coin flip (missed, slower), K2
  lean fail (right), K3 right, K4 accuracy right / net relabels coin flip (missed), K5 right.
- The trade-off between v1 (fast, noise-sensitive) and v2 (calm, slow) is the open problem for v3:
  the confirmation must be quick to collect (e.g. counted in the region, not per cell) for flips to
  spread fast.

## 39. The bind law v2 (Test 4 again) -- variant jar (experiment branch, 2026-10-11)

Law: `dotlaw/originals/bind2.c` (from `prompts/bind_law_v2_prompt.md`), self-check CLEAN (partition PASS
158, BIND 2, DROP 32, HOLD 32, UNBIND 32; MATURE inert); port in `laws_extra.py` matches the compiled C on
all 256 bytes. Predictions: `PREDICTIONS_bind2.md` (commit 06d601e, after a smoke run, before the full
runs). Test `bind2_test.py`, results `bind2_results_*.json`; same streams as v1. Body: the slots of the
cells active in a window are evaluated (M ~ 42 per window, z_M ~ 4.1); `EVAL=all` (every slot, every
window, v1's schedule; M ~ 1,270, z_M ~ 4.9) was run as a sensitivity check.

| | v1 seed 0 | **v2 seed 0** | **v2 seed 1** | v2 seed 0, EVAL=all |
|---|---|---|---|---|
| links / bound | 1,955 / 590 (30%) | 1,955 / 429 (22%) | 2,068 / 434 (21%) | 1,955 / 409 (21%) |
| bound links joining two classes (K3 < 10%) | 48.3% | 37.3% | 39.6% | 36.2% |
| completion via a bound link, same class (K2 >= 50%) | 31.7% | 44.9% | 43.5% | 44.5% |
| macro-concepts: groups, purity, NMI (K1 > 52.1%, 0.44) | 9, 10.1%, 0.003 | 10, 10.2%, 0.003 | 38, 10.8%, 0.017 | 10, 10.2%, 0.003 |
| largest macro-concept (cells) | - | 130 | 127 | 131 |
| no links: purity, NMI | 52.1%, 0.44 | 52.1%, 0.44 | 54.0%, 0.45 | 52.1%, 0.44 |
| control (no real objects): links bound (K4 < 1%) | 9.6% | **0.35%** (7 of 2,017) | - | 0.25% |
UNBIND fired 5-15 times per run (15 in the control).

- K4 PASS: chance no longer binds (0.35% vs 9.6%, a 27x drop). K2 and K3 FAIL but moved the right way
  (completion 45% vs 32%, cross-class 37% vs 48%). K1 FAIL: macro-concepts still fuse into one giant
  group (purity 10%). K5 PASS (both seeds near 10%).
- Why K1 still fails: chance is now filtered out, so the remaining cross-class links are mostly REAL
  co-occurrences. Some quarter concepts are shared by several classes (a sleeve or collar quarter of
  shirt / pullover / coat; a sole quarter of sandal / sneaker / boot), so they truly co-occur with
  quarters of each class. Macro-concepts are then the transitive closure (union-find) of bound links, and
  one bridge merges two whole groups; with ~37% bridges everything joins (largest group 130 cells). The
  fault is now in how groups are formed, not in the bind test: a shared part should not glue the wholes.
- The schedule choice made no difference (EVAL=all: same numbers within 1-2 points).
- Predictions: K1 fail (right; but I expected the giant fusion to go, and it did not), K2 40-50% (right,
  44.9%), K3 25-35% (fail right, actual 37-40%), K4 pass (right), K5 pass (right).

## 40. All four tests run again (experiment branch, 2026-10-11)

Every script of sections 36-39 was run again from scratch, with no change to code or seeds (logs
`logs/rerun_*.log`): Test 1 (`seq_test.py`, seeds 0 / 1), Test 2 (`flip_test.py`, `relabel_test.py`,
`relabel2_test.py`), Test 4 (`fragment_test.py`, `bind_test.py` and `bind2_test.py`, seeds 0 / 1 and the
control). The first run's result files were backed up to `~/neosss_backups/run1_results_2026-10-11/`.
- **Every result reproduced exactly.** All result JSONs were byte-identical except one wall-clock field
  (flip_test 64 s instead of 35 s, because 12 runs shared the CPU; the original file was kept). Test 1:
  task 1 still bit-for-bit identical after 10 tasks (99.95% / 100.00%), all 20 classes 86.33% / 86.59%.
- **Test 3, power, measured again by the user** (`sudo sh run_power.sh`, after the reruns had finished;
  logs `logs/power_metrics_rerun.txt`, `logs/power_phases_rerun.txt`, results `power_results_rerun.json`,
  same sample rule as the first run: samples in [phase start + 2 s, phase end]):

| one core, 20 s each | first run: power, ns/step, uJ/step (above idle) | rerun: power, ns/step, uJ/step (above idle) |
|---|---|---|
| idle | 0.11 W | 0.53 W (0.18-2.76 W: the laptop was busier) |
| jar learning | 5.24 W, 625 ns, 3.28 (3.21) | 6.35 W, 609 ns, 3.87 (3.55) |
| MLP learning | 5.37 W, 640 ns, 3.43 (3.36) | 6.58 W, 634 ns, 4.17 (3.84) |

  Still under the 10 W cap on one core; the jar used 7.6% less energy per step than the MLP above idle
  (first run: 4.5%). The absolute watts were ~1.1 W higher on both, with a noisier idle baseline, so
  the background load differed between the runs; the jar < MLP ordering held in both.

## 41. The variant jar, kept separate (experiment branch, 2026-10-11)

At the user's request the jar with the RELABEL and BIND laws is a separate jar, a VARIANT, not a change
to the main jar. Everything of sections 37-39 moved (with git history) into `variant_jar/`:
`laws_extra.py` -> `variant_jar/variant_laws.py`; `relabel*.c`, `bind*.c` and their tables ->
`variant_jar/laws/`; the four test scripts -> `variant_jar/`; prompts, predictions, results and logs
into `variant_jar/prompts/`, `predictions/`, `results/`, `logs/`. The main jar imports nothing from it;
the variant imports the main jar's modules and data. After the move all four laws' self-checks are
CLEAN, all four ports match the compiled tables, and all eight runs (relabel v1 / v2; bind v1 / v2 seeds
0, 1 and control), started from another directory, rewrote byte-identical result files. The README lists
the main jar's results for the four tests and the variant jar's results in a separate table.

## 42. The Blind Sandbox Grid, small (experiment branch, 2026-10-11)

The user's test, made small and fast: one never-reset stream on one core; the world changes without
warning every 20,000 steps; the learner sees only a 20-number sensor reading, picks 1 of 4 actions, and
gets a reward. Day 1: an 8x8 maze (shortest path 14). Day 2: balance a 2-joint arm (two coupled inverted
pendula). Day 3: the arm with sensor noise and dead inputs (each reading zero with probability 0.2).
Day 4: the Day 1 maze with reversed controls. World `sandbox_env.py`, test `sandbox_test.py`, variant
`variant_jar/sandbox_variant.py`, predictions `PREDICTIONS_sandbox.md` and
`variant_jar/predictions/PREDICTIONS_sandbox_variant.md` (commit 7ae4e20, after a smoke run, before the
full runs), results `sandbox_results_s*.json`, `variant_jar/results/sandbox_variant_results_s*.json`,
power `sandbox_power_results.json`. Checks before any learner ran: random reaches the goal in 10% of
episodes and balances ~27 steps; a hand-written controller balances 200 / 200 steps on Day 2 and Day 3.
The jar has NO reward law, so it learns by "keep what worked": an episode that beats the mean of the
previous 20 has its moves taught to the concept law (reading -> action; loops erased; the last 10 moves
before a fall dropped). It acts with the resonating cell's action and explores otherwise (and on 10% of
steps). Settings fixed before the runs: rho 0.75, cap 2,000, epsilon 0.1.

Last quarter of each day, seed 0 / seed 1 (maze: reached the goal, mean steps; arm: mean steps balanced
of 200):

| | main jar | variant jar (RELABEL v1 = v2 here) | Q-learning (tabular) | random |
|---|---|---|---|---|
| Day 1 maze (first quarter) | 97% / 99%, 25 / 19 steps | 97% / 100%, 28 / 17 | 97% / 98%, 30 / 31 | 19% / 12% |
| Day 1 maze (last quarter) | 100% / 99%, 18 / 56 | 100%, 18 / 16 | 100%, 16 / 16 | 12% |
| Day 2 arm | 38 / 29 | 40 / 21 | **57 / 46** | 28 / 25 |
| Day 3 noisy arm | 33 / 34 | 34 / 37 | 28 / 28 | 26 / 27 |
| Day 4 reversed maze | **0% / 0%** | **0% / 0%** | **100%, 16 / 16** | 4% |
| maze probe (greedy) after Day 1 | 100% / 0% | 100% / 100% | 100% / 100% | - |
| maze probe after Day 3 | 0% / 100% | 100% / 0% | 100% / 100% | - |
| cells / taught moves | 1,061 / 22,567; 1,221 / 18,377 | 1,070 / 21,549 (6 relabels); 1,059 / 22,798 (10) | 1,224 / 1,236 states | - |

Power (`sudo sh run_sandbox_power.sh`, the same stream with 100,000-step days, seed 0, one core; idle
0.57 W):

| | CPU power, mean (max) | time per step | energy per step |
|---|---|---|---|
| main jar | 5.99 W (6.81) | 69.5 us | 416 uJ |
| variant jar v1 / v2 | 6.15 W (8.30) / 5.32 W (7.45) | 76.1 / 73.6 us | 468 / 392 uJ |
| Q-learning | 6.51 W (4 samples only) | 13.5 us | 88 uJ |

- The jar learns a new world quickly from nothing (the maze in its first quarter-day, a little faster
  than Q-learning) and stays under the 10 W budget throughout (max 8.3 W). Everything else failed:
  - Arm: barely above random, and below Q-learning.
  - Noisy arm: at random level, like every learner.
  - Reversed controls: never recovered, 0% on both seeds and both jars.
  - Day 1 kept: not reliably (each jar lost the maze once in 2 seeds, at a greedy probe).
  - Speed and energy: ~5x slower and ~5x more energy per step than tabular Q-learning.
- Why Day 4 fails: with no reward law the jar learns only from episodes that went better than usual.
  Under reversed controls every episode fails, so nothing is taught and RELABEL (variant) is never
  reached; and every reading still resonates with a Day-1 cell, so the jar rarely explores.
- Why Day 1 is not kept: the maze and the arm share the 20 sensor slots, so arm readings resonate with
  maze cells (cosine >= 0.75) and the concept law LEARNs them into maze prototypes. Duplicated cells
  from noisy kept episodes also make the greedy maze path fragile (seed 1 lost it already on Day 1).
- Predictions: Day 1 >= 90% within 1.5x shortest (seed 0 right, seed 1 wrong: 56 steps); arm 30-80
  (38 right, 29 just below); noisy arm near random (right); Day 4 jar fails / Q recovers (right);
  Day 1 kept >= 80% (wrong); variant same as the main jar and Day 4 fails (right on Day 4; Days 1-3
  differed slightly because of 6-10 relabels); under 10 W (right).
- What the jar would need: a reward law (learn from failure as well as success, e.g. a REPEL toward
  moves that preceded failure) and a way to keep separate worlds apart (the routing law's separate
  pools, which kept tasks exactly in Test 1).

## 43. THE ULTIMATE LAW on the Blind Sandbox (experiment branch, 2026-10-11)

Law: `dotlaw/originals/ultimate.c` (from `prompts/ultimate_law_prompt.md`). The paste as received is kept
verbatim as `ultimate_paste.txt`; the chat had eaten comment asterisks and added markdown fences, and only
those were restored (the repaired copy equals the paste apart from asterisks, spaces and one newline).
Self-check CLEAN: partition PASS 26, REINFORCE 10, HOLD 192, SWITCH 6, SHELVE 6, WAKE 16; every bit votes.
Port `ultimate_law.py` matches the compiled table on all 256 bytes. Test `ultimate_test.py`. Predictions
`PREDICTIONS_ultimate.md` (commit a6c661d, after smoke runs, before the full runs). Results:
`ultimate_results_s*.json` and `logs/ultimate_s*.log`.
- Streams: the prompt's K1-K7 stream (Days 1-5 of 20,000 steps; Day 5 = the normal maze again) and a
  control (the maze alone for 80,000 steps), seeds 0 and 1.
- Two runs: the law as specified, and PROPOSALS=1. The latter applies the law's own two proposals, which
  its text names as risks but does not apply: STREAK counts only R <= m - 1 s, and SHIFT is two-sided.
- Body choices stated before the runs: candidates are recruited latest first (loops erased); dormant
  cells do not block recruiting.

Last quarter of each day unless marked (maze: reached the goal; arm: steps balanced of 200), seed 0 / 1:

| | as specified | PROPOSALS=1 | Q-learning | target |
|---|---|---|---|---|
| Day 1 maze, first quarter (K6) | 61% / 88% | 65% / 85% | 97% / 98% | >= 95% |
| Day 1 maze, last quarter | **0%** / 98% | 3% / 0% | 100% | - |
| Day 2 arm (K3) | 44 / 45 | 31 / 27 | 85 / 40 | >= 57 / 46 |
| Day 3 noisy arm (K4) | 33 / 38 | 29 / 27 | 27 / 26 | >= 35 |
| Day 4 reversed maze (K1) | **0% / 0%** | 0% / 0% | 100% | >= 90% |
| Day 5 maze again, first quarter (K2) | **0% / 0%** | 0% / 0% | 100% | >= 90% |
| Day-1 VERIFIED cells unchanged at Day 5 (K2) | no (3 of 4 switched) / yes (16) | no / no | - | yes |
| control: after reaching 90%, never below 80% (K5) | never reached (collapsed to 0%) / **yes** | collapsed / collapsed | yes | yes |
| control: SWITCH + SHELVE per cell (K5 < 0.02) | 3.96 / 24.8 | 7.96 / 8.70 | - | < 0.02 |
(Q-learning's seed-0 arm differs from section 42, 85 vs 57, only because section 42's maze probes used
its random generator.)

- The law, as written and as built to the prompt's body, failed K1-K6 (K7, power, is measured below).
  Its two proposals made things worse. Its own guarantees all held: no cell was changed by an episode
  it did not answer, no VERIFIED cell was switched while VERIFIED, and prototypes never moved.
- Why. The fault is in the measurements I specified in the prompt, not in the ladder:
  1. Episode-level credit. Every cell that answered in an episode gets the episode's BETTER / WORSE,
     so a correct cell is switched when the episode went badly for another reason. By chance ~40% of
     episodes are WORSE, so STREAKs switch good cells; the broken path makes more episodes WORSE and
     sets SHIFT, which switches every answering cell at once: a collapse (control seed 0, Day 1
     seed 0, both proposal runs).
  2. No way out of total failure. When every episode times out at -200, R equals the baseline, so
     nothing is BETTER or WORSE and no act fires; and every reading still resonates, so the jar barely
     explores. Days 4 and 5 and the collapsed controls stay at 0% for good.
  3. WAKE never comes. Day 5 pays the same -200 as Day 4, so no SHIFT and the shelved Day-1 cells
     sleep on (the law's own risk b, which a two-sided SHIFT does not help). VERIFIED is not a latch:
     Day-1 cells lost it after later WORSE evaluations and were then switched (seed 0: 3 of 4).
- What a next law needs: credit per cell, not per episode (did this cell's move bring the goal nearer,
  or precede a fall?), an absolute failure fact (a timeout or a fall counts as failure whatever the
  baseline), and an act to abstain when a cell's every action has failed, so the jar explores.
- Predictions: K1 fail, K3 fail, K4 fail, K5 fail and K6 fail were right for both runs. K2: recall
  fail was right, but the bit-for-bit pass was wrong for 3 of 4 runs (cells lost VERIFIED, then
  switched).

## 44. THE ULTIMATE LAW v2 on the Blind Sandbox (experiment branch, 2026-10-11)

Law: `dotlaw/originals/ultimate2.c` (from `prompts/ultimate_law_v2_prompt.md`), saved verbatim (the paste was
intact). Self-check CLEAN: partition PASS 34, REINFORCE 8, HOLD 200, SWITCH 2, SHELVE 2, WAKE 8, RELEASE 2,
and the rules partition all 256 words. The superoptimizer cut the 10-rung act map into three bit lanes
after posing it whole starved. Port `ultimate_law.ultimate2_act` matches the compiled table on all 256
bytes. Test `ultimate2_test.py`. Predictions `PREDICTIONS_ultimate2.md` (commit abcabc6, after a smoke run,
before the full runs). Results `ultimate2_results_s*.json`. Body choices stated before the runs:
- the world reports SUCCESS / FAILURE (maze goal / step limit; arm alive at the limit / fall);
- a dormant cell's would-have outcomes are kept by the body in a separate watch record, because HOLD
  freezes the cell's own counters;
- EXHAUSTED counts the action that failed now;
- as in v1: latest-first recruiting, and 10% random steps.

Seed 0 / seed 1 (maze: reached the goal; arm: steps balanced of 200):

| | v1 | **v2** | Q-learning (same run) | target |
|---|---|---|---|---|
| Day 1 maze, first quarter (K6) | 61% / 88% | 92% / **100%** | 97% / 98% | >= 95% |
| Day 1 maze, last quarter | 0% / 98% | **99% / 100%** (39 / 19 steps) | 100% (16) | - |
| Day 2 arm, last quarter (K3) | 44 / 45 | **84 / 44** | 85 / 40 | >= Q |
| Day 3 noisy arm (K4) | 33 / 38 | 29 / 29 | 27 / 26 | >= 35 |
| Day 4 reversed maze (K1) | 0% / 0% | **0% / 0%** | 100% | >= 90% |
| Day 5 maze again, first quarter (K2) | 0% / 0% | **97% / 99%** | 100% | >= 90% |
| Day-1 VERIFIED cells unchanged at Day 5 (K2) | no / yes | **yes (27) / yes (25)** | - | yes |
| control: stable after 90% (K5) | collapsed / yes | **yes / yes** | yes | yes |
| control: SWITCH + SHELVE + RELEASE after 90% (K5) | - | **0 / 0** | - | < 2% of cells |
| time per step | ~20 us | 24 / 25 us | ~12-15 us | - |

- PASSED K2 and K5. Proven Day-1 knowledge survived the arm days and the reversed maze bit for bit,
  and woke when the normal maze returned: 97-99% from the first quarter of Day 5, without relearning.
  On the control the maze was learned and then never disturbed (0 changes).
- K3: seed 1 beat Q-learning (44 vs 40); seed 0 missed it by 1 step (84 vs 85).
- K6: seed 1 passed (100%); seed 0 missed (92%).
- FAILED K1 (reversed controls still 0%) and K4 (noisy arm 29).
- Why K1 fails: on Day 4 SHELVE and WAKE alternate (61 / 62 and 49 / 52 times) and nothing new is
  learned (REINFORCE 0).
  1. A shelved cell's readings go unanswered and are explored.
  2. But the body counts a dormant cell as FAILED whenever the episode failed anywhere, so after 3
     failed episodes of exploration it WAKES, answers wrongly again, and is shelved again.
  3. Meanwhile no episode succeeds or beats a baseline of -200, so no candidate is ever recruited.
  The WAKE fact should require that a REPLACEMENT cell answered its readings and failed, not merely
  that the episode failed. That was my prompt's definition, not the law's.
- Predictions: K1 fail (right; I expected some progress, there was none); K2 pass (right); K3 fail
  (right on the verdict, wrong on the level: the arm reached Q-learning's level); K4 fail (right);
  K5 pass (right); K6 fail (right; better than predicted, 92% / 100%).

## 45. The drone wind tunnel: continuous states (experiment branch, 2026-10-11)

The user's continuous-state test, made small and fast. A drone holds a hover; 12 continuous readings
(position error, velocity, angles, turn rates) at 100 Hz; 9 pushes; Ornstein-Uhlenbeck gusts. Day 1
calm air, Day 2 crosswinds (steady 3 m/s, 2 m/s gusts, drag 1.0 instead of 0.3), Day 3 calm air again;
30,000 steps (5 minutes of flight) each. An episode ends at a crash or after 1,000 steps (10 s).
- Files: world `drone_env.py`, test `drone_test.py`, predictions `PREDICTIONS_drone.md` (commit 9b3bbc4,
  after a smoke run, before the full runs), results `drone_results_s*.json` and `logs/drone_s*.log`.
- Learners (settings fixed before any run):
  - the main jar with THE ULTIMATE LAW v2 (the body of `ultimate2_test.py`, generalized; its sandbox
    results stayed identical), reading each number through 5 Gaussian bumps (60 inputs), rho 0.9;
  - tabular Q-learning on the binned readings (5^12 states);
  - a small DQN trained by backprop (12-64-64-9);
  - random.
- Checked first: random flies ~128 steps (calm) and ~98 (crosswind). A hand-written controller flies
  1,000 / 1,000 in calm air and 639 in crosswinds, using an integral term; the wind was lowered from
  4 to 3 m/s before any learner ran, because at 4 even that controller failed.

Mean flight in steps (of 1,000), seed 0 / seed 1:

| | jar (ultimate v2) | Q-table | DQN (backprop) | random |
|---|---|---|---|---|
| Day 1 calm, last quarter | **213** / 178 | 108 / 102 | 153 / **201** | 129 / 128 |
| Day 2 crosswind, last quarter | 111 / 100 | 83 / 88 | **142 / 139** | 113 / 117 |
| Day 3 calm, first 10 episodes | 177 / 196 | 90 / 85 | 166 / 114 | 121 / 127 |
| Day 3 calm, last quarter | **224 / 192** | 95 / 110 | 96 / 126 | 131 / 127 |
| time per step | 31 us | 28 us | 146 us | 10 us |

- Nobody learned to fly. The best is ~2 of the 10 seconds; the hand controller holds all 10. In
  crosswinds no learner beat random by much (DQN 142 / 139 vs 113 / 117).
- Among the learners, the jar did best in calm air:
  - Day 1: 213 / 178 vs DQN 153 / 201.
  - Day 3: 224 / 192 vs DQN 96 / 126; the DQN got worse on its return to calm air.
  - It came back to Day-1 level at once on Day 3 (first 10 episodes 177 / 196 vs Day 1's 213 / 178).
  - It cost about a fifth of the DQN's time per step.
- The tabular Q-learner, which won the small grid worlds, is below random here (95-110): with 5^12
  binned states its table never fills (6,800-6,900 states seen). That was the point of this test.
- Day-1 VERIFIED cells (8 / 12): their actions were all unchanged, and none was released. But their
  prototypes moved slightly (cosine >= 0.97 to the old ones), because REINFORCE refines a proven cell
  toward close readings it answers, which the law allows. So "bit for bit" does not hold on
  continuous readings.
- Predictions:
  - jar Day 1 100-300: right;
  - Q-table 100-200: right;
  - DQN best on Day 1 at 200-600: wrong (best only on seed 1, 153 / 201);
  - Day 2 all low: right;
  - Day 3, the jar about equal to Day 1: right;
  - DQN lower on Day 3, then recovering: wrong (it got worse, not better);
  - Day-1 cells bit for bit: wrong (prototypes refined);
  - none near the hand controller: right.

## 46. THE LIVING JAR: every cell carries all the laws (experiment branch, 2026-10-11)

The user's design: the laws are not for one jar, but for each cell in it. `living_jar.py` builds one
jar whose every cell runs the concept, rule, relate and ultimate (v2) laws on its own bytes (the exact
tables). Each law owns one part of the cell:
- concept law: the situation it stands for;
- rule law: the shift its own action makes, i.e. what it imagines comes next;
- relate law: links to the cells that came next;
- ultimate law: its action, credit, proof, sleep and wake.
THINKING: before acting, the top 3 resonating cells each predict where their action leads (rule
APPLY, else a strong link) and the one predicted to land on the best-proven cell answers.
Files: test `living_test.py`; predictions `PREDICTIONS_living.md` (commit f54cdab, after smoke runs,
before the full runs); results `living_results_*.json`.
Body choices stated before the runs:
- dormant cells sit outside the concept competition;
- proven cells are frozen for the concept law;
- a newborn cell explores until a credited move gives it its action. In the first smoke, newborns took
  a random action at once and the maze became a fixed loop (0%).

Seed 0 / seed 1, against the single-law v2 jar (sections 44-45):

| | living jar | v2 jar |
|---|---|---|
| sandbox Day 1 maze, first -> last quarter | 93% -> 100% (21 steps) / 100% -> 100% (19) | 92% -> 99% (39) / 100% -> 100% (19) |
| Day 2 arm / Day 3 noisy arm (last quarter) | 38 / 31, 27 / 29 | 84 / 44, 29 / 29 |
| Day 4 reversed maze | 0% / 0% | 0% / 0% |
| Day 5 maze again, first quarter | 94% / 100% | 97% / 99% |
| Day-1 VERIFIED cells unchanged at Day 5 | yes (27) / yes (32) | yes / yes |
| control: stable after 90%, changes after | yes, 0 / yes, 0 | yes, 0 / yes, 0 |
| drone Day 1 calm, last quarter | 174 / 172 | 213 / 178 |
| drone Day 3 calm, first 10 -> last quarter | 158 -> 165 / 156 -> 169 | 177 -> 224 / 196 -> 192 |
| drone Day-1 VERIFIED cells unchanged at Day 3 | **yes (14) / yes (15)** | no (prototypes refined) |
| answers chosen by rule / link / resonance alone | sandbox 31k / 5k / 23k; drone 58k / 0.1k / 1.4k | - |
| thinking overruled the closest cell | 1.6-1.8k (sandbox), 7.9-13.4k (drone) | - |
| time per step | 135-206 us | 25-31 us |

- The parts work together. The cells form their own situations, learn what their actions do (42-89
  confirmed rules), link up (520+ links in the sandbox), and decide by imagined results (most answers
  in the drone came through a cell's rule).
- In this jar proven knowledge is exact even on continuous readings: the drone's Day-1 proven cells
  were bit for bit unchanged, which the v2 jar did not achieve.
- It did not beat the single-law jar:
  - equal on the maze (a shorter path on seed 0: 21 vs 39 steps) and on the Day-5 return;
  - worse on the arm (38 / 31 vs 84 / 44) and slightly worse in the drone (174 / 172 vs 213 / 178);
  - 5-8x slower per step;
  - still 0% under reversed controls (the same WAKE measurement as v2).
  Imagination by one-step rules does not yet help balance tasks, where the next reading depends on
  momentum more than on the push.
- Predictions:
  - Day 1 slower: wrong (93 / 100%, as fast as v2);
  - arm 30-60: right;
  - reversed 0%: right;
  - Day 5 70-95%: right / better (100%);
  - control changes 2-10%: wrong (0);
  - drone about the same: right (slightly lower);
  - not beating the single-law jar: right.

## 47. Which laws are for the jar and which are for its cells (experiment branch, 2026-10-11)

The user: some laws are for cells, some are for the jar. From each law's own header (its unit) and
the facts it reads:

| level | law | written for | governs | last used |
|---|---|---|---|---|
| JAR | dot | ONE dot of the jar at one step | when a dot acts: RESTART / DRIFT / PREDICT / PROMOTE (the jar's search physics) | sections 4.3, 25 (fine-tuning) |
| JAR | direction v1 / v2 | ONE hunter dot before it moves | where and how far it moves (the jar's gradient-free search direction) | sections 4.3, 25 |
| JAR | memory | ONE dot at one step of the RUNNING jar | dots that TAKE, HOLD and RELEASE a symbol (the jar's working memory) | sections 3, 11, 12 (30/30 seeds hold 1,000 steps) |
| JAR | routing | ONE player at one round of the JAR OPTIMIZER | which players may change while a new skill is learned: KEEP / FREE / CLAIM / TUNE | section 3, 10 (exactly zero forgetting across skills) |
| CELL | concept | ONE dot (cell) at one input | a concept cell's prototype and label | sections 13-46 |
| CELL | relate | ONE link slot of ONE concept cell | links between cells | 14, 36, 46 |
| CELL | rule | ONE rule cell | a rule (shift) and when to apply it | 15-16, 46 |
| CELL | merge, merge2, replay | ONE rule cell at a consolidation / replay round | consolidating rules in sleep | 17-19 |
| CELL | feature, develop, tenure, reopen, online | ONE feature cell / slot | the perception layer: growth, critical period, locking, new slots | 20-30 |
| CELL | ultimate v1 / v2 | ONE committed concept cell after an episode | its action, proof, sleep and wake | 43-46 |
| CELL (variant jar) | relabel, bind | ONE concept cell / link slot | rule flips; bound links | 37-39 |

Some facts inside cell laws are measured on the WHOLE jar and handed to every cell:
- online law: NOVEL (the window's poorly explained rate);
- ultimate v1: SHIFT (the stream's drop);
- relabel v2: REGIME;
- routing law: POOL_LOW, CONSOLIDATE;
- direction: SPREAD, WINNING, LATE;
- dot law: CONVERGED.

What this shows: since section 13 every test used CELL laws only.
- The four JAR laws have not run since September: dot and direction (the jar's own gradient-free
  search), memory (its working memory) and routing (its zero-forgetting ownership of skills).
- The living jar (section 46) was a society of cells with no jar around it.
- In the multi-world tests the cells had to do the jar's work themselves: keeping worlds apart
  (routing's job), holding which world we are in (memory's job), and tuning continuous control
  (the job of the dot and direction laws).

## 48. THE FULL JAR: jar laws at jar level, cell laws in the cells (experiment branch, 2026-10-11)

`full_jar.py` (test `full_test.py`; predictions `PREDICTIONS_full.md`, commit 544e458, before the full
runs; results `full_results_*.json`). Each law runs at its own level, with exact tables.
- Jar level, the four jar laws:
  - memory: memory dots hold the current world's id;
  - routing: at a world's end its proven cells and its controller are CLAIMed and KEPT; owned cells
    answer only in their world;
  - dot + direction v2: a 16-dot swarm searches a linear controller in imagination, rolling it
    through the cells' own rules.
- Cell level, every cell: concept, rule (one rule cell per push), relate, ultimate v2.
- Worlds:
  - a world cell (concept law) over the first readings of an episode;
  - a robust outcome alarm;
  - trials of known worlds of the same signature (kept only inside that world's own band of returns);
  - probes of an older same-signature world every 20 episodes.
Development on seed 0 changed six things, each stated in the predictions file; seeds 1 and 2 are the
clean test. Seed 2 also got fresh runs of the earlier jars and the rivals.

Sandbox (first -> last quarter of each day) and drone (last quarter, Days 1-3), seed 0 (dev) / 1 / 2:

| | full jar | living jar | v2 jar | Q-learning |
|---|---|---|---|---|
| Day 1 maze | 100 -> 100% / 100 -> 100% / **0 -> 0%** | 93-100 -> 100% | 92-100 -> 99-100% | 97-99 -> 100% |
| Day 2 arm | 44 / 30 / 29 | 38 / 31 / 48 | 84 / 44 / 28 | 85 / 40 / 75 |
| Day 4 reversed maze | **64 -> 94%** / 0 -> 0% / **48 -> 100%** | 0% / 0% / 0% | 0% / 0% / 0% | 100% |
| Day 5 maze again (first quarter) | 61% / 99% / 4% | 94 / 100 / 99% | 97 / 99 / 100% | 100% |
| Day-1 VERIFIED cells unchanged at Day 5 | yes (16) / yes (34) / (none verified) | yes | yes | - |
| control: stable after 90%, changes after | yes, 0 / yes, 0 / yes, 4 (0% for the first 5 quarter-days) | yes | yes | yes |
| drone calm / crosswind / calm again | 179 / 106 / 193; 152 / 108 / 152; 152 / 104 / 120 | 174-206 / 90-118 / 165-205 | 178-213 / 100-111 / 192-224 | DQN 153-201 / 139-146 / 96-126 |
| time per step | 216-344 us | 135-206 us | 25-31 us | 12-15 us |

- For the first time, a jar learned the reversed controls: 94% on the development seed and 100% on
  fresh seed 2. The jar laws made it possible: the outcome alarm opened a new world, routing kept the
  maze's proven cells out of it, and the free cells relearned. On seed 0 the plain maze was then
  recalled on Day 5 (61% -> 100%), with the Day-1 proven cells bit for bit unchanged.
- But it is unreliable, and the fault is in the jar-level world machinery (my body), not in the laws.
  The world's signature (the mean of an episode's first 10 readings) changes when the jar's own path
  through the maze changes, so spurious "new worlds" open (8-14 worlds for 5 real days).
  - Seed 2: the maze was split into a new world after 102 episodes on Day 1, and the jar never learned
    it (0%); the plain maze on Day 5 also failed (4%).
  - Seed 1: the reversed maze was never learned (0%).
  - Arm and drone: no better than the simpler jars; 10x slower than the v2 jar.
- Predictions (seeds 1 / 2):
  - Day 1 >= 90%: right / wrong (0%);
  - arm 25-40: right;
  - reversed a coin flip, above 0: wrong (0%) / right (100%);
  - Day 5 >= 90%: right / wrong (4%);
  - Day-1 cells unchanged: right;
  - control stable: right (seed 2 slow to start);
  - drone no better than v2: right.
- What would make it reliable: a world identity that does not depend on the jar's own path. For
  example, the readings' statistics over a whole episode, or what the readings respond to (the cells'
  rules), instead of the first readings.

## 49. THE FULL JAR, VERSION 2: world identity by what the cells' rules explain (experiment branch, 2026-10-11)

`full_jar_v2.py` (version 1, `full_jar.py`, kept unchanged); test `VERSION=2 python3 full_test.py`;
predictions `PREDICTIONS_full2.md` (commit bdb8218, before the test runs); results
`full2_results_*.json`. Two changes from version 1.
1. **World identity.** A world is what its cells' rules explain. Each step is explained by world k
   when one of k's cells recognizes the reading and its confirmed rule for that push agrees with the
   observed shift. This does not depend on the jar's own path. The rules:
   - change: the fit drops by 3 standard errors and >= 0.15, or the robust outcome alarm fires;
   - return: another world explains the present better, with no extra flight;
   - plus version 1's outcome-alarm probe.
2. **The search's controller no longer acts.** On 16 development seeds (10-25, the maze control):
   - with it acting, maze learning was 0.65 (4 seeds never learned);
   - with it off, 0.87;
   - every other way of letting it act gave 0.59-0.67.
   The dot and direction laws still search in imagination, and routing still claims the controller.
Model selection (a 10-episode settle period after switches), on development seeds 10-15 at full
length: rejected (reversed 0.60 vs 0.84 without it). Test seeds 1, 2, 3 were used for nothing before
the test; seed 0 was used in development; seed 3 got fresh runs of every other jar and rival.

Sandbox, seed 0 (dev) | 1 | 2 | 3 (Day 1 last quarter / arm / reversed maze last quarter / Day 5 first
quarter), with the means over the clean seeds 1-3:

| | seed 0 | seed 1 | seed 2 | seed 3 | reversed (clean mean) | Day 5 (clean mean) |
|---|---|---|---|---|---|---|
| **full jar v2** | 100 / 34 / 88 / 92% | 100 / 26 / **70** / 97% | 90 / 32 / **100** / 67% | 100 / 34 / **100** / 95% | **90%** | **86%** |
| full jar v1 | 100 / 44 / 94 / 61% | 100 / 30 / 0 / 99% | 0 / 29 / 100 / 4% | 100 / 30 / 0 / 0% | 33% | 34% |
| living jar | 100 / 38 / 0 / 94% | 100 / 31 / 0 / 100% | 100 / 48 / 0 / 99% | 100 / 34 / 0 / 93% | 0% | 97% |
| v2 single-law jar | 99 / 84 / 0 / 97% | 100 / 44 / 0 / 99% | 100 / 28 / 0 / 100% | 100 / 34 / 0 / 100% | 0% | 100% |
| Q-learning | 100 / 85 / 100 / 100% | 100 / 40 / 100 / 100% | 100 / 75 / 100 / 100% | 100 / 46 / 100 / 99% | 100% | 100% |

- Day-1 VERIFIED cells unchanged at Day 5: yes on all four seeds (27-35 cells).
- Control stable after 90%: seeds 0, 1, 3 yes (0 changes); seed 2 no (81-91%, 14 changes, 2 worlds).
- Drone (last quarter, calm / crosswind / calm):
  - full jar v2: 201 / 112 / 204, 214 / 128 / 203, 188 / 103 / 186, 181 / 117 / 184;
  - v2 single-law jar: 178-213 / 100-113 / 142-224;
  - DQN: 138-201 / 123-146 / 96-126.
- Time per step: 566-719 us (the per-step world fits), vs 25-31 us for the v2 single-law jar.

- The world identity fix works. On the clean seeds the full jar v2 learned the reversed controls
  (70 / 100 / 100%, mean 90%; every jar without the jar laws: 0%; version 1: 33%) and recalled the plain
  maze afterwards (97 / 67 / 95%, mean 86%). The Day-1 maze was learned on every seed (v1: a 0% seed),
  and proven Day-1 knowledge stayed bit for bit unchanged. It is the first jar to pass both K1 and K2
  on most seeds.
- In the drone it was as good as the best jars, and its return to calm air on Day 3 was strong (184-204).
- Limits:
  - Q-learning still does every maze day perfectly, and the arm better (40-85 vs 26-34);
  - one control seed was unstable;
  - the arm and crosswinds are unsolved;
  - it is the slowest jar (0.6-0.7 ms per step).
- Predictions (all made before the test): Day 1 >= 90% on all three (right: 100 / 90 / 100); reversed
  >= 90% on 2 of 3, mean ~0.8 (right: 2 of 3, mean 0.90); Day 5 >= 90% on 2 of 3, mean ~0.9 (right: 2
  of 3, mean 0.86); Day-1 cells unchanged (right); arm no better (right); control mostly stable (right,
  seed 2 not); drone about the same (right, slightly better on two seeds); more reliable than v1 (right).

## 51. THE SCALING TEST, stopped (experiment branch, 2026-10-12)

The user: "the jar itself is a new kind of learning method, just like ML in 2012 ... better and cheap and can scale up".
`scaling_test.py` (predictions `PREDICTIONS_scaling.md`, commit 6303555, before any run): MNIST, Fashion, CIFAR-10 at 1 /
10 / 100% of the data; the jar at 32 / 128 / 512 feature cells vs backprop MLPs and CNNs; settings picked on validation;
training multiply-adds counted. The first run had finished nothing after 26 minutes ("i want fast results"); a faster
restart (5 development passes, smallest jobs first, 12 workers; commit b654606, before any result) finished 50 backprop
jobs and no jar job before the machine ran short of memory and the session ended. No result for the jar: the test is open.

## 52. Small arithmetic tests (experiment branch, 2026-10-12)

The user: "running out of memory, so run small tests that have concrete arithmetic". `arith_test.py`, predictions
`PREDICTIONS_arith.md` (before the run), results `arith_results.json`. Numbers 0-199 and the operators are random 64-d
vectors (no structure given away); the jar uses the concept law (a cell per number and per question key), the relate law
(a fact is one window) and the routing law (links that answer a finished skill are claimed); every fact is shown ONCE.
Rival: a backprop MLP (128 hidden) trained until it gets every fact right. 5 seeds, 2 s in total.

| test | jar | backprop MLP |
|---|---|---|
| T1 memorize the 100 facts a + b (0-9) | **100%**, one showing each, 1.96 M multiply-adds | 100% after 65-80 epochs, 1,040 M (530x) |
| T2 a + k (k <= 9) from n -> n + 1 alone (never shown) | **100%** by following k links; learning wrote 99 links, no multiply-adds | 100% when iterated on its own answers; 10-15 epochs, 110 M |
| T3 a + b after learning a x b | **100%, unchanged** (routing claimed all 100 links) | **3-14%** (forgot) |
| T4 a + b with digits 10-19 (never seen) | **abstains on 100%, 0% wrong** | 97.5-100% wrong |
| T4 chains past 99 | abstains on 100% | 100% wrong |
| learned state | 206 KB | 202 KB |

- All predictions right except the size: the jar's learned state is as large as the MLP's (the 200 question keys' prototypes).
- Honest reading: T1 and T3 are memory (the jar's T3 result is structural: + and x questions have different key cells, and
  routing protects the links as well); T2 shows chaining facts it was taught into sums it never saw, but the MLP does it
  too when it is iterated; the clear differences are cost (530x fewer multiply-adds for T1), no forgetting, and abstaining
  instead of answering wrong.

## 53. Classic learning tests of jar learning (experiment branch, 2026-10-12)

The user: "it's a new way of learning, jar learning, just like ML; those are the tests I want" (chose all four).
`learning_tests.py`, predictions `PREDICTIONS_learning.md` (commit before the run), results `learning_results.json`, 56 s.
The jar learns with its own laws only: L1-L3 the concept law with a teacher (each example shown once); L4 the inference
law (now also in neosss: `inference_law.py`, `dotlaw/originals/inference.*`, CLEAN) over 64 pattern cells, credited on
training sequences. Rival: a backprop MLP.

| test | jar | backprop MLP |
|---|---|---|
| L1 a + b mod 97, learn half the table, answer the other half | **0.0%** (chance 1%) | **89-92%** |
| L2 XOR | 100% | 100% (linear: 0-50%) |
| L2 10-bit parity, held-out half | **1-2%** | **88-91%** |
| L3 digits, 1 / 5 / 10 / 50 per class | **61.6 / 84.8 / 91.1 / 96.9%** | 55.5 / 83.3 / 90.1 / 95.2% |
| L3 training multiply-adds | **330x / 190x / 145x / 54x fewer** | |
| L4 continue new arithmetic sequences | **100%** | 40.7% |
| L4 new Fibonacci-like sequences (larger starts) | **92.7%** (7.3% wrong) | 0% |
| L4 new geometric (x2) sequences | **100%** | 45.3% |

- Where jar learning wins: learning from few examples (every count of digits, by 1-6 points, at 54-330x fewer
  multiply-adds) and continuing sequences whose rule its laws can express (arithmetic, Fibonacci, x2 = x + x), exactly,
  where backprop extrapolates badly.
- Where it fails completely: generalizing to held-out combinations of SYMBOLS (mod-97 arithmetic, parity). Its learner
  stores prototypes and answers by resemblance; a new pair resembles stored pairs that share one operand, and a new bit
  string resembles strings one bit away, so it is always wrong (0-2%, below chance). Backprop learns an internal
  representation and gets 88-92%. Jar learning has no law that discovers hidden structure in symbols.
- Predictions: 9 right, 5 wrong (MLP parity 88-91% not chance; jar's margin at 5 per class +1.5 not >= 5; 54x not
  >= 100x at 50 per class; Fibonacci 92.7% not 100%; geometric answered, not abstained, because only x2 sequences fitted).

## 54. THE STRUCTURE LAW (experiment branch, 2026-10-12)

Section 53 showed jar learning failing held-out symbol arithmetic (0%) and parity (1-2%) where backprop gets ~90%. The
user asked for a law. Prompt `prompts/structure_law_prompt.md`; the law `dotlaw/originals/structure.c` (verbatim from the
user's superoptimizer: one byte per symbol cell per consolidation round, acts FOLLOW / HOLD / MOVE / RESEED / LOCK),
compiled -Werror, self-check CLEAN (totality over 2^32 inputs); port `structure_law.py` equal to the C on all 256 bytes.
The body (exactly as the prompt): each symbol cell holds 16 phases; a fact says its parts compose (add) to its whole;
each cell's target is where its facts say it belongs, MOVE goes half way to the consensus; answer an unseen combination
only when every part is LOCKED and the composition lands on a whole (cos >= 0.9). Test `structure_test.py`, predictions
`PREDICTIONS_structure.md` (before the run), results `structure_results.json`, `structure_mlp20_results.json`. 5 seeds.

| test | jar with the structure law | backprop MLP |
|---|---|---|
| T1 a + b mod 97, learn half, answer the other half | **100% on 4 seeds** (72.4% on one, the rest abstained), **0% wrong**, 12-14 rounds, 0.1 s | 89-92% (5,000 steps) |
| T3 the same from 20% of the table | **98-100%, 0% wrong** | **0%** |
| T2 10-bit parity, held-out half | 0% (abstains on 100%, 0% wrong) | 88-91% |
| T4 no structure (random answers) / a symbol never seen | locks nothing, answers nothing / abstains 100% | answers everything |
| T5 learn mod 97, then mod 89 | mod 97 positions bit for bit unchanged | - |
| T6 cost | 9.0e7 operations, 0.3 s, 12 KB | 4.7e12 multiply-adds (52,000x) |

- The cells DISCOVERED the structure: every coordinate settled on theta_x = 2 pi k x / 97 with k != 0 (k = 51, 28, 91, 45
  on seed 1), the Fourier representation backprop networks reach when they "grok" modular addition, here with no
  gradients, in 12 rounds. Held-out facts fit (residual 0.007). With 20% of the facts it still answers 98-100%, where
  backprop memorizes and gets 0%. It never answered wrong in any test.
- Honest caveat: the body gives the cells the FORM of the answer (positions on circles that compose by adding: a
  commutative group), and modular addition is exactly such a group. The law finds which group structure fits; it does
  not invent the idea of a group. Operations that are not compositions of this kind are outside it.
- Two faults, both in MY body, not in the law:
  - Parity never moved: all 11 cells of a fact correct the same error at once, each half way, so they overshoot about 5x
    and oscillate (mean residual ~1.0 for 200 rounds); because the residual still dips now and then, STUCK (not fallen for
    5 rounds) never holds and nothing reseeds. Fix to test: MOVE by 0.5 / (cells in the fact), STUCK = no new best for 5 rounds.
  - Seed 0 of T1: 7 cells sit where their facts AGREE (>= 0.9) but do not FIT (residual 0.035 flat): they MOVE forever,
    and STUCK is ignored when AGREE, so they never reseed. The prompt's S10 made AGREE override STUCK.
- Predictions: T1 (4 of 5 in the predicted 2-4), T2, T4, T5, T6 right; T3 wrong (better, not worse); "wrong answers when
  a seed collapses" wrong (no seed collapsed; 0% wrong everywhere).

## 55. Fixing parity for the structure law: body versions 2-5 (experiment branch, 2026-10-12)

The user: "fix parity and test again". The law is unchanged; each body change was predicted before its run, and from
version 3 on judged on FRESH seeds (5-9, 10-14, 15-19), because each was found on the seeds before.

| body | change | parity right (wrong) | a + b mod 97 (T1) | seeds |
|---|---|---|---|---|
| 1 (section 54) | as the prompt | 0% on all (0%) | 100% on 4, 72.4% | 0-4 |
| 2 | MOVE 0.5 / (cells in a fact); STUCK = no new best for 5 rounds; 1,000 rounds | 0 / 0 / 41 / 80 / 0% (0%) | 94.9-100%, all 5 | 0-4 |
| 3 | FITS tolerance 0.05 x cells / 3 | 0% on all (0%) | 91.4-100% | 5-9 |
| 4 | AGREE margin scaled the same way | 0.6-7.6% (0%) | 97.1-100% | 10-14 |
| 5 | LANDS margin scaled the same way | **47.7 / 95.5 / 27.1 / 49.6 / 98.8% (0%)** | 99.0-100% | 15-19 |

- Version 2 showed that the cells DO find parity's structure on every seed: on 7-11 of the 16 coordinates every bit
  flips by exactly pi. What blocked the answers was my body's margins, set for 3-cell facts: a parity fact composes 11
  cells, and their errors add. Version 3 loosened only FITS and broke the body fact the law relies on (FITS => AGREE):
  cells fitted without agreeing, the law answered its "unreachable" word with HOLD, as written, and everything waited.
  Versions 4-5 scaled AGREE and LANDS by the same rule (equal precision per cell), keeping a + b unchanged.
- With version 5, parity is answered on 2 of 5 fresh seeds (95.5%, 98.8%) and never wrongly on any. On the other 3, one
  or two cells never lock: they sit at residual 0.184 against the 0.183 bar, because their partners LOCKED first with
  small errors and never move again; the last cell inherits that error floor. Its facts agree, so the law moves it (S6)
  and never reseeds it (S10); a reseed would return to the same place anyway.
- Through all five versions: a + b mod 97 held-out 91-100% (from 20%: 85.8-100%), never a wrong answer in any test or
  seed, nothing locked without structure, skill 1 bit for bit unchanged.
- What is left is in the law's rules (my prompt), not the body: a locked cell can never be revised, so early small errors
  are frozen in, and AGREE overrides STUCK. A STRUCTURE LAW v2 would need a way to reopen a locked cell whose partners
  cannot fit around it.

## 56. THE STRUCTURE LAW v2 (experiment branch, 2026-10-12)

Prompt `prompts/structure_law_v2_prompt.md`; the law `dotlaw/originals/structure2.c` (verbatim from the user's
superoptimizer; acts FOLLOW / HOLD / MOVE / RESEED / LOCK / REOPEN; LOCK only when STALLED; a locked cell the body BLAMES for a
trapped partner REOPENS, never a protected one), compiled -Werror, self-check CLEAN (totality over 2^32 inputs); port in
`structure_law.py` equal to the C on all 256 bytes. Body exactly as the prompt (section 55's margins; MOVE 0.5 / n;
STALLED = no new best for 5 rounds; blame = the locked, unprotected partner with the highest residual, reopened < 2 times).
`LAW=2 SEEDS=20 python3 structure_test.py`, predictions in `PREDICTIONS_structure.md` (before the run), FRESH seeds 20-24,
results `structure2_results_s20.json`, 55 s.

| test | law v2 | law v1 + fixed body (sec. 55) | backprop MLP |
|---|---|---|---|
| a + b mod 97, learn half, answer the other half | **100% on all 5, 0% wrong** | 99-100% | 89-92% |
| the same from 20% | **100% on all 5** | 91-99% | 0% |
| 10-bit parity, held-out half | **100 / 100 / 100 / 98% on 4 of 5**, 0.2% on one, 0% wrong | 2 of 5 | 88-91% |
| no structure / unseen symbol | locks nothing / abstains 100% | same | answers all |
| mod 97 kept after mod 89 | bit for bit | bit for bit | - |
| cost (mod 97 half) | 2.4e8 operations, 0.8 s, 12 KB (19,000x under backprop) | | 4.7e12 |

- Every success criterion of the prompt holds (T1-T7), and no answer was wrong in any test or seed. Jar learning now
  generalizes to unseen combinations of symbols in both classic tests where it scored 0-2% before (section 53), with no
  gradients, from less data than backprop needs (20%), and without forgetting.
- REOPEN never fired. The gain came from the other change: LOCK waits until a cell stops finding better positions, so no
  cell froze a small error in early, and no partner was trapped.
- The failing parity seed (21) is a body measurement fault, mine: its residual is flat at ~0.166 from round 300, but 9
  cells keep moving because each round still yields a vanishingly small "new best" (any improvement > 1e-9 counts), so they
  are never STALLED and never lock. A new best should need a real improvement (e.g. >= 0.001).
- The caveat of section 54 stands: the body gives the cells the form (phases that compose by adding); the law finds
  which structure of that form the facts have.

## 57. Scaling the structure law (experiment branch, 2026-10-12)

The user: "test scaling now" (structure scaling, then lighter image scaling). `structure_scale_test.py`, predictions
`PREDICTIONS_structure_scale.md` (before the run), results `structure_scale_results.json`, 38 min, peak 761 MB. Law v2 and
its body, with one change stated before the run (a new best must improve by >= 0.001); a fixed amount of data per symbol,
so the share of the table falls as the problem grows; backprop (embeddings / MLP, 60 s each); fresh seeds 30-32.

| problem | data seen | jar right (wrong) | backprop |
|---|---|---|---|
| a + b mod 97 | 31% | **100 / 100 / 100% (0%)** | 74-91% |
| a + b mod 997 | 3% | **100 / 74 / 73% (0%)** | 0% |
| a + b mod 9,973 | 0.3% | 0% (abstained on all, 0% wrong) | 0% |
| 10-bit parity | 49% | **99-100% (0%)** | 56-62% |
| 14-bit parity | 4.3% | 0% (abstained on all) | 49-51% (chance) |
| 20-bit parity | 0.1% | 0% (abstained on all) | 50% (chance) |

- At 10x the symbols and 3% of the table the jar still answers 73-100% (backprop 0%), and it never answered wrong at any
  size; at 100x (mod 9,973, 0.3%) and at 14-20-bit parity it found nothing and abstained.
- Why: a RESEED storm (mod 9,973: ~397,000 reseeds in 1,000 rounds, ~4% of all cells every round). My change for this run
  (a new best must gain >= 0.001) labels slowly improving cells STALLED, and the law reseeds a STALLED cell that neither fits
  nor agrees, wiping its progress. In a bigger system each round improves each cell less, so a fixed 5-round window and a
  fixed gain do not scale; the measurement must scale with how fast the whole system is converging. At mod 997 REOPEN fired
  for the first time (~1,940, near the limit of 2 per cell) and 3% of cells still never locked.
- Cost grew with the facts: mod 9,973 took 347 s for 1,000 rounds (1.29 MB of state); mod 997 7-35 s.
- Verdict for this test: the structure law scales to 10x with little data, ahead of backprop, but not to 100x as measured;
  the limit found is in my body's STALLED measurement, not yet in the law.

## 58. THE SCALING TEST on images, light (experiment branch, 2026-10-12)

Section 51's test, made light after it ran the machine out of memory (`LIGHT=1 python3 scaling_test.py`: one job at a time;
the jar at 32 / 128 feature cells, an MLP and a CNN; settings on validation; predictions in `PREDICTIONS_scaling.md`, all
before the run), results `scaling_light_results.json`, 37 min.

| data | MNIST jar / MLP / CNN | Fashion jar / MLP / CNN | CIFAR-10 jar / MLP / CNN |
|---|---|---|---|
| 1% | **92.7** / 86.7 / 90.7 | 77.1 / **78.1** / 75.2 | 27.7 / 31.3 / **33.6** |
| 10% | 96.6 / 94.7 / **97.1** | 82.8 / 82.8 / **84.4** | 38.9 / 41.4 / **49.7** |
| 100% | 98.1 / 98.1 / **99.0** | 87.2 / 89.1 / **90.1** | 48.7 / 52.1 / **66.9** |

- With more data the jar improves about half as fast as the CNN (error falls 3.8x vs 9.7x on MNIST, 1.8x vs 2.5x on
  Fashion, 1.4x vs 2.0x on CIFAR from 1% to 100%). It is ahead only on MNIST with 1% of the data; the CNN's lead grows with
  data (CIFAR at 100%: 18 points).
- It is cheaper: 4-9x fewer training multiply-adds than the CNN at every size (but slower in wall-clock time, one patch at
  a time in Python). Growing the jar helps (32 -> 128 cells at 100%: +0.7 / +2.2 / +4.5).
- Verdict on "better, cheap and scales like 2012" for perception: cheap yes; better only with very little data; it does not
  scale with data the way backprop does. Together with section 57: the structure law scales to 10x with little data where
  backprop cannot, but neither part of the jar has shown backprop's scaling.

## 59. A bigger image jar (512 cells) (experiment branch, 2026-10-12)

The user: "a big jar scales more, so with big data it wins"; "yes, test 512 image jar". `BIG=1 python3 scaling_test.py`
(the jar alone at 512 feature cells, 10% and 100% of the data, settings as section 58; predictions before the run),
results `scaling_big_results.json`, 34 min.

| | jar 512 cells | jar 128 cells | CNN |
|---|---|---|---|
| MNIST 10% / 100% | **97.6** / 98.6 | 96.6 / 98.1 | 97.1 / **99.0** |
| Fashion 10% / 100% | 80.3 / 85.1 | 82.8 / 87.2 | 84.4 / **90.1** |
| CIFAR 10% / 100% | 35.1 / 43.2 | 38.9 / 48.7 | 49.7 / **66.9** |

- The bigger jar helps only on MNIST (and there it beats the CNN with 10% of the data); on Fashion and CIFAR it is worse
  than the 128-cell jar at both data sizes, and its gain does not grow with data. The claim "a big jar wins with big data"
  is not supported on images with these settings.
- Likely reasons (not yet tested): the code keeps the top 20 responses whatever the number of cells, so 512 cells give a
  sparser code; and 5 development passes give each cell fewer wins to develop on.

## 60. THE LIFETIME LAW: jars are born, retire and die, so the big jar keeps learning (experiment branch, 2026-10-12)

The user: "each jar has a lifetime: when a jar's potential goes down, new ones rise, so they keep learning constantly";
"they are adaptable". Prompt `prompts/lifetime_law_prompt.md`; the law `dotlaw/originals/lifetime.c` (verbatim from the
user's superoptimizer: one byte per small-jar slot per life checkpoint; acts FOLLOW / KEEP / RETIRE / DISSOLVE / SPAWN),
-Werror, self-check CLEAN (it found that my prompt's L3 lacked ~PROTECTED: 8 unreachable words, settled by L2); port
`lifetime_law.py` equal to the C on all 256 bytes. Test `lifetime_test.py`, predictions `PREDICTIONS_lifetime.md` (before
every run), results `lifetime_results*.json`.
The stream: 12 skills (a + b mod p, p = 97 ... 43, each on fresh symbols, 30 facts per symbol, batches of 500) plus a NOISE
skill (random answers) after the 6th, through only K = 6 jar slots; each small jar learns with THE STRUCTURE LAW v3; a
retired jar is protected by THE ROUTING LAW and answers from the archive. Control: the same jars, no lifetime law (a jar is
built when a slot is free and lives forever).

| body (fresh seeds) | with the lifetime law | without |
|---|---|---|
| 1 (60-62) | 10 / 7 / 8 of 12 skills | 4 / 2 / 3 |
| 2 (63-65): USED also counts a jar that still answers its own facts | 11 / 10 / 8 | 3 / 1 / 1 |
| 3 (66-68): a jar adopts new symbols of its skill; spawns never take owned symbols | 9 / 11 / 10 | 5 / 5 / 6 |
| **4 (69-71): a spawn takes one group of related unexplained facts** | **12 / 12 / 12** | 6 / 6 / 6 |

- With body 4 every criterion of the prompt holds: every skill >= 90% held-out within 2-3 checkpoints, the 12th as fast as
  the 1st (no loss of plasticity); all 12 retired jars bit for bit unchanged; at most 2 living jars; no wrong answers; the
  noise skill never answered right and never mixed into a real one; without the law exactly the first 6 skills are learned.
- The three faults found on the way were all in my body (each traced, fixed, and judged on fresh seeds): (1) USED counted
  only facts of the window, so a finished jar whose data had ended was dissolved with its knowledge; (2) a spawn re-owned
  symbols another jar had learned; (3) one spawn took the whole pool, mixing noise with the next skill.
- What it shows: with a lifetime, a fixed number of jar slots keeps learning a stream twice as long as the slots, at a
  constant pace, never forgetting and never answering wrong. This is the jar's answer to continual learning's loss of
  plasticity, on a stream of exactly solvable skills.

## 61. Why the structure law does not learn parity beyond 10 bits (experiment branch, 2026-10-12)

The user: "investigate why not on parity". `parity_investigation.py` (fresh seeds 90-91), results
`parity_investigation.json`, a few minutes. The flat jar (structure law v3) on 14-bit parity:

| experiment | result |
|---|---|
| E1 more data: 4% / 25% / 50% of all 16,384 strings | 0 of 2 seeds / 1 of 2 / **2 of 2 at 100%** |
| E2 head start (700 strings, 4%): 0 / 7 / 11 / 13 of 14 bits start at the solution | 0% / **100% / 100% / 100%** |
| E3 GF(2) elimination (exact, not the jar): 10 / 14 / 20 / 30 bits from n + 5 strings | 100% / (19 strings: not determined; 700: 100%) / **100% / 100%** |

- The information is there: 25 strings determine 20-bit parity and 35 determine 30-bit parity exactly (E3).
- The jar fails because of HOW it learns: every MOVE goes to the consensus, an AVERAGE over a cell's facts. Parity carries no
  signal in any average over fewer than all its bits (13 of 14 bits say nothing about the answer), so from a random start
  the pull towards the solution is exponentially small in the number of bits. It needs either a large share of all strings
  (E1: 25-50%) or a start where many bits are already right (E2: with half the bits right, 4% of the strings suffice and
  everything locks). This is the statistical-query barrier that also stops gradient methods on parity (backprop here:
  49-51%); averaging learners need exponentially many examples, exact elimination needs n + 1.
- The same likely holds for the other failures of section 57-60 (mod 9,973 at 0.3% of the table, 8-digit sums): one big
  averaging relaxation from a random start, with too weak a signal per cell.
- What could break it: a way for the jar to COMBINE facts instead of only averaging them. Positions compose in a group, so
  two facts can be subtracted: what they share cancels and a SHORTER fact remains (two strings that differ in one bit and
  in parity say "this bit flips by pi"). Combining facts this way is elimination done by the jar's own cells.

## 62. The lifetime law on the problems one jar could not settle (experiment branch, 2026-10-12)

The user: "now try them with lifetime law". `lifetime_hard_test.py` (each problem streamed in 10 batches through the
lifetime jar, body v4; predictions before the run), results `lifetime_hard_results.json`. Parity 14 and 20 (3 seeds each)
and mod 9,973 stayed at 0% (abstained, never wrong); mod 997 stayed at 100%. Jars were born and dissolved ~11 times per
parity run: a newborn has 2 windows (600 rounds) of grace and then must improve by 1% per window, and these problems are
slower than that, so the restarts cut them short. The lifetime law solves "too many skills for too few jars" (section 60),
not "one problem too slow for one jar" (section 61).

## 63. THE COMBINATION LAW (experiment branch, 2026-10-12)

Section 61 found that the jar cannot learn parity beyond 10 bits because it learns by averaging. The user asked for a law;
prompt `prompts/combination_law_prompt.md`; the law `dotlaw/originals/combination.c` (verbatim from the user's
superoptimizer: one byte per fact cell per derivation round; acts FOLLOW / HOLD / DERIVE / FLAG), -Werror, self-check CLEAN
(it notes PARTNER and CANCELS are inert on reachable words, kept as fault guards); port `combination_law.py` equal to the C
on all 256 bytes. Body `combination_jar.py`: the structure law v3 over relations (+-1 coefficients), a derivation round every
25 rounds (each fact pairs with the fact sharing most symbols; the combination is the difference or sum that cancels more),
flagged symbols never lock. Test `combination_test.py` with all the laws and the lifetime law; predictions
`PREDICTIONS_combination.md`; fresh seeds 100-102; results `combination_results.json`.

| test | the combining jar | without combination |
|---|---|---|
| **14-bit parity from 4% of the strings** | **100% on 3 of 3 seeds, 0% wrong, 0.6-2.9 s** | 0% |
| 20 / 30-bit parity | 0% (abstained) | 0% |
| 20-bit parity from 40 strings | ~4% right, ~4% WRONG | - |
| digit sum mod 10 (8 digits) | 0% (abstained) | 0% |
| random labels | contradictions flagged, 100% abstained | - |
| mod 97 / mod 997 / 10-bit parity | 100% (no harm) | - |
| a protected skill while learning another | bit for bit unchanged | - |
| with the lifetime law: 12-skill stream / 14-bit parity streamed | 12 of 12 / 99.9% | - |

- For the first time the jar learns parity past the averaging barrier: at 14 bits it derives the 4-symbol fact "flipping bit
  i flips the answer" for every bit (206 derived facts from 700 strings), and every cell locks. Backprop on the same data:
  ~50%.
- At 20 bits it stalls, and the cause is my prompt's SHORTER (a result must be shorter than the SHORTER parent): only 14 of
  20 bits got a flip fact; 770 derived facts say "flip bits i and j together", and combining one with bit i's flip fact would
  give bit j's - a result as long as the shorter parent, which SHORTER forbids. Elimination needs such substitutions.
- With very little data (40 strings at 20 bits) the cells locked on a structure the facts do not determine and 4% of
  answers were wrong: the first time the jar answered wrong above 2%. The jar needs to know when its solution is not unique.

## 64. THE STRUCTURE LAW v3 (experiment branch, 2026-10-12)

Prompt `prompts/structure_law_v3_prompt.md` (reseed only stalled OUTLIERS; STALLED at the system's pace; the jar's size m
grows with the problem); the law `dotlaw/originals/structure3.c` (verbatim, -Werror, self-check CLEAN; port equal on all 256
bytes); `structure3_test.py`, predictions `PREDICTIONS_structure3.md`, fresh seeds 40-42, 2.2 h.
- mod 97 and mod 997 (3% of the table): 100% on every seed, never wrong (v2: 73-100% at 997); REOPEN did its job (53-87 per
  run), and the reseed storm is gone (0 reseeds at every size; v2 had ~397,000 at mod 9,973).
- But mod 9,973 (0.3%) and parity at 14-20 bits still lock nothing (0%, abstained), at m = 16, 64 and 256: a bigger jar
  never helped. With the storm gone they simply do not converge (section 61 explains why: averaging moves).
- Random answers and unseen symbols: abstained on all; an old skill stays bit for bit while a new one is learned.

## 65. THE RECURSIVE JAR (experiment branch, 2026-10-12)

The user: "what if those dots inside the jar are also jars with cells: one big jar, many small jars, relating, a recursive
model". `recursive_jar.py`: no new law; small jars (groups of inputs) compose their inputs, the concept law sends each
pattern to an output cell, the big jar composes the outputs; structure law v3 everywhere. Development on seed 49 (stated):
a part fits only when the fact above fits; margins count the whole tree; up to 20,000 rounds. `recursive_test.py`,
predictions `PREDICTIONS_recursive.md`, fresh seeds 50-52, 83 min.
- Parity 10: 100% on every seed (as the flat jar); its small jars compressed 32 patterns to 12-26 outputs.
- Parity 14 / 20 / 30 and 8-digit sums: 0% (abstained), like the flat jar; the small jars kept one output per pattern, and
  the big jar over those chunk symbols never converged. Backprop: chance.
- All predictions right. Recursion alone does not get past the averaging barrier; the combination law (section 63) did,
  at 14 bits.

## 66. ALL THE LAWS TOGETHER on a mixed stream (experiment branch, 2026-10-12)

The user: "no recursion; try with all laws, combination and lifetime, each cell relating, learning". `allaws_test.py`: THE
LIFETIME LAW over 6 small-jar slots (body v4); inside every small jar THE STRUCTURE LAW v3 (symbol cells learn positions)
and THE COMBINATION LAW (fact cells relate pairs of facts and derive shorter ones); THE ROUTING LAW protects retired jars.
A stream of 12 mixed skills on fresh symbols (mod 97, parity 10, mod 89, parity 12, digit sum of 4 digits, mod 83, NOISE,
parity 14, mod 79, digit sum of 5 digits, parity 11, mod 73), batches of 500 facts; fresh seeds 110-112; predictions in
`PREDICTIONS_allaws.md` before the run; results `allaws_results.json`, 7 min, 414 MB.

| arm | real skills learned (>= 90% on unseen facts), seeds 110 / 111 / 112 |
|---|---|
| **all laws** | **11 / 11 / 11 of 11** |
| without the combination law | 8 / 7 / 9 (parity 14 and the 5-digit sum never; sometimes parity 11-12) |
| without the lifetime law | 6 / 6 / 6 (only the skills that got a slot) |

- With every law in its place the jar learned every real skill of a mixed stream twice as long as its slots, including the
  ones that defeated each law alone (14-bit parity, 5-digit sums), with 0% wrong answers, never answering the noise, and
  every finished skill bit for bit unchanged after retirement. At most 2-3 jars were alive at once.
- Each law carried a part that the others could not: combination got past the averaging barrier inside a jar; lifetime
  freed and reused slots so the stream could go on; routing kept the finished skills exact; structure v3 did the learning.
- Limits: the skills are clean, exactly solvable structures with a fixed amount of data; 20-30-bit parity, 8-digit sums and
  mod 9,973 at 0.3% still fail (sections 61-64), and the combination law v2 (substitutions, a uniqueness guard) is next.

## 67. The jar vs backprop on the identical stream (experiment branch, 2026-10-12)

The user: "did we beat anything with 11/11?" - section 66 compared the jar only with itself. `stream_backprop.py` runs
backprop on the identical stream (`allaws_test.make_skills`: the same 12 skills, training facts and unseen questions; seeds
110-112, the seeds of section 66). A question is the multi-hot of its parts; the network answers with the most likely of the
skill's possible answers. Three rivals, budgets raised after a development run on seed 109 (100 steps per batch and weight
decay 0.01 did not even learn a skill right after its data; 5,000 joint steps were too few): SEQUENTIAL (one network learns
the stream batch after batch, 500 AdamW steps per batch, weight decay 1.0, no replay); PER SKILL (a separate network per
skill, told the skill, all its data at once, up to 5,000 steps, step picked on validation); JOINT (one network on all data at
once, 20,000 steps). Predictions for this comparison were NOT written before it (the jar's results on these seeds were known,
and backprop's dev run on seed 109 had been seen). Results `stream_backprop_results.json`, `logs/stream_backprop.log`.

| method | real skills learned, seeds 110 / 111 / 112 | wrong answers |
|---|---|---|
| **the jar, all laws (section 66)** | **11 / 11 / 11 of 11** | **0%** |
| backprop, per skill (told the skill, all data at once) | 5 / 6 / 6 | all it does not get right |
| backprop, joint (all data at once) | 5 / 5 / 6 | all it does not get right |
| backprop, sequential (the same stream as the jar) | 0 / 0 / 0 | all it does not get right |

- Per skill, backprop learns the four modular skills (99-100%) and sometimes 10-bit parity (85-94%); it does not get 11-14-bit
  parity (50-80%) or the digit sums (11-42%). The jar learns all of them.
- On the stream itself (sequential), backprop learns some skills right after their data (10-bit parity 88-98%, 14-bit parity
  50-99%) and forgets every one by the end (chance): catastrophic forgetting. The jar keeps every retired skill bit for bit.
- Backprop always answers, so everything it gets wrong is a wrong answer; the jar answered nothing wrong.
- Time: the jar ~45 s per stream (section 66); backprop 48-63 s (sequential), 73-86 s (per skill), 83-101 s (joint).

## 68. MACHINE TEACHING: a language model teaches, the jar surpasses its teacher (experiment branch, 2026-10-12)

The user: "the future is machines teaching machines". Setup:
- TEACHER: Qwen2.5-7B-Instruct, 4-bit, local, greedy. It answered a fixed pool of questions once (`teacher_pool.py`,
  `teacher_pool.json`).
- STUDENTS: each sees only the questions and the teacher's answers, never the truth. They are scored against the truth on
  questions they never saw (`teaching_test.py`).
- The tasks and the teacher's error pattern:
  - addition: a + b, 0..99, 600 taught; the teacher is 100% right;
  - mod 17: 145 of the 289 pairs taught; the teacher is 48% right. It is right 137/153 when a + b < 17 and 3/136 when the
    sum wraps: it never reduces mod 17 correctly;
  - digit sums of 4-digit numbers: 1,000 taught; the teacher is 66% right, and its errors are mostly small (+1 in 238 of 674).
- Students:
  - JAR: the combining jar with a new ROBUST BODY, learned by two twins; it answers only when the twins agree;
  - JAR PLAIN: the same twins without the robust body;
  - BACKPROP: an MLP on one-hot parts, AdamW, the step picked on held-out TEACHER answers. On dev, weight decay 0, 0.01, 0.1
    and 1 all memorized and did not generalize.
- The robust body was built on dev seed 129, and three other rules were rejected (`PREDICTIONS_teaching.md`):
  - a cell's residual is the median of its facts';
  - a fact outside its fit margin AND worse than twice the median fact is set aside as a teacher's error;
  - a cell whose facts are all set aside uses all of them.
- Predictions were committed (c0896a9) before the fresh seeds 130-132. Results are in `teaching_results.json` and
  `logs/teaching_test.log`.

| task (teacher right) | JAR right / wrong | JAR PLAIN right / wrong | BACKPROP right / wrong |
|---|---|---|---|
| **digit sums** (65 / 64 / 65%) | **75.4 / 0.4, 78.0 / 0.2, 76.9 / 1.0** | 0 / 0 on all three | 22 / 78, 21 / 79, 18 / 82 |
| mod 17 (49 / 46 / 51%) | 1.4 / 0, 9.7 / 0, 20.8 / 0 | 0 / 0 | 1.4 / 98.6, 0.7 / 99.3, 3.5 / 96.5 |
| addition (100%) | 0 / 0, 0.1 / 0, 0 / 0 | 18.1 / 0, 4.4 / 0, 1.3 / 0 | 0 / 100, 0.5 / 99.5, 0 / 100 |

The questions the teacher itself gets wrong (digit sums, ~350 per seed):
- the jar answers 72%, 68% and 74% of them correctly and repeats the teacher's mistake 0% of the time;
- backprop gets 13-15% of them right and repeats the teacher's mistake 16-17% of the time.

**The jar learned the true rule from a teacher wrong a third of the time and beat its teacher by 10-14 points, while giving
at most 1% wrong answers.** Backprop learned less than its teacher knew.

Predictions:
- T1 PASS on 3 of 3: the jar surpasses the teacher, is >= 60% right and <= 3% wrong, gets >= 50% of the teacher's errors right
  and copies 0%.
- T2 PASS: backprop stays under its bounds.
- T3 FAILED on the letter on seed 132: 20.8% right against the predicted <= 20%, with 0% wrong. The jar answered only the
  sums below 17, which the teacher knew. It got 0% of the teacher's wrong mod-17 answers right: what the teacher never showed
  was not invented.
- T4 FAILED: JAR PLAIN on addition was 18%, 4% and 1% against the predicted 10-50% on every seed. Clean addition from 6% of
  the pairs is weak for the jar, and the robust body makes it worse (0%), as predicted.
- T5 PASS: every jar arm is <= 1% wrong; backprop is >= 78% wrong.
- T6 PASS: the jar took 18-134 s per task with both twins, no gradients.

Honest limits:
- The robust body was chosen on the dev seed after seeing the teacher's error pattern.
- It wins on noisy teaching and loses on clean teaching. One body for both is open: a jar that measures how noisy its teacher
  is and switches by itself.
- mod 17 shows the limit of learning from a teacher: a student cannot learn the wrap-around from facts that never show it.
  The jar abstained there; backprop answered wrongly.

## 69. THE COMBINATION LAW v2 on fresh seeds (experiment branch, 2026-10-12)

**Setup:**
- Law: `dotlaw/originals/combination2.c` (CLEAN, port equal on all 256 words); prompt `prompts/combination_law_v2_prompt.md`.
- The jar: structure law v3 + combination law v2 and its body + the TWIN GUARD (two twins from independent starts; a question is answered only when both give the same answer).
- Two body changes were made on dev seed 119 and stated before this run:
  - only derived facts shorter than half the shortest original feed the cells;
  - facts are weighted 1 / (n - 1).
- Criteria Y1-Y7 were fixed in the prompt before the law was written. Predictions are in `PREDICTIONS_combination2.md` (commit 27016c8, before the runs).
- Fresh seeds 120-122, files `combination_v2_test.py` and `stream_v2_run.py`. Five processes ran in parallel, not pinned to one core.

| test | v1 (section 63) | **v2 + twins, seeds 120 / 121 / 122** |
|---|---|---|
| 20-bit parity, 1,000 strings | 0% (abstained) | **100 / 100 / 100% right, 0% wrong** (222 s, both twins) |
| 30-bit parity, 1,500 strings | 0% (abstained) | **100 / 100 / 100%, 0% wrong** (583-586 s) |
| 20-bit parity, 40 strings (facts leave it open) | ~4% right, **~4% wrong** | **0% wrong**, 100% abstained |
| digit sum mod 10, 8 digits, 2,000 numbers | 0% | **100 / 100 / 100%, 0% wrong** (574-579 s) |
| random labels, 14 bits | abstained | 0% wrong, 100% abstained, 515-556 facts flagged, nothing locked |
| 14-bit parity / 10-bit / mod 97 / mod 997 | 100% | 100% (152 rounds) / 100 / 100 / 100% |
| a protected skill (mod 97), then parity 10 in the same jar | bit for bit | **bit for bit**, mod 97 100% -> 100%, parity 10 alongside 100% |
| 12-skill mixed stream, all laws, seed 120 | 11 of 11 | **9 of 11** (mod 89 80%, digit sum 5 0%), 0% wrong, retired skills bit for bit, 37 min |

The derived facts reached exactly the cap, 4 x the originals (4,000 / 6,000 / 8,000), and never went over it. A single twin alone was 0% wrong
everywhere too.

**Verdicts:**
- **Y1 PASS** (3/3 at 20 and at 30 bits).
- **Y2 PASS.**
- **Y3 PASS** (3/3; I had given it 50/50).
- **Y4 FAILED.** Every single skill stays at 100%, but the mixed stream fell from 11 to 9 of 11. It was 10 on dev; I expected 10-11.
- **Y5 PASS.**
- **Y6 PASS with notes:**
  - derived facts <= 4 x;
  - no gradients;
  - every run under 10 minutes with both twins (the longest was 586 s);
  - the learned state is under 1 MB (phases plus derived facts). The peak process memory was 1.1-1.6 GB;
  - the runs were not pinned to one core.
- **Y7 PASS.**

**What it means:** with v2 the jar does Gaussian elimination by itself, cell by cell. The averaging barrier (section 61) is
broken up to 30-bit parity and 8-digit sums from about 1-2% of the data, with no wrong answers. Where the facts leave the
answer open, the twins disagree and the jar says nothing.

**Open:** in the lifetime stream, v2 + twins (37 min) is slower and learns fewer skills than v1 (11 of 11 in 45 s). Most
likely the lifetime law retires a jar before both twins finish.

## 70. THEORY, part 1 (experiment branch, 2026-10-12)

The user: "start the theoretical math now". The full statements and proofs are in `THEORY.md`; the machine checks are in
`theory_checks.py` (35 s; `theory_checks.json`, `logs/theory_checks.log`).

**Proven:**
- **Thm 1:** a question follows from the facts iff its fact is in their integer lattice (Pontryagin duality). So derived
  facts are always sound.
- **Thm 2:** for group tasks, the exact solutions are the characters. The Fourier features are forced, not designed.
- **Thm 4:** the parity lattice is spanned by f_0, the flip facts Δ_i and 2δ.
- **Thm 5:** MOVE is a damped Jacobi-Newton step on the jar's own residual. With step ETA / (cells per fact), it contracts
  for every ETA < 2. A constant step of 0.5 diverges for facts with more than 4 cells: this is the section 55 overshoot,
  checked (parity 10: 0.013 -> 0.75 with step 0.5; -> 3e-5 with 0.5/11).
- **Thm 6:** at a random start, the parity part of a cell's consensus has expected square 2^-(n-1). Averaging therefore needs
  about 2^(n-1) facts per cell (signal/noise with the jar's data: n = 10: 0.7, n = 14: 0.2, n = 20: 0.03). Combining facts
  lowers the order to 3.
- **Thm 7:** errors grow with the length of a derivation.
- **Thm 8:** a landing certificate that rules out wrong answers.
- **Thm 9:** never forgetting is a property of the law tables (all 256 words checked).
- **Thm 10:** the twin guard squares the error that comes from luck, not from the facts.
- **Prop 12:** the robust body locks a cell at the truth only where most of its facts are right (mod 17: 16 of 18 vs 2 of 16
  twin-slots).

**Corrections to the record:**
- **Sections 63 and 69, Y2 of the v2 prompt:** 40 strings DO decide 20-bit parity. 100% of unseen strings are decided on
  seeds 120-122; 30+ strings suffice, and 22 is the minimum. So v2's abstention there is incompleteness of the combination
  search, not "the facts leave it open". v1's 4% wrong answers were made at approximate solutions. Y2's measured pass stands;
  its stated reason was wrong.
- **Section 68, T4:** 600 true addition facts decide 97-98% of the unseen sums, so the jar's 1-18% on addition is a fault of
  its dynamics, not of the data.
- **Section 68, the teacher:** its own facts force all 136 pairs of mod-17 answers, and 561 of 666 digit-sum pairs, to be
  equal. Any learner that fits all of them exactly is reduced to tie-breaks; beating this teacher requires rejecting facts.

**Open:**
- P1: global convergence, and why addition fails;
- P2: completeness of ±1 combination;
- P3: a breakdown theorem for the robust body;
- P4: the twins' power on undecided questions;
- P5: rates from the spectral gap.

## 71. THEORY, part 2: the open problems worked out (experiment branch, 2026-10-12)

The user: "do the theoretical math yourself and figure out the open-ended math in jars". The write-up is `THEORY.md`
section V; the scripts and logs are in `theory2/`.

**P1, solved: why addition from 6% failed.**
- Two thresholds:
  - the facts decide at a degree of about ln p;
  - the move dynamics needs about 1.6 √p (degree 9 / 15 / 30 / 50 for p = 31 / 97 / 307 / 997; not a round-cap artifact).
- Below the dynamics threshold, coordinates get stuck in wrong global states (cycles), and these persist for 20,000 rounds.
- In the real jar:
  - a stuck coordinate stalls the residual, which is the mean over 16 coordinates;
  - LOCK (fits ∧ agree ∧ stalled) then freezes approximate positions;
  - the errors grow on unseen questions (0.34 → 0.55 rad).
- Prediction, confirmed: addition from 2,000 facts gives 99.4% right, 0% wrong, in 2 s (600 facts: 0.3%).
- The √p law explains the mod 9,973 failure: degree 90 against about 160 needed.
- Proven: the Fourier form of MOVE and an inverse theorem for the complete ℤ_p table.
- C1 (ln p) was refuted and replaced by C1′ (√p, possibly the known n^{3/2} threshold for random order-3 problems).

**P2.**
- Proven:
  - Lemma 13: combination is GF(2) elimination on supports, allowed only when the overlap's signs are consistent;
  - Lemma 14: patch substitution for parity.
- Exhaustive tests (n = 5-8, 110 instances): any ±1 combination 110/110; v2's length rule 103/110; v1's 0/110.
- 20-bit parity from 40 strings with v2's own rules: room 4× finds 1 of 20 flip facts, 100× finds all 20 in 18 rounds. So the
  section 69 abstention was the room cap.
- **A prediction FAILED:** combination does not rescue mod p below √p (0-0.4%). Prop 16 (proven): from 3-cell facts, the
  length rules only allow pairs sharing two symbols, about 2d²/9 of them, so no elimination is possible.

**P3.**
- Proven:
  - Prop 12b: any state that fits a majority of the facts is a fixed point of the robust body;
  - Prop 12c: local convergence under a correct majority.
- Measured on clean addition: setting facts aside cuts exact coordinates from 94.8% to 62.5% and full jars from 5 of 12 to 0.

**P4.**
- Proposition 15: at a Haar-random exact solution, an undecided question lands with probability 0 or k^-m.
- Measured: jars never answered undecided questions (0% right, 0% wrong), so the twins matter only against approximate locks.

**P5.** The bound on rounds holds: measured 32-61 rounds against bounds of 83-136, and the gap grows with density.

**Open:**
- proofs of C1′ and C2;
- a combination law that lets derivations grow temporarily (to close the ln p to √p gap);
- per-coordinate FITS and restarts;
- a switch-on rule for the robust body.

## 72. MACHINES TEACHING MACHINES: a chain (experiment branch, 2026-10-12)

The user: "machines training machines with the jar, do this test" (with the prompt for THE DERIVATION LAW,
`prompts/derivation_law_prompt.md`, written from Theory part 2). Files: `chain_test.py`, predictions
`PREDICTIONS_chain.md` (commit ce2bdc9, before the run), `chain_results_s14*.json`, `logs/chain_s14*.log`.

**Setup.**
- Task: the digit sum of a 4-digit number.
- Generation 0 is Qwen-7B (66% right). Generation k+1 learns ONLY from generation k's answers to 1,000 fresh questions.
- Two chains, each using the same machine at every generation:
  - the robust jar with twins, which teaches only what it answers;
  - an MLP, which answers everything.
- Scored on 2,000 held-out numbers. Fresh seeds 140-142.

| generation | jar chain, right (wrong) | backprop chain, right |
|---|---|---|
| 0, Qwen | 66 / 65 / 66 | (same teacher) |
| 1 | 66.6 (0.8) / 84.4 (0.1) / 75.8 (0.8) | 19.3 / 18.2 / 19.7 |
| 4 | **66.8 (1.4) / 84.8 (0.0) / 75.9 (0.2)** | **12.5 / 13.2 / 13.7** |

**Findings.**
- The jar chain does not decay: generations 2-4 are identical to generation 1 to within 0.4 points.
  - Each jar passes on only what it is sure of: 97-100% of the facts it teaches are right.
  - The next jar learns them 40-100× faster than from the noisy language model (2-6 s against 220 s).
- The backprop chain decays every generation, from 19% to 13%, by copying and compounding its teacher's errors ("model
  collapse").
- All four predictions passed. C4 passed on 2 of 3 seeds clearly; on seed 140 the jar was only 0.4 points above Qwen.

**Limit (predicted).** The jar chain cannot gain coverage. A symbol the first jar never locked is never taught onward, so
seed 140 stays at 67% for every generation.

## 73. THE DERIVATION LAW v1 and v2 (experiment branch, 2026-10-12)

**The laws.**
- From `prompts/derivation_law_prompt.md`, and from `prompts/derivation_law_v2_prompt.md`, which was written after v1's dev
  run.
- v1: `dotlaw/originals/derivation.c`. v2: `derivation2.c`.
- Both CLEAN; both ports equal the compiled tables on all 256 bytes (`derivation_law.py`).
- Both let a combination grow into a STEP (never fed to the cells) before it reduces.

**The bodies.** `RelJar(law_version=3 / 4)`.

**Files.** `derivation_test.py`; predictions `PREDICTIONS_derivation.md` (7ba36ae) and `PREDICTIONS_derivation2.md` (4ff48d5),
both committed before the fresh seeds 150-152; results `derivation*_results_*.json`, `stream_rel3/4_results_s150.json`,
`logs/derivation*/`.

| test (criterion) | combination v2 (section 69) | DERIVATION LAW v1 | DERIVATION LAW v2 |
|---|---|---|---|
| Z1 mod 307, degree 12 | 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| Z2 mod 997, degree 15 | (not run) | 0 / 0 / 0% | 0 / 0 / 0% |
| Z3 addition from 600 | 0.3% (section 71) | 0.1 / 7.2 / 5.1% | 0.4 / 21.8 / 10.9% |
| Z4 20-bit parity from 40, room 4x | 0% (abstained) | 0 / 0 / 0% | **100 / 0 / 100%** |
| Z6 mod 307, degree 3: wrong | (not run) | 0% | 0% |
| Z5 parity 14 | 100% | 100% | 100% |
| Z5 parity 20 from 1,000 | 100%, 3,000 rounds | **100%, 225-503 rounds** | 100%, 3,000 rounds (668 s) |
| Z5 parity 30 | 100% (585 s) | **0% (10-min cap)** | 100% (560 s) |
| Z5 8-digit sums | 100% (575 s) | **0% (10-min cap)** | 100% (746 s) |
| Z5 mod 97 at 30p | 100% (1 s) | 100% (324 s) | 100% (297 s) |
| Z5 mod 997 at 30p | 100% (65 s) | **0% (cap: 76-176 rounds)** | **0% (cap: 76-101 rounds)** |
| Z5 12-skill stream (seed 150) | 9 of 11 (37 min) | **11 of 11** (465 s) | **11 of 11** (937 s) |
| Z7 cap held / steps never feed the cells | - | yes / yes | yes / yes |
| Z7 under 10 min per run | - | no (par 30, digits, mod 997 hit the cap) | no (mod 997; par 20 and digits > 10 min with twins) |
| Z8 protected skill | bit for bit | **bit for bit**, 100% -> 100% | **bit for bit**, 100% -> 100% |

Every run gave 0% wrong answers, for both laws.

**What worked.**
- The 12-skill mixed stream: **11 of 11 with both laws**, against 9 of 11 for combination v2 + twins, and 5-8× faster (465 s
  against 37 min).
- **v2 solves 20-bit parity from only 40 strings within the normal room (2 of 3 seeds).** No law did this before; the facts
  decide it (Cor 4a). It works because a better reduction may now SWAP out a derived fact.
- v1 learns 20-bit parity in 225-503 rounds, against 3,000.
- Never a wrong answer. Protected skills stay bit for bit.

**What failed.**
- **Group tables are still not cracked** (mod 307 and 997 below the √p threshold: 0%; addition from 600: at most 22%).
  - v1 filed new table facts as steps; v2 fixed that, but still produced only 70-90 derived facts against the ~3,000 needed.
  - The bottleneck is the SEARCH: one partner per fact per round, chosen by overlap.
- **Harm, not predicted:** mod 997 at 30p broke for both laws (0%; the 10-minute cap allowed only 76-176 rounds). Deriving on
  30,000 facts plus their steps every 25 rounds is too slow. mod 97 at 30p slowed from 1 s to about 300 s.
- v1 also lost 30-bit parity and the 8-digit sums to the time cap.

**Next.**
- Derive only while learning stalls (no derivation once cells lock).
- A partner search that targets table facts directly: a step paired with an original sharing two of its symbols. That pairing
  is what Lemma 14 and Prop 16 show produces new table facts.

## 74. Why the derivation laws failed (experiment branch, 2026-10-12)

The user: "investigate why failed". Files: `derivation_investigation.py` (parts A-D), `derivation_diag_median.py`, and
`logs/derivation_why/`.

**1. Group tables: a measurement in MY v2 prompt cancelled the fix. It was not the law and not the search.**
- **A. What the law did** (mod 307, degree 12, seed 150, law v2, rounds 0-1,000):
  - in every round, 60-390 steps could have made a new table fact with one original;
  - but only **3 table facts** were ever derived, while **367-787 three-symbol facts sat in memory as STEPs**.
- **The cause.** REDUCED was defined as "no longer than the SHORTEST original". A mod-p table contains facts a + 0 = a, which
  reduce to the 1-symbol fact "θ_0 = 0" (mod 97: 56 one-symbol originals). So the shortest original is 1, and a new
  3-symbol table fact is never a reduction: it is filed as a step, which never feeds the cells.
- **B. The ceiling.** The 1,222 originals give 20,780 four-symbol steps. One generation gives **1,323** new table facts, and a
  second at least **7,132** more. About 1,848 are needed for degree 30. The route is ample.
- **C. Oracle.** Handed 1,842 extra true facts (degree 30), the real jar (structure law alone) is 99.9% right in 2 s.
- **Diagnostic** (dev seed 119, one jar, law v2 UNCHANGED, REDUCED measured against the TYPICAL original length, 3):

  | task | before | after |
  |---|---|---|
  | mod 307, degree 12 | 0% | **100% right, 0% wrong** (3,225 new table facts, 54 s) |
  | addition from 600 | 2.1% | **98.5% right, 0% wrong** (1,673 new facts, 20 s) |

  This is a dev diagnostic, not a test: fresh seeds and predictions come first.

**2. mod 997 at 30p failed on time alone.**
- **D. The cost.** A derivation round's cost grows with the facts searched: 4 s at 56k facts, 120 s at 150k (119k steps). A
  structure round costs 0.03 s.
- All 997 cells were locked by round 100. But one twin was cut by the 10-minute cap at round 76, before locking, and the
  twin guard needs both twins.
- **The deriving never stops.** Steps keep being made and dropped, so "added" is never 0 and consolidation runs to the round
  or time cap: mod 97 runs 1,402 rounds against 48 for combination v2.
- **The fix** (not built): derive only while some cell is unlocked; stop when all are locked.

**3. v1's 30-bit parity and 8-digit sums** hit the same 10-minute cap. v1 ran with 8 other processes on all threads; v2 ran
on one thread each and passed. Contention is the likely cause; it is not proven.

**So the gap between the ln p and √p thresholds CAN be closed by derivation.** On dev, law v2 does it once REDUCED compares
with the typical original length, and the time problem has a simple stopping rule. Both are body measurements and rules,
fixed in my prompt, not in the superoptimizer's law.

## 75. The jar as a training method that trains other machines (experiment branch, 2026-10-13)

**The user's framing:** "it is for machines training machines, not frontier but the future" and "the jar is not a filter,
it is a training method".

**Setup.**
- Files: `trainer_test.py`; predictions `PREDICTIONS_trainer.md` (c73b24e, before the run); `trainer_results_s16*.json`,
  `logs/trainer_s16*.log`. Fresh seeds 160-162.
- The jar learns from 1,000 of Qwen's answers (digit sums; Qwen is 66% right). It then trains a backprop student by answering
  fresh questions.

| student (backprop MLP) | right on held-out numbers |
|---|---|
| trained by Qwen directly, 1,000 / 2,000 answers | 15-19% / 25-26% |
| trained by the JAR, 1,000 / 5,000 questions | 24-29% / **72-79%** |
| trained on the truth, 1,000 / 5,000 (reference) | 35% / 99.6-99.9% |
| (the jar itself) | 69-78%, 0.1% wrong, the rest abstained |

**Findings.**
- A machine trained by a jar learns about 3× better than one trained by the noisy machine directly: 72-79% against 25%.
- 99.7-100% of the jar's teaching is right, and it can answer as many questions as asked.
- The student it trained even passes the jar itself, because the student answers the questions the jar abstained on.
- The limit: the jar-trained student is 21-28 points below a truth-trained one (P3 failed). The jar abstains on 22-31% of
  questions, and the student never sees what the jar never locked.
- P1, P2 and P4 pass; P3 fails.

## 76. The derivation law v2 with the corrected body: group tables cracked (experiment branch, 2026-10-18)

**The law is unchanged** (derivation2.c). Two body corrections from section 74:
- REDUCED is measured against the TYPICAL original length;
- deriving stops once every cell is locked.

Predictions `PREDICTIONS_derivation2c.md` (b8d68ce, before the run). FRESH seeds 170-172, twins, one thread per run.
Results: `derivation2c_results_*.json`, `stream_rel4c_results_s170.json`, `logs/derivation2c/`.

| test | before the correction (section 73) | **corrected, seeds 170 / 171 / 172** |
|---|---|---|
| Z1 mod 307 from degree 12 (1.3% of the table) | 0% | **99.4 / 98.6 / 95.5%**, 18-26 s |
| Z2 mod 997 from degree 15 (0.5%) | 0% | 0 / 0 / 0% |
| Z3 addition from 600 (6%) | 0.4-22% | **96.5 / 95.7 / 96.0%**, 41 s |
| Z4 20-bit parity from 40, room 4x | 100 / 0 / 100% | **100 / 0 / 100%**, 16-25 s |
| Z6 mod 307 from degree 3: wrong | 0% | 0% |
| Z5 parity 14 | 100%, 227 rounds | 100%, 77 rounds, 1 s |
| Z5 parity 20 from 1,000 | 100%, 3,000 rounds, 668 s | **100%, 402 rounds, 26 s** |
| Z5 parity 30 | 100%, 560 s | 100%, 166 s |
| Z5 8-digit sums | 100%, 746 s | 100%, 175 s |
| Z5 mod 97 at 30p | 100%, 297 s | 100%, 1 s |
| Z5 mod 997 at 30p | 0% (time cap) | **100%**, 417 s |
| Z5 12-skill stream (seed 170) | 11 of 11, 937 s | **11 of 11, 174 s** |
| Z8 protected skill | bit for bit | **bit for bit**, 100% -> 100% |

Every run gave 0% wrong answers.

**What this means.**
- On group tables the jar now learns between the two thresholds of section 71.
  - mod 307 from degree 12: the facts decide from about 6, and the move dynamics alone needs about 30. It gets 95-99%.
  - addition from 6%: 96%. Both with 0% wrong.
- Derivation turns the facts into new table facts until the cells cross their threshold (Lemma 14, Prop 16). This closes
  most of the ln p to √p gap left open in section 71.
- Everything else got faster, with no loss:
  - parity 20: 26 s against 668 s;
  - 8-digit sums: 175 s against 746 s;
  - the stream: 174 s against 937 s, and against 37 min for combination v2;
  - mod 997 at 30p now finishes (417 s).
- Six of eight criteria pass.
- **Failures:**
  - mod 997 from degree 15 (0.5% of the table) is limited by ROOM: derived facts plus steps hit 4x the originals with only
    about half the needed new facts;
  - that run took 14 min.
- **Next:** room scaled to the dynamics threshold (about 1.6 √p · p / 3 facts for a group table) rather than to the number
  of originals.

## 77. The memory jar for recall: memjar 0.2.0, RecallJar (2026-10-27)

The user's request: "a memory jar, a jar for exact recall, so it fits into another tool; the
frontier stays the ultimate jar". Built into the memory-jar product (separate private repo
https://github.com/devkancheti4-design/memjar, commit 372d393, version 0.2.0, recall jar v1), next
to the MemoryJar of section 31. It holds **the relate law** (section 14) and nothing from the
frontier (no structure, combination, derivation, lifetime or routing law, no training code).

- **The law:** law/relate.c verbatim; self-check CLEAN (recompiled with -Werror); the Python port
  equals the compiled C on all 256 bytes.
- **The jar:** every item (any JSON value) is a cell holding it exactly. A fact is one window: the
  key's cell, then the value's. Each cell has 8 link slots; at the end of each window the relate
  law picks each slot's act. STALE counts only the cell's own active windows (the "own fade" that
  gave section 14's 100%). Recall follows the key's strongest link; an unknown key, or one without
  a link, abstains.
- **The engine** evaluates the law only on cells that can act (active cells and cells with a stale,
  unprotected link); on all others every act is HOLD (relate.c R8, R8b).
  - Checked against neosss `relate_jar.Links` (torch, every slot of every cell): identical state
    after every window in 6 random cases (all six acts and PROTECT exercised).
  - The package test repeats this against a numpy full engine.
- **One choice of mine:** `protect(keys)` seals all 8 slots of a key, not only its linked ones.
  Sealing only the linked slot (as in section 14's T4) let a later contradiction FORM in an empty
  slot and outrank the sealed value (found by the package test).

Package tests (`tests/test_recall.py`, all pass, numpy only; the 0.1 MemoryJar tests still pass):

| check | result |
|---|---|
| 100,000 facts stored once each (10,000 distinct values) | **100% recalled exactly** |
| 10,000 keys never given; all 10,000 values asked as keys | **0 answers (all abstained)** |
| first 10,000 facts after 90,000 more | **cells bit for bit unchanged** |
| 1,000 chains a -> b -> c -> d, facts stored shuffled | 1 / 2 / 3 hops **100%**; 4th hop abstains |
| contradiction of a once-seen fact | replaced by one new showing (0.3 beats 0.21) |
| contradiction of a fact seen 5 times (STRONG) | kept; the new value needs 6 showings to win |
| sealed key, 100 contradictions | kept bit for bit |
| save, load, continue | identical state |
| cost (M4 Pro, one core) | ~100 us per put, ~10 us per get, 260 bytes per fact on disk |

**For other tools:** `python3 -m memjar put|get|chain|stats FILE ...`, where get's exit code 1
means abstain, and `python3 -m memjar serve FILE`, which takes JSON lines (put, get, recall, chain,
protect, stats, save).

**Limits:**
- exact keys only;
- links are directed (k -> v, not v -> k);
- at most 8 links per key; a contradicted key follows its strongest link (`recall()` shows them all).

Honest note: on plain key -> value a dictionary is also exact. What the jar adds is the law's
behaviour: abstaining, confirmed facts resisting one-off contradictions, use-it-or-lose-it fading,
sealing, chains, and the same substrate as the rest of the jar.

**Public release (user's request, same day):** the recall jar alone, outside the flagship jar.
- Repo: **PUBLIC** https://github.com/devkancheti4-design/memrecall, package `memrecall` 0.1.0 (= memjar 0.2.0's RecallJar).
- License: Apache-2.0 (the user's choice), with a NOTICE file.
- Contents: numpy only, with the same tests (8 pass), CLI and JSON-lines server; `pip install .` gives a `memrecall` command.
- law/relate.c is verbatim except for the user's choice "strip tool names": the lines naming the superoptimizer's files and their
  hashes are removed, and "THE SPHERE" is replaced by "THE SUPEROPTIMIZER". The self-check is CLEAN and the table is unchanged.
- Nothing else from the jar is in it (no other law, no flagship code).

## 78. The jar agent on ARC-AGI-3 (2026-10-28): built, measured locally, NOT submitted

The user's request: "full jar on ARC-AGI-3 (Kaggle ARC Prize 2026), submit a notebook, full potential jar tuned
for ARC". The user had joined before the entry deadline (Oct 26) and approved the downloads: the official
starter kit, arc-agi 0.9.9 and the 25 public games. After seeing the predicted score, the user decided: "its
not worth it, jar is more valuable than that ... record it dont submit". **Nothing was submitted.**

**The agent: THE JAR AGENT v1** (`arc3_jar/jar_agent_v1.py`; no model, no gradients).
- **Exact memory.** Every distinct screen is a cell. Every move tried is a fact (screen, move) -> screen, held
  in the recall jar (the relate law, memrecall). Nothing is forgotten across deaths, resets and levels, so the
  jar never repeats a tried move on the same screen.
- **Abstains from the known-useless.** A move that changed nothing is not repeated; a move that ended the game
  is never taken again.
- **Rules across levels.** It counts which kinds of moves worked (a direction, or a click on a colour) and
  tries those first on later screens and levels.
- **Chains.** It does a breadth-first search through remembered facts to the nearest screen with untried
  moves, preferring the highest level.
- **Clocks ignored.** A row or column that ticks along on small steps (3+ positions over 2+ steps) is a clock,
  and so is a pixel that changes on most steps. Both are left out of a screen's identity.
- **Wider when stuck.** Clicks go first to objects (connected regions), then to grids every 8, 4 and 2 pixels.
  After that it wanders among moves that did something.
- **Settings:** 15,000 moves per game, and a 7.5 h guard.

**Bugs found and fixed while building:**
- Step-counter bars made every screen look new.
- The first clock rule masked whole columns when the bar re-ticked after a reset.
- The 48-click cap cut off ft09's clickable tiles.
- Two RESETs in a row restart the whole game. This wiped levels locally; competition mode turns them into level
  resets.

**Local results** (25 public games, the official engine; score in leaderboard units, where 100 = human
efficiency on every level):

| version | moves per game | levels completed | games with a level | score |
|---|---|---|---|---|
| v1a (stops when exhausted) | 3,000 | 13 of 183 | 11 of 25 | 0.307 |
| v1b (widens and wanders) | 15,000 | 20 of 183 | 15 of 25 | 0.249 |

- v1b completed more levels but scored lower: each level scores (human moves / agent moves)^2, and its extra
  levels took thousands of moves.
- **The Kaggle path, rehearsed end to end:** the notebook's own run script, the framework's main.py and a
  local gateway in competition mode. It ran with no errors: vc33 2 levels and ls20 1 level, 15,000 moves each,
  about 135 moves per second.

**Context on Kaggle (2026-10-28):**
- the sample agents score random 0.18, Just Explore 0.19, Stochastic Goose 0.25;
- the top is 75.56, and many forks of the public Milestone-2 solutions are around 32-36;
- predicted score for the jar agent on the hidden games: 0.2-1.0, most likely about 0.4.

**Verdict.** The jar's memory does what it is meant to do here: it is exact, never forgets, and never repeats a
failed move. But ARC-AGI-3 rewards solving new games in about as many moves as a person, which needs priors the
jar does not have. The user judged that a leaderboard entry would misrepresent the jar, whose purpose is the
exact core of machines training machines. Files: `arc3_jar/` (agent, eval, notebook builder, rehearsal,
results). The starter kit and games are in `arc3/`, gitignored.

## 79. MMLU: the flagship jar + a frontier model (Sonnet 5.5 via Claude Code), full test (2026-11-12)

The user asked for "mmlu, our flagship model + a frontier": "the jar as brain understands and reteaches the frontier",
using their Claude Code account with Sonnet on the full test.
- **Files:** `mmlu/mmlu_jar.py`; predictions `PREDICTIONS_mmlu.md` (commit 950363d, before the run); results in
  `mmlu/results/` (`mmlu_results.json`, per-read answers, `calls.jsonl`).
- **Data:** cais/mmlu test, 14,042 questions in 57 subjects, downloaded with permission.

**Design:**
- Sonnet 5.5 answers every question twice. The second read shuffles question order and choice order.
- The flagship's concept law (`concept_jar.ConceptPool`, rho 0.86, no labels) forms concept cells from local bge-base
  embeddings and holds the agreed answers.
- Where the twins disagree, the jar re-teaches Sonnet with up to 5 agreed questions from the same cell.
- A fair control uses the identical prompt without examples.

| measure | result |
|---|---|
| single read (standard zero-shot MMLU) | 87.6% |
| twins agree | 90.2% of questions, 92.1% right |
| the jar's teaching, 384 re-taught questions: jar / fair control | 60.4% / 58.6%, **+1.8 points (95% CI -3.9 to +7.3)** |
| run-to-run noise (992 abstained questions, identical prompts) | 1.6 points |
| final accuracy: jar / fair control | 88.90% / 88.74% |
| cost | 1,015 calls on the user's Claude Code plan ($28.66 at list price) |

**Verdict.** The jar's re-teaching has **no measurable effect** on a frontier model's MMLU accuracy.
- What gains there are come from the frontier answering twice and a third time, not from the jar.
- The jar can only return the frontier's own agreed answers (8% of them wrong).
- Its concept cells were almost one per question, so it abstained on 72% of the disagreements.
- What the jar does offer is the honest choice: answering only where the twins agree gives 92.1% right at 90.2% coverage.

**A fault in my design, found at scoring:**
- The first control asked 40 questions per call against the JAR arm's 10. That made the JAR arm look +3.5 points
  better (CI +0.6 to +6.5).
- The fair control was added and run after the first score; its comparison is the one above.

Predictions: M1 FAIL (87.6 vs 88-93), M2 coverage FAIL and precision PASS, M3 PASS, M4 no measurable effect,
"not significant" right, M5 as stated.

## 50. File map

| path | what |
|---|---|
| README.md | running log with every result table |
| RESEARCH.md | this complete record |
| dotlaw/originals/ | the five laws, verbatim as written by the superoptimizer |
| dotlaw/*.c, *_table.txt | trimmed verified copies and their 256-act tables |
| sandbox_env.py, sandbox_test.py, PREDICTIONS_sandbox.md, sandbox_results_s*.json, run_sandbox_power.sh, sandbox_power_results.json, logs/sandbox_* (variant: variant_jar/sandbox_variant.py and its predictions, results, logs) | the Blind Sandbox Grid (section 42) |
| prompts/ultimate_law_prompt.md, dotlaw/originals/ultimate.c (+ ultimate_paste.txt), dotlaw/ultimate_table.txt, ultimate_law.py, ultimate_test.py, PREDICTIONS_ultimate.md, ultimate_results_*.json, logs/ultimate_*, run_ultimate_power.sh | THE ULTIMATE LAW (section 43) |
| prompts/ultimate_law_v2_prompt.md, dotlaw/originals/ultimate2.c, dotlaw/ultimate2_table.txt, ultimate_law.py (ultimate2_act), ultimate2_test.py, PREDICTIONS_ultimate2.md, ultimate2_results_*.json, logs/ultimate2_* | THE ULTIMATE LAW v2 (section 44) |
| drone_env.py, drone_test.py, PREDICTIONS_drone.md, drone_results_s*.json, logs/drone_s*.log | the drone wind tunnel (section 45) |
| living_jar.py, living_test.py, PREDICTIONS_living.md, living_results_*.json, logs/living_* | THE LIVING JAR: every cell carries all the laws (section 46) |
| full_jar.py, full_test.py, PREDICTIONS_full.md, full_results_*.json, logs/full_*; seed-2 baselines ultimate2_results_s2*.json, drone_results_s2.json, living_results_*_s2.json | THE FULL JAR (section 48) |
| full_jar_v2.py, PREDICTIONS_full2.md, full2_results_*.json, logs/full2_*; seed-3 baselines (full_results_*_s3, living_results_*_s3, ultimate2_results_s3*, drone_results_s3) | THE FULL JAR v2 (section 49) |
| variant_jar/ | the variant jar: the main jar + RELABEL and BIND laws (verbatim laws, ports, tests, prompts, predictions, results, logs; section 41) |
| tagnet.py, recursive_tag.py, core_tag.py, core_torch.py, live_tag.py, fluid_tag.py, hive_tag.py, progressive_tag.py | early tag-network learners |
| chase_game.py, io_chase.py, time_bench*.py, tipping.py, jar_lm.py, nested_jar.py, fewshot.py, small_real.py | jar as reservoir / learner |
| finetune.py, jar_law.py, jar_dir.py, jar_dir2.py | jar as fine-tuner with laws |
| recall_*.py, memory_jar.py, replicate.py, pool_results.py, analyze_failures.py | recall, memory law, replication |
| realistic.py, routed.py | realistic tests, routing law |
| race_models.py, summarize_scale.py, cost_bench.py, speed_retest.py, jar_fast.py, PREDICTIONS_scale.md | scale, rival-model and cost tests |
| scale/, race_models/ | their per-run results and saved jars |
| memory_module_test.py, PREDICTIONS_memory_module.md, memory_module_results.json | jar as a memory part for a writing system (section 12) |
| presentation/, post/ | presentation PDF and LinkedIn post with chart |
| concept_jar.py, concept_test.py, PREDICTIONS_concept.md, prompts/, concept_results.json | concept law, generalization step 1 (section 13) |
| relate_jar.py, relate_test.py, PREDICTIONS_relate.md, relate_results.json | relate law, generalization step 2 (section 14) |
| PREDICTIONS_derivation2c.md, derivation2c_results_*.json, stream_rel4c_results_s170.json, logs/derivation2c*/ | derivation law v2 with the corrected body (section 76) |
| trainer_test.py, PREDICTIONS_trainer.md, trainer_results_s16*.json, logs/trainer_s16*.log | the jar as a training method that trains other machines (section 75) |
| derivation_investigation.py, derivation_diag_median.py, logs/derivation_why/ | why the derivation laws failed (section 74) |
| prompts/derivation_law*_prompt.md, dotlaw/originals/derivation*.c, derivation_law.py, derivation_test.py, PREDICTIONS_derivation*.md, derivation*_results_*.json, stream_rel3/4_results_s150.json, logs/derivation*/ | the derivation law v1 and v2 (section 73) |
| prompts/derivation_law_prompt.md, chain_test.py, PREDICTIONS_chain.md, chain_results_s14*.json, logs/chain_s14*.log | machines teaching machines, a chain (section 72) |
| theory2/ (p1_*, p2_*, p3_*, p4_*, p5_* scripts and logs), lattice_tools.py | theory, part 2 (section 71) |
| THEORY.md, theory_checks.py, theory_checks.json, logs/theory_checks.log | theory, part 1 (section 70) |
| prompts/combination_law_v2_prompt.md, dotlaw/originals/combination2.c, combination_v2_test.py, stream_v2_run.py, PREDICTIONS_combination2.md, combination_v2_results_*.json, stream_v2_results_s120.json, logs/comb2_*.log | combination law v2 (section 69) |
| teacher_pool.py, teacher_pool.json, teaching_test.py, PREDICTIONS_teaching.md, teaching_results.json, teaching_dev.json, logs/teaching_*.log | machine teaching (section 68) |
| memjar_recall_vs_relate.py; ~/memjar (separate private repo memjar, 0.2.0): memjar/recall.py, memjar/relate_law.py, memjar/__main__.py, law/relate.c, tests/test_recall.py | the memory jar for recall, RecallJar (section 77); public copy: ~/memrecall, github.com/devkancheti4-design/memrecall |
| arc3_jar/: jar_agent_v1.py, jar_eval.py, build_jar_notebook.py, rehearse_kaggle.py, jar_submission.ipynb, jar_v1a_all.json, jar_v1b_all.json/.log, rehearsal_tail.log | the jar agent on ARC-AGI-3, not submitted (section 78) |
| mmlu/mmlu_jar.py, mmlu/results/ (mmlu_results.json, readA/B, thirdC/J/F, jar, calls.jsonl), PREDICTIONS_mmlu.md, data/mmlu (not in git) | MMLU with the jar + Sonnet 5.5 (section 79) |\n| rule_jar.py, rule_test.py, PREDICTIONS_rule.md, rule_results.json | rule law, generalization step 3 (section 15) |
| analogy_test.py, PREDICTIONS_analogy.md, analogy_results.json, data/ (not in git) | rule law on real word analogies (section 16) |
| merge_test.py, PREDICTIONS_merge.md, merge_results.json | merge law (section 17) |
| merge2_test.py, PREDICTIONS_merge2.md, merge2_results*.json | merge law v2 (section 18) |
| replay_test.py, PREDICTIONS_replay.md, replay_results.json | replay law (section 19) |
| feature_jar.py, feature_test.py, PREDICTIONS_feature.md, feature_results_*.json | feature law (section 20) |
| develop_jar.py, develop_test.py, develop_eval.py, PREDICTIONS_develop.md, develop_*.json | development law (section 21) |
| big_words_test.py, fashion_data.py, fashion_baselines.py, PREDICTIONS_big.md, big_*_results.json, fashion_baselines.json | big tests (section 22) |
| PREDICTIONS_tenure.md, develop_results_*_tenure_s*.json, logs/tenure_*.log | tenure law (section 23) |
| PREDICTIONS_tenure_fix.md, develop_results_*_fix.json, logs/fix_*.log | two measurement fixes (section 24) |
| variant_jar/: prompts/relabel_law_v2_prompt.md, laws/relabel2.c, relabel2_test.py, predictions/PREDICTIONS_relabel2.md, results/relabel2_results.json, logs/relabel2.log | relabel law v2, variant jar (section 38) |
| variant_jar/: prompts/relabel_law_prompt.md, prompts/bind_law_prompt.md, laws/relabel.c, laws/bind.c, variant_laws.py (was laws_extra.py), relabel_test.py, bind_test.py, predictions/PREDICTIONS_relabel_bind.md, results/relabel_results.json, results/bind_results_s*.json, logs/relabel.log, logs/bind_*.log | relabel and bind laws, variant jar (section 37) |
| variant_jar/: prompts/bind_law_v2_prompt.md, laws/bind2.c, bind2_test.py, predictions/PREDICTIONS_bind2.md, results/bind2_results_*.json, logs/bind2_*.log | bind law v2, variant jar (section 39) |
| logs/rerun_*.log, power_results_rerun.json, logs/power_*_rerun.txt (variant reruns in variant_jar/logs/rerun_*.log) | all four tests run again (section 40) |
| PREDICTIONS_jar_tests.md, seq_test.py, flip_test.py, fragment_test.py, power_test.c, run_power.sh, seq_results_s*.json, flip_results.json, fragment_results.json, logs/seq_s*.log, logs/flip.log, logs/fragment.log | the user's four tests (section 36) |
| PREDICTIONS_domains.md, domains_test.py, domains_results.json, logs/domains.log, PREDICTIONS_nolead.md, connect_test.py, logs/nolead.log | many domains; no lookahead (section 35, stopped early) |
| PREDICTIONS_lm_adapt.md, lm_adapt.py, lm_adapt_results.json, logs/lm_adapt.log | adapting a language model (section 33) |
| PREDICTIONS_distill.md, distill.py, distill_results.json, logs/distill.log | big model teaches, small student replaces it (section 34) |
| PREDICTIONS_cpu_bench.md, bench_cpu.py, bench_cpu_results.json, logs/bench_cpu.log | CPU benchmark (section 32) |
| PREDICTIONS_online_union.md, online_results_*_union.json, online_state_*.pt, logs/online_union_*.log | appended view and two-stage judging (section 30) |
| ff_continual.py, PREDICTIONS_ff_continual.md, ff_continual_*.json, logs/ff_continual_*.log | Forward-Forward forgetting test (section 29) |
| prompts/online_law_prompt.md, dotlaw/originals/online.c, online_jar.py, online_test.py, PREDICTIONS_online.md, online_results_*.json, logs/online_*.log | online law (section 28) |
| PREDICTIONS_hybrid.md, develop_results_*_fix_hybrid.json, logs/hybrid_*.log | hybrid (section 27) |
| prompts/reopen_law_prompt.md, dotlaw/originals/reopen*.c, PREDICTIONS_reopen.md, develop_results_*_fix_reopen.json, logs/reopen_*.log, logs/reopen_bug/ | reopen law (section 26) |
| PREDICTIONS_rivals2.md, finetune_v2.py, finetune_v2_mezo_wide.py, ff_test.py, finetune_v2*_results.json, ff_results_*.json, logs/ff_log_*.txt, logs/finetune_v2*_log.txt | MeZO rematch and Forward-Forward (section 25) |
| replicate*/, routed*/, realistic/, recall_long/ | per-seed results and saved jars (.pt) |
| logs/scratch/, logs/tasks/ | every run log and helper script from the session |
| logs/transcript/ | the full session transcript |
| artifacts/tag_jar.html | jar animation, published at https://claude.ai/artifact/Ja5gfqTWwptmft6yRd1qKG |
| progress.mp4 / .gif, tagnet_live.html | animations |
