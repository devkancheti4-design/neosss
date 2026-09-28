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
- Later skills under the routing law formed fewer cells (2 of 6 below 90%); fixed by the two fixes (section 10).

## 8. Open problems and next steps

1. Two fixes worked (9/9, section 10): make them default; replicate on fresh seeds; test 5+ skills until the pool runs out.
2. Flag-detector law: read the flag over several steps / by timing, to approach the P_dec ceiling.
3. Routing law v2: HELPS_NOW as individual relevance, formally.
4. Scale: 32 symbols, several items at once, 128+ players.
5. Fair comparisons: tuned LSTM, a small transformer and a state-space model at matched compute.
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

## 11. File map

| path | what |
|---|---|
| README.md | running log with every result table |
| RESEARCH.md | this complete record |
| dotlaw/originals/ | the five laws, verbatim as written by the superoptimizer |
| dotlaw/*.c, *_table.txt | trimmed verified copies and their 256-act tables |
| tagnet.py, recursive_tag.py, core_tag.py, core_torch.py, live_tag.py, fluid_tag.py, hive_tag.py, progressive_tag.py | early tag-network learners |
| chase_game.py, io_chase.py, time_bench*.py, tipping.py, jar_lm.py, nested_jar.py, fewshot.py, small_real.py | jar as reservoir / learner |
| finetune.py, jar_law.py, jar_dir.py, jar_dir2.py | jar as fine-tuner with laws |
| recall_*.py, memory_jar.py, replicate.py, pool_results.py, analyze_failures.py | recall, memory law, replication |
| realistic.py, routed.py | realistic tests, routing law |
| replicate*/, routed*/, realistic/, recall_long/ | per-seed results and saved jars (.pt) |
| logs/scratch/, logs/tasks/ | every run log and helper script from the session |
| logs/transcript/ | the full session transcript |
| artifacts/tag_jar.html | jar animation, published at https://claude.ai/artifact/Ja5gfqTWwptmft6yRd1qKG |
| progress.mp4 / .gif, tagnet_live.html | animations |
