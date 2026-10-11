# The jar: learning with exact laws, no gradients

The jar is a learning system made of cells (dots). Every cell follows a few small, exact
**laws**: each law reads 8 yes/no facts the cell measures about itself and returns one action
(learn, wait, lock, recruit, ...). The laws are written by the author's superoptimizer and
checked exhaustively over every possible input; no gradients are used anywhere. Every test
below had its predictions written and committed before it ran (`PREDICTIONS_*.md`), and every
failure is kept. The complete record, with every number: [RESEARCH.md](RESEARCH.md).
Branches: `master` = the earlier record (frozen), `experiment` = all newer work (this file).

## Results at a glance

### Against Hinton's Forward-Forward (2022)
Forward-Forward: 4 x 2,000 units, hard negatives, 60 epochs, settings picked on validation
(`ff_test.py`, `ff_continual.py`). It uses gradients inside each layer; the jar uses none.

| test | Forward-Forward | jar | winner |
|---|---|---|---|
| MNIST, 1 / 5 / 10 / 50 examples per class | 34.9 / 58.0 / 68.1 / 83.3% | **59.9 / 82.1 / 88.7 / 94.8%** | jar |
| Fashion-MNIST, 1 / 5 / 10 / 50 examples per class | 34.1 / 59.8 / 65.8 / 73.9% | **53.6 / 67.9 / 71.9 / 77.5%** | jar |
| MNIST, full data | 97.5% | **98.3%** | jar |
| Fashion-MNIST, full data | **88.0%** | 86.2-86.5% | Forward-Forward |
| CIFAR-10, full data | **50.0%** | 44.9-45.6% | Forward-Forward |
| old digits 0-4 after learning 5-9 | 99% -> 61-62% | **exactly unchanged (99.5-99.6%)** | jar |
| all ten digits, learned in two steps | 48-50% | **97.8-98.0%** | jar |
| old MNIST after learning Fashion | 96% -> 42-80% | **exactly unchanged (98.0-98.3%)** | jar |
| Fashion, learned after MNIST | 38-63% | **85.5-85.9%** | jar |
| MNIST + Fashion judged together | 49-55% | **91.8-92.1%** | jar |

The jar wins 8 of 10: every few-shot test, full MNIST, and every learn-in-steps test.
Forward-Forward wins the harder image sets when it trains on everything at once.

### Learning from few examples, and full data (patch features + concept cells)

| examples per class | 1 | 5 | 10 | 50 | full data |
|---|---|---|---|---|---|
| **jar, MNIST** | **59.9%** | **82.1%** | **88.7%** | **94.8%** | **98.3%** |
| backprop CNN, MNIST | 52.4% | 75.2% | 82.7% | 92.2% | - |
| **jar, Fashion-MNIST** | **53.6%** | **67.9%** | **71.9%** | 77.5% | **86.2-86.5%** |
| backprop CNN, Fashion-MNIST | 47.4% | 63.4% | 69.0% | **78.0%** | - |

CIFAR-10 (full data): jar 44.9-45.6%, backprop MLP 43.3%. Features are learned with no labels
and no gradients (feature + development laws); concept cells name them.

### Compute on a CPU (Apple M4 Pro, 8 threads; `bench_cpu.py`, MNIST)

| full data | jar | backprop MLP | backprop CNN | Forward-Forward |
|---|---|---|---|---|
| test accuracy | 98.19% | 97.99% | **98.77%** | 97.67% |
| training multiply-adds | **0.28 T** | 0.39 T | 0.55 T | 694.7 T |
| training time | 606 s | **8 s** | 36 s | 1,661 s |

With 10 examples per class the jar is the most accurate (88.9% vs CNN 82.8%, Forward-Forward 69.3%)
with 90x less labelled compute than the CNN. Its wall-clock is slow because the current code is
per-sample Python, not because it does more work; per image at inference it costs more than an MLP.

### Language models (Qwen2.5-0.5B, IMDB sentiment; `lm_adapt.py`, `distill.py`)
- Adapting the frozen model: the jar lost (81.4% full data, 66.7% with 16 per class) to a linear probe
  (90.4% / 78.3%) and to simply asking the model (87.1%); the likely cause is unscaled features.
- A big model teaching a laptop student (no human labels): a no-gradient student with NO neural network
  (ridge on words) keeps 97% of the big model's accuracy (84.4% vs 87.1%) with ~1/10,000 of its memory;
  the jar keeps 92% on GPT-2 features (79.7%) but only 72% on words (63.1%).

### The user's four tests (`seq_test.py`, `flip_test.py`, `fragment_test.py`, `power_test.c`)
All four were run a second time from scratch: every result reproduced exactly (RESEARCH section 40).

| test | result |
|---|---|
| 1. never-ending sequence (10 tasks, no replay) | **passed**: task 1 bit-for-bit identical after 10 tasks; all 20 classes 86.5% (a CNN trained in sequence: task 1 99.9% -> 55-57%, all classes 10%) |
| 2. logic flip (rule inverted mid-stream) | **failed**: the jar needed ~20,000 examples and never flipped back; an MLP adapted in 113 |
| 4. fragments (objects only seen in pieces) | **failed**: linked groups near chance (15%), worse than no links (52%) |
| 3. power cap | **passed**: learns on the fly at 5.2 W on one core, 3.3 micro-joules and 50 KB per learner; only ~4% less energy per step than a small backprop MLP (rerun: 6.4 W, 7.6% less) |

**The Blind Sandbox Grid (small; RESEARCH section 42).** One never-reset stream: maze, arm balance, noisy
arm, maze with reversed controls, the day never announced. The jar learned the maze from nothing
quickly and stayed under 10 W (6.0 W), but it was below Q-learning on the arm, never recovered from
reversed controls (0%), and did not reliably keep the maze (it has no reward law yet).

**THE ULTIMATE LAW (RESEARCH section 43).** A law to learn from outcomes, adapt fast and keep every
world (SWITCH, SHELVE, WAKE). Self-check CLEAN, but on the Blind Sandbox it failed K1-K6: reversed
controls 0%, the returning maze 0%, and the plain maze collapsed on 3 of 4 runs. Cause: episode-level
credit (a good cell is punished for a bad episode) and no way out when every episode fails.

**THE ULTIMATE LAW v2 (RESEARCH section 44).** It passes K2 and K5: proven maze knowledge survived the
arm days and the reversed maze bit for bit, and woke when the maze returned (97-99% at once, no
relearning); the learned maze was never disturbed afterwards. The arm reached Q-learning's level (84 vs
85, 44 vs 40). It still fails reversed controls (0%): shelved cells wake too early, so new cells never
form.

**The drone wind tunnel (RESEARCH section 45).** 12 continuous readings at 100 Hz; calm, crosswinds,
calm. No learner learned to fly (best ~2 of 10 s; a hand controller holds 10 s). Among the learners the
jar did best in calm air (Day 3: 224 / 192 steps vs DQN 96 / 126; Q-table below random at 95-110 because
its table never fills) and returned to its Day-1 level at once. Crosswinds: no learner beat random by much.

**THE LIVING JAR (RESEARCH section 46).** Every cell carries the concept, rule, relate and ultimate laws:
its own situation, its own rule for what its action does, its own links, its own proof. Before acting,
cells imagine where their action leads and the best-predicted one answers. It works as a society (most
drone answers came from imagined results) and keeps proven knowledge bit for bit even on continuous
readings. But it does not yet beat the single-law jar: equal on the maze, worse on the arm (38 / 31 vs
84 / 44) and in the drone (174 / 172 vs 213 / 178), and 5-8x slower.

**THE FULL JAR (RESEARCH section 48).** Jar laws at jar level (memory holds the world, routing keeps each
world's cells, dot + direction search a controller in imagination), cell laws in the cells. For the
first time a jar learned the reversed controls (94% on the development seed, 100% on fresh seed 2) and
then recalled the plain maze (seed 0). But it is unreliable: its world identity follows its own path, so
spurious worlds open (seed 2 never learned the Day-1 maze; seed 1 never learned the reversed maze). It
is no better on the arm or the drone, and 10x slower.

**THE FULL JAR v2 (RESEARCH section 49).** World identity fixed: a world is what its cells' rules explain,
not where the jar's path goes. On clean seeds it learned the reversed controls (70 / 100 / 100%; every
jar without the jar laws 0%) and recalled the plain maze afterwards (97 / 67 / 95%), with proven Day-1
knowledge bit for bit unchanged: the first jar to pass both on most seeds. Drone as good as the best jars.
Q-learning still does all maze days perfectly and the arm better; one control seed was unstable;
slowest jar (0.6-0.7 ms per step).

**The variant jar (kept separate, `variant_jar/`).** The same jar plus two extra laws, RELABEL (Test 2)
and BIND (Test 4). It is another jar, not a change to this one; see `variant_jar/README.md`.

| test | variant jar result |
|---|---|
| 2. logic flip | RELABEL v1: flips in 687 examples and back in 931 (faster than logistic regression, 6x slower than the MLP), but too jumpy under noisy labels. RELABEL v2: calm under noisy labels (92.6% vs 92.7%) but slower flips (1,241 / 3,006) |
| 4. fragments | BIND v1: 10% (chance let through, control 9.6% bound). BIND v2: chance no longer binds (control 0.35%), completion 45%, but shared parts still fuse the groups (10%) |

### Learning new data without forgetting
- **Hybrid** (cells relearn freely while developing; a cell freezes the moment anything reads it):
  best accuracy AND exact stability on 6 of 6 runs; after 5 more passes of learning, every read
  cell is bit for bit unchanged and accuracy is exactly the same (e.g. Fashion 86.19% -> 86.19%).
- **Online law** (new data gets new cells from free slots; read cells stay frozen): in every run,
  old knowledge stayed EXACTLY unchanged (digits 0-4 at 99.47 / 99.59% after learning 5-9; MNIST at
  98.27 / 97.96% after learning Fashion). With a two-stage judge (old or new task first, in the view
  every concept shares), all ten digits learned in two steps score 97.8-98.0%, against 98.0-98.3% for
  a jar trained on all ten at once.

### Fine-tuning a pretrained network (vs MeZO and backprop)
Network pretrained on digits 0-4, adapted to 5-9; 30,000-run budget; 3 seeds (`finetune_v2.py`).

| | answer layer | last two layers | budget used |
|---|---|---|---|
| **jar (concept law)** | **89.9%** | **95.9%** | 1-2% |
| MeZO (fully tuned) | 89.7% | 93.3% | 100% |
| backprop | 94.2% | 98.4% | 100% |

Tie with MeZO on the answer layer, a win on every seed for the last two layers, at 1-2% of the
compute; backprop is still best.

### Memory
- **Memory law:** held a symbol perfectly for 1,000 steps on 30 of 30 fresh seeds; 12 of 12 at 32
  symbols and 128 players.
- **Routing law:** exactly zero forgetting across skills learned in sequence (9 of 9 skills at 100%
  with the two fixes).
- **Rivals:** learns at delay 100 and holds at 1,000 with no gradients; a transformer trained at 100
  fails at 1,000 (2-15%), a Mamba-style model is unreliable (52-100%).
- **Speed:** 45.8 ms per 1,000-step episode, the fastest of the models that solve delay 1,000
  (cached transformer 124.6 ms), but 3-6x slower than an LSTM or reservoir, which fail it; training
  is slower than a transformer's (612 s vs 80-120 s).
- **As the memory part of a writing system:** stores 1 of 50,000 word embeddings exactly and holds
  it 1,000 steps unchanged; cannot do key -> value lookup on its own (31.8%).

### Concepts, relations and rules
- **Concept law:** MNIST with 10 examples per digit on raw pixels 75.5% (earlier jar 35.9%; backprop
  MLP 76.6%); full MNIST 95.8% with 2,000 cells.
- **Relate law:** key -> value 100%, chains 100%, partial cue 85.1% (nearest-neighbour 89.6%).
- **Rule law:** synthetic rules 100%, 0% wrong even under heavy noise (it abstains instead).
- **Word analogies** (GloVe): Google set 65.4% right / 19.8% wrong vs the classic 3CosAdd 65.9% /
  34.1%; careful mode 31.0% / 1.3%. Fresh splits: BATS 29.5% vs 26.3%, MSR 68.2% vs 59.3%.
- **Replay law:** fresh synthetic worlds at 75% noise 84.3% right, 0% wrong; fresh real analogy split
  68.8% right / 29.4% wrong vs 3CosAdd 61.7% / 38.3%.

### What did not work (kept on purpose)
- Forward-Forward beats the jar on full-data Fashion and CIFAR-10; backprop beats it at fine-tuning.
- The development's critical period never fully closes (54-73% of cells lock) and a second feature
  layer has not added accuracy.
- Tenure law: churn gone but accuracy fell; reopen law: did not bring it back (the hybrid did).
- Online law: new cells add little (at most about +0.5 points), because frozen features already
  transfer well; on old data it is nearly, but not exactly, quiet.
- Merge laws: either false merges or no gain; careful mode's "2% wrong" did not hold on fresh data
  (3-5%).
- As a standalone learner on static data the early jar never beat backprop; the jar language model
  is 14 points behind an LSTM.
- The laws run as task pipelines; they are not yet packaged as one jar object.

### The laws (all in `dotlaw/originals/`, each passes its own exhaustive self-check)
dot, direction (v1, v2), memory, routing, concept, relate, rule, merge (v1, v2), replay, feature,
development, tenure, reopen, online. The prompts that specified them are in `prompts/`.

---

# Detailed log (chronological)

# Tag network

A learning prototype where the weights are players moving on a ground (the data
space) instead of fixed numbers. An input joins as a player and goes on a
journey: it keeps with the group it's playing with and matches how it sees them
move, while they play along with it. The answer comes from everyone it played
with along the whole journey. Training is an endless loop of rounds; players
move toward inputs they helped, away from ones they misled, and take on the
labels of the inputs they played with. No backpropagation.

```bash
python3 experiments.py   # benchmark vs a backprop MLP and kNN, 3 seeds
python3 visualize.py     # writes tagnet_live.html, an animated replay of training
```

Needs numpy and scikit-learn.

## Results (test accuracy, mean of 3 seeds)

| dataset | tag network | players frozen | endpoint only | MLP (backprop) | kNN |
|---|---|---|---|---|---|
| moons | 95.6% | 95.0% | 95.8% | 97.4% | 96.9% |
| circles | 98.3% | 95.6% | 98.2% | 99.4% | 98.9% |
| spirals | 99.3% | 98.3% | 99.3% | 97.0% | 99.9% |
| digits (64-D) | 96.8% | 89.5% | 81.0%* | 97.2% | 97.3% |

\*endpoint-only measured with carry-over on.

What held up:
- Moving players beat frozen ones everywhere (digits +7).
- Reading the whole journey, not just the endpoint, matters in high dimensions.
- Playing along helps a little on digits (+0.6).

What didn't:
- Aiming at where players will be, given their exact velocities, didn't help.
- Players that wander at random wreck accuracy.
- Learned "suggested moves" had no effect, and strong ones blew up.
- Carrying the play over into momentum (`carry`) makes players clump; it's off by default.

The learning rule is close to learning vector quantization and RBF networks;
what's different is the moving players, the journeys, and the endless loop.

# Recursive tag (`recursive_tag.py`)

A normal neural network takes the input and gives the answer, but its weights
are tag players. Whoever is "it" changes its value, keeps the move if the
network got better or turns back if not, then passes the tag to a weight it's
connected to. The endless passing settles the weights. No backprop.

Each player thinks with a brain: a tiny neural network that decides how big a
move to make and whom to pass the tag to. The brain's own weights are players in
the same game, played with the same brain. Each recursion level, the brain
replays the game on itself.

```bash
python3 recursive_experiments.py   # grows 3 brain levels (~4 min), then tests on held-out networks
```

Brains were grown on moons, circles and xor, then tested on fresh networks,
including spirals, which the brain never saw. Each test ran 5000 tag passes;
test accuracy is the mean of 3 seeds.

| dataset | brain level 0 | level 1 | level 2 | random passing | backprop, 500 steps |
|---|---|---|---|---|---|
| moons | 95.7% | 95.4% | 95.6% | 95.7% | 95.7% |
| circles | 99.3% | 99.3% | 99.1% | 98.9% | 99.3% |
| xor | 96.9% | 96.3% | 96.9% | 96.7% | 96.9% |
| spirals | 85.0% | 89.8% | 89.1% | 85.0% | 97.4% |

- The grown brains lower the training loss on every dataset. On test accuracy
  that shows up only on spirals (+4-5 points).
- What the brain learned: re-energize stuck players, hold back players already
  making big moves, and pass the tag to players making progress.
- Recursion improved the brain for two levels, then stalled at level 3.
- Hand-written "logical" passing (level 0) did no better than random passing;
  only the learned logic helped.
- Backprop is still better on the hard task (spirals) and needs less compute.

# Reader + core (`core_tag.py`)

A fixed neural network only reads the input. The core is in control: players
stand on the ground the reader lays out, and the tag passes between them by
their own logic (toward players the input involves and teammates who agree).
The answer is where the tag keeps ending up. The core learns by its own rules,
with no backprop and no controlling network, in one game that never restarts on
never-repeating data.

```bash
python3 core_experiments.py   # about 1 minute per stream
```

| stream | reader + core | no passing | backprop |
|---|---|---|---|
| spirals, steady (whole run / end) | 99.9% / 99.9% | 99.8% / 99.8% | 95.0% / 99.6% (64 hidden) |
| moons, rotating | 96.4% / 95.8% | 96.5% / 96.1% | 96.6% / 96.4% |
| xor, rotating | 97.1% / 97.3% | 97.2% / 97.3% | 97.3% / 97.5% |
| digits (test) | 96.7% | 96.5% | 97.2% |

- It matches backprop everywhere to within about half a point, and learns
  faster: on spirals it's near-perfect from early in the run.
- It keeps up with data that keeps rotating as well as backprop does.
- The tag passing itself adds nothing measurable yet: turning it off changes
  accuracy by 0.3 points or less.

# Real benchmarks (`bench_real.py`, GPU via `core_torch.py`)

Every method used the same splits. Settings were picked on a 5k validation
slice of the training set; the test set was used once. 5 epochs, 1 seed.

| test accuracy | reader + core | no passing | same fixed reader + backprop last layer | backprop MLP (2048 hidden) | kNN (k=3) |
|---|---|---|---|---|---|
| MNIST | 96.4% | 96.4% | 94.9% | 97.9% | 97.0% |
| CIFAR-10 | 32.5% | 30.8% | 43.8% | 43.3% | 32.9% |

The core has about 8M learned numbers (4000 players × 2048 + values) against
about 1.6M for the MNIST MLP. `animate.py` renders `progress.mp4`/`progress.gif`
from `results.json` and `curves_mnist.json` (written by `record_curves.py`).

# Chaotic signal prediction (`time_bench.py`, game in `chase_game.py`)

The signal streams in one step at a time; nothing resets. Score is normalized
test error (RMSE / std), lower is better. Settings picked on validation, 1 seed.

| model | Mackey-Glass 1 ahead | Mackey-Glass 20 ahead | Lorenz 1 ahead | Lorenz 10 ahead |
|---|---|---|---|---|
| standard reservoir (echo state network) | **0.0001** | **0.0001** | **0.0000** | 0.0046 |
| chase: everyone hunts one free (positions) | 0.0002 | 0.0022 | 0.0004 | 0.0811 |
| chase: everyone hunts one free (energy only) | 0.0005 | 0.0151 | 0.0011 | 0.1060 |
| LSTM, backprop through time | 0.0056 | 0.0061 | 0.0024 | **0.0044** |
| linear, last 20 values | 0.0009 | 0.5212 | 0.0004 | 0.3190 |
| game, chase switched off (energy) | 0.0132 | 0.0359 | 0.0262 | 0.1234 |
| chase: one hunter (energy) | 0.0648 | 0.2243 | 0.1089 | 0.4933 |

Everyone-hunts-one-free beats the LSTM on 3 of 4 tasks and the chase itself
matters (15–60× better than the same game with the chase off). The standard
reservoir is best on 3 of 4; the LSTM wins the hardest task. The LSTM had a
fixed training budget and may be under-tuned.

# Language model with the jar at its core (`jar_lm.py`, `nested_jar.py`)

Character-level, real text (20 Newsgroups): 300k characters to train, 30k
validation, 60k test. Each character shakes the jar; the jar never resets; a
closed-form linear readout predicts the next character. 1 seed.

| model | next-character accuracy | bits per character |
|---|---|---|
| LSTM, backprop through time | **48.5%** | **2.62** |
| standard reservoir, same readout | 35.8% | 3.88 |
| jar core | 34.2% | 3.97 |
| two jars stacked | 33.8% | 3.98 |
| jar, chase switched off | 33.6% | 3.99 |
| jar inside every dot (default link) | 31.5% | 4.12 |
| jar inside every dot (stronger link) | 29.9% | 4.20 |
| current character only (no memory) | 24.0% | 4.54 |

The jar carries memory of earlier text (+10 points over the current character
alone), but the LSTM is 14 points ahead. Bits per character for the readout
models come from softmax-calibrated linear scores, so they are rougher than the
LSTM's exact figure; accuracy is the fairer comparison.

# Learning from very few examples (`fewshot.py`)

MNIST, k labelled examples per digit, scored on the full 10,000-image test set.
Settings picked on practice draws; mean ± spread over 10 fresh draws.

| model | k = 1 | k = 5 | k = 10 | k = 50 |
|---|---|---|---|---|
| backprop conv network | **52.4%** | **75.2%** | **82.7%** | **92.2%** |
| random features, same readout | 48.1% | 69.6% | 76.1% | 88.0% |
| backprop neural network | 47.7% | 69.1% | 76.6% | 87.7% |
| linear on pixels | 47.3% | 65.6% | 72.2% | 80.3% |
| nearest neighbour (pixels) | 45.2% | 64.3% | 72.7% | 85.5% |
| jar, energy + positions output | 15.7% | 28.2% | 35.9% | 52.9% |
| jar, energy output | 16.6% | 25.7% | 31.4% | 40.8% |

The jar learns least from few examples of every model tested.

# Tipping-point test (`tipping.py`)

Sweep of chase strength (everyone hunts one free player), 3 seeds, fixed shake
strength (push 0.05, 3 ticks per step). Memory capacity is out of 40.

| chase strength | spread | flicker | catches/step | memory (positions) | MG 20 err (positions) | Lorenz 10 err (positions) |
|---|---|---|---|---|---|---|
| 0.000 | 0.793 | 0.0294 | 0.000 | 4.92 | 0.0170 | 0.0238 |
| 0.005 | 0.758 | 0.0311 | 0.009 | 5.43 | 0.0087 | **0.0183** |
| 0.020 (tipping point) | 0.630 | **0.0333** | 0.764 | **5.93** | 0.0574 | 0.0481 |
| 0.040 (old default) | 0.457 | 0.0293 | 1.403 | 4.66 | 0.1957 | 0.1665 |
| 0.120 | 0.122 | 0.0087 | 1.443 | 1.77 | 0.2212 | 0.2757 |

Memory peaks at the tipping point, as swarm-computing research predicts, but
stays small. Prediction is best with a light chase, just below the tipping
point: 9x better on Lorenz 10 ahead than the old default, still behind the
tuned LSTM (0.0031).

# The jar as a fine-tuner (`finetune.py`)

A network pretrained with backprop on MNIST digits 0-4 is fine-tuned to digits
5-9 (fresh answer layer). Budget in network runs on a batch of 256; backprop's
backward pass counts as two extra runs. Settings picked on validation, 3 seeds.

| test accuracy after 30,000 runs | answer layer only (645 weights) | last two layers (33,541 weights) |
|---|---|---|
| backprop fine-tuning | **94.3%** | **98.3%** |
| closed-form answer layer (reference) | 92.3% | – |
| MeZO-style forward-only | 88.3% | 93.5% |
| jar as optimizer | 84.8% | 89.6% |

The jar fine-tunes without gradients (from chance, 20%, to 85-90%), but trails
the standard forward-only method by about 4 points and backprop by about 9.
It is slowest early: each of its steps costs 16 runs (one per player).

## With the dot law (`jar_law.py`, law in `dotlaw/dot.c`)

Every hunter's act (promote / chase / drift / restart) decided by the dot law from
eight measured bits. Same task, budget, seeds and validation-based settings.

| test accuracy after 30,000 runs | answer layer only | last two layers |
|---|---|---|
| backprop fine-tuning | **94.3%** | **98.3%** |
| MeZO-style forward-only | 88.3% | 93.5% |
| plain jar | 84.8% | 89.6% |
| jar with the dot law | 84.7% | 88.2% |

The law changes when a hunter chases, coasts or restarts (hunters drifted
36-40% of the time; restarts almost never fired), but not which direction
anyone moves, and accuracy stays at the plain jar's level.

## With the dot law and the direction law v1 (`jar_dir.py`, law in `dotlaw/direction.c`)

| test accuracy after 30,000 runs | answer layer only | last two layers |
|---|---|---|
| backprop fine-tuning | **94.3%** | **98.3%** |
| MeZO-style forward-only | 88.3% | 93.5% |
| plain jar | 84.8% | 89.6% |
| jar + dot law | 84.7% | 88.2% |
| jar + dot law + direction law v1 | 82.1% | 84.8% |

Lanes taken on real steps: explore ~53%, contrast 24-29%, paired ~9%, chase 4-6%,
repeat 4-7%, winner under 1%. Being near the free dot (the normal state) sent most
dots exploring with shrinking steps, and the informative lanes rarely fired.

## With the dot law and the direction law v2 (`jar_dir2.py`, law in `dotlaw/direction_v2.c`)

| test accuracy after 30,000 runs | answer layer only | last two layers |
|---|---|---|
| backprop fine-tuning | **94.3%** | **98.3%** |
| MeZO-style forward-only | 88.3% | 93.5% |
| jar + dot law + direction v2 | 85.9% | 91.1% |
| plain jar | 84.8% | 89.6% |
| jar + dot law | 84.7% | 88.2% |
| jar + dot law + direction v1 | 82.1% | 84.8% |

v2 is the best jar so far (tier 1 met) but still below MeZO (tier 2 not met).
Real lane shares vs the law's predictions: paired 59.8% (predicted 44.9%), explore
17.3% (3.7%), chase 13.0% (5.4%), winner 6.1% (5.6%), repeat 3.9% (35.8%),
contrast 0.0% (4.6%). Steps: shrink 87% (predicted 50%), grow 13% (23%), hold 0.1%
(28%). STALE fired far more often than predicted, which drove both the explore
share and the shrinking.

# Long-delay recall (`recall_test.py`, `recall_trained.py`)

One of 8 symbols, then D steps of noise, then a recall flag (chance 12.5%).
Continuous streams, never reset; readout fit on 2,000 episodes, settings picked on
500, scored on 500. "Told the goal": the jar's per-player bowl, friction, input
strength and chase were tuned by the jar optimizer with both laws, with success =
correct recall (no gradients). 1 seed.

| delay (steps) | 5 | 20 | 100 | 500 | 1,000 |
|---|---|---|---|---|---|
| standard reservoir | 100% | 100% | **100%** | 14.0% | 12.2% |
| LSTM, backprop through time | 100% | 100% | 15.0% | 12.2% | – |
| jar told the goal (64 players) | 100% | 88.6% | 16.2% | – | – |
| same jar, not told (64 players) | 99.0% | 13.4% | 11.2% | – | – |
| jar, not told (300 players, earlier race) | 100% | 46.2% | 12.4% | 13.2% | – |

Telling the jar the goal took it from chance to 88.6% at 20 steps, but at 100 steps
it stays at chance, like the LSTM; only the reservoir holds there. No model tested
keeps recall flat out to 500 steps.

## Players allowed to opt out (`recall_optout.py`)

Two more per-player settings the laws can tune: a noise gate (0 = ignores the noise)
and "in the game" (below one half: neither chases nor can be caught). Everything
else unchanged. 1 seed.

| delay (steps) | 20 | 100 |
|---|---|---|
| standard reservoir | 100% | 100% |
| **opt-out jar told the goal** | **100%** | **100%** |
| jar told the goal, no opt-out | 88.6% | 16.2% |
| LSTM, backprop through time (untuned) | 100% | 15.0% |
| same opt-out jar, untrained | 22.4% | 15.2% |

What the laws built at delay 100: 25 of 64 players left the chase, 25 ignore the
noise, 6 did both; median friction went to 1.000 with a bowl pull of 0.074, so many
players became undamped oscillators in the bowl rather than resting memory cells.

# Replication study, protocol v1 (`replicate.py`)

10 independent seeds (each seed sets the jar layout, input network, optimizer, practice
and test episodes), identical settings: train at delay 100, 60 rounds, step 3.0.
Success fixed in advance: test recall >= 90% at delay 100.

- success: **6/10** (95% CI 31%-83%)
- recall at 100 / 500 / 1,000: mean 89.6% / 84.7% / 82.4% (min 45.4%, max 100%)
- controls (shuffled answers / symbol hidden / untrained): 12.0% / 12.6% / 11.9% (chance 12.5%)

Every trained jar is far above chance and every control is at chance, so the memory is
real, but the laws find it reliably only 6 times in 10 with this protocol.

## Why seeds failed under protocol v1 (`analyze_failures.py`)

Two failure modes, found by comparing the 10 saved jars:
- old memories not cleared (seeds 2, 5, partly 3): 35-37% of wrong answers were the
  previous episode's symbol (14% if unrelated); every failed seed had a weaker bowl pull on
  its memory cells (0.025-0.029 vs >= 0.032 on every success);
- no stable memory (seed 7): no player carried the symbol on its own, and its cells
  drifted about twice as much as any other seed's.
The number of memory cells did not separate success from failure.

## Protocol v2: grow the delay (40 rounds at 20, then 40 at 100)

Pilot on the four failed seeds: 4/4 pass (seed 7: 45.4% -> 99.4%; 3: 81.0 -> 97.4;
5: 85.0 -> 100.0; 2: 87.6 -> 92.6), recall at 1,000 steps 88-100%, controls at chance,
about 28 min per seed instead of 83. Confirmation on fresh seeds 11-20 is below.

## Protocol v2 on fresh seeds 11-20 (no memory law)

7/10 pass (95% CI 40%-89%); mean recall 92.3% / 83.5% / 80.8% at 100 / 500 / 1,000;
controls at chance. Same two failure modes as before (seed 15: old memories not
cleared, weakest bowl pull; seed 11: no stable memory).

# The memory law (`memory_jar.py`, law in `dotlaw/memory.c`)

A per-dot law running inside the jar: memory cells CLEAR on a new "remember" flag,
TAKE the symbol, then HOLD; every other dot follows normal physics. The body keeps
the symbol's input for 4 steps (the law's stated precondition). The optimizer and both
other laws still decide which players become memory cells.

Confirmation on 10 fresh seeds (21-30), protocol v2, settings fixed in advance:

- success (recall >= 90% at delay 100): **10/10** (95% CI 72%-100%)
- recall at 100 / 500 / 1,000: mean **100.0% / 99.9% / 100.0%** (lowest seed 99.4%)
- controls (shuffled answers / symbol hidden / untrained): 12.8% / 12.8% / 12.8% (chance 12.5%)
- memory cells per jar: 15-23

What this shows and what it does not: the memory law supplies the clear/take/hold
mechanism by design, so this measures how reliably the laws produce a working
memory jar, not whether memory emerges with no mechanism. Every seed did.

## Final replication: 30 fresh seeds (21-50), memory law, protocol v2

Settings fixed in advance, identical for every seed; each seed sets the jar layout,
input network, optimizer, practice and test episodes.

- success (recall >= 90% at delay 100): **30/30** (95% CI 89%-100%)
- recall at 100 / 500 / 1,000: mean **100.0% / 99.9% / 100.0%** (lowest single score 99.4%)
- controls (shuffled / symbol hidden / untrained): 12.4% / 12.7% / 12.5% (chance 12.5%)
- memory cells per jar: 11-25 (mean 17.2)

`python3 pool_results.py replicate_mem 21 50` reproduces this summary from the saved
per-seed files; every trained jar is saved as replicate_mem/jar_seed*.pt.

# Realistic small-scale tests (`realistic.py`), with predictions made first

Delay 50. Memory jar = jar + dot law + direction law v2 + memory law, protocol v2.

## Noise mixed into every line (symbols and flags), recall accuracy

| noise | 0.0 | 0.1 | 0.3 | 0.6 |
|---|---|---|---|---|
| best any system can do (theory) | 100% | 100% | 95.2% | 60.8% |
| memory jar, predicted | 100% | 100% | 19.3% | 12.5% |
| **memory jar, measured (2 seeds)** | **100%** | **100%** | **16.3%** | **12.2%** |
| jar without memory law (1 seed) | 100% | 18.0% | 16.6% | 9.2% |
| reservoir (2 seeds) | 100% | 100% | 18.7% | 12.7% |
| LSTM, backprop, untuned (2 seeds) | 12.4% | 54.1% | 12.3% | 12.2% |

The failure is false "remember" flags: with a flag threshold of 0.5 the memory law keeps
>= 90% of memories only if noise <= 0.174 (delay 50), 0.162 (100), 0.135 (1,000).
Holding itself is immune to noise; flag detection is the weak point.

## Catastrophic forgetting: skill A (lines 0-7), then skill B (lines 8-15), 3 seeds

| | A after A | A after B (A's old readout) | B after B | A after B, readout refit |
|---|---|---|---|---|
| **memory jar** | 100% | **13.0%** | 100% | **100%** |
| LSTM, backprop, untuned | 41.9% | 9.1% | 39.5% | 41.1% |
| reservoir (body never trains) | 100% | 100% | 100% | 100% |

As predicted: the jar forgets completely with A's old readout (its shared per-player
settings changed), but skill A is fully recoverable with a refitted readout.

# The routing law: learning skills in sequence (`routed.py`, law in `dotlaw/routing.c`)

Skills A (lines 0-7) -> B (8-15) -> C (16-23), delay 50, memory jar with all laws, protocol v2
per skill, 3 fresh seeds (61-63). The optimizer may move only free players; each skill's
readout reads only its owned players. HELPS_NOW is measured as individual relevance (a
player alone decodes the skill above chance + 3 SE): the law's "drop it and see" measure
claimed nothing, because many memory cells hold the same symbol (pilot: 17 cells, 0 claims).

| seed | A after A | B after B | C after C | A after B / after C (original readout) | B after C (original readout) | claimed A/B/C | owned |
|---|---|---|---|---|---|---|---|
| 61 | 100% | 100% | 100% | 100% / 100% | 100% | 20 / 6 / 4 | 30/64 |
| 62 | 100% | 73.8% | 100% | 100% / 100% | 73.8% | 16 / 8 / 3 | 27/64 |
| 63 | 100% | 100% | 62.0% | 100% / 100% | 100% | 14 / 5 / 6 | 25/64 |

Zero forgetting: every one of the 9 re-tests of an old skill with its original readout
returned exactly the accuracy that skill had when it was learned (without the law, A fell
100% -> 13%). Alarms: 0. Weak point: later skills form fewer memory cells (A 14-20, B 5-8,
C 3-6), so 2 of 6 later skills stayed below 90%. The pool did not run out (25-30 of 64 owned).

## Two fixes for learning new skills (`FIXES=1 OUT=routed_fixes python3 routed.py 3 61 62 63`)

Fix 1: unowned players reset to fresh settings before each new skill. Fix 2: the optimizer
searches only free players' settings. Same seeds 61-63 as above.

| seed | A | B | C | old skills after C (original readouts) | claimed A/B/C | owned |
|---|---|---|---|---|---|---|
| 61 | 100% | 100% | 100% | A 100%, B 100% | 20 / 10 / 10 | 40/64 |
| 62 | 100% | **100%** (was 73.8%) | 100% | A 100%, B 100% | 16 / 13 / 12 | 41/64 |
| 63 | 100% | 100% | **100%** (was 62.0%) | A 100%, B 100% | 14 / 19 / 9 | 42/64 |

All 9 skills reached 100% (7/9 without the fixes), with zero forgetting and 0 alarms. Later
skills claim about twice as many memory cells, so the pool fills faster (40-42 of 64 after
three skills, was 25-30). 3 seeds; not yet replicated on fresh seeds.

# Scale, rival models and cost, small scale (`replicate.py`, `race_models.py`, predictions in `PREDICTIONS_scale.md`)

Predictions were written and committed before any run. Memory jar = all four laws, protocol v2,
fresh seeds 71-73; success fixed in advance: recall >= 90% at delay 100.

## More symbols and more players (`SYMBOLS=.. PLAYERS=.. PROTOCOL=v2 JAR=memory python3 replicate.py ...`)

| symbols | players | success | recall 100 / 500 / 1,000 (mean) | controls (chance) | memory cells | training CPU-min per seed |
|---|---|---|---|---|---|---|
| 8 | 64 (earlier, 30 seeds) | 30/30 | 100.0 / 99.9 / 100.0% | 12.5% | 11-25 | ~28 |
| 16 | 64 | **3/3** | 100.0 / 99.9 / 100.0% | 6.1-6.4% (6.3%) | 17-22 | 27 |
| 32 | 64 | **3/3** | 99.9 / 100.0 / 100.0% | 2.9-3.3% (3.1%) | 16-25 | 29 |
| 8 | 128 | **3/3** | 100.0 / 100.0 / 100.0% | 12.7-14.7% (12.5%) | 19-23 | 50 |
| 32 | 128 | **3/3** | 99.9 / 99.9 / 100.0% | 2.7-3.1% (3.1%) | 34-36 | 53 |

12/12 runs succeeded, lowest single score 99.8%. As predicted: 32 symbols needs >= 11 memory
cells for a guaranteed linear readout, and the laws built 16-36. 128 players cost about 1.9x per
seed. CPU minutes were measured with 12 runs sharing the machine, so they are inflated.

## Rivals trained with backprop, same task and same test episodes (3 seeds each)

Learning rate picked on seed 71's validation from {3e-4, 1e-3, 3e-3}, then fixed. Backprop
models see each episode on its own; the jar and reservoir run all episodes back to back.

| model | trained and tested at 100 | trained at 100, tested at 1,000 | trained and tested at 1,000 |
|---|---|---|---|
| **memory jar** (8, 16, 32 symbols) | **100%** | **100%** (every seed) | - (trained at 100 only) |
| transformer, 8 / 32 symbols | 100% / 100% | **fails**: 17.9% / 3.7% | **100% / 100%** (2-3 epochs) |
| Mamba-style, 8 / 32 symbols | 100% / 100% | unreliable: 100, 39, 52% / 52, 99, 97% | **fails**: chance |
| LSTM, tuned, 8 / 32 symbols | chance | chance | chance |
| reservoir, 8 / 32 symbols | 100% / 100% | - | chance |

## Speed, fair retest (`python3 speed_retest.py`; one CPU thread, idle machine)

The first cost test was flawed (different jobs, batch sizes, no warm-up, and the jar's ~340 small
operations per step measured Python overhead). Retest: every model streams one step at a time,
same batch sizes, plain and compiled; the fused jar (`jar_fast.py`) is bit-identical to the
original when not compiled and gives the same recall compiled.

| ms per 1,000-step episode per stream | solves delay 1,000? | batch 1 | batch 200 |
|---|---|---|---|
| **jar, fused + compiled** | **yes, every seed** | **45.8** | **6.8** |
| transformer with cache | yes, if trained at 1,000 | 124.6 | 28.3 |
| Mamba-style, compiled | unreliable | 65.6 | 5.7 |
| LSTM | no | 15.1 | 1.2 |
| reservoir | no | 12.7 | 1.7 |

Training one working model: jar 612 s compiled (800 s original), transformer at 1,000 80-120 s,
reservoir ~6 s (at delay 100 only). The jar is the fastest model that solves delay 1,000 when
streaming, but it still trains 5-8x slower than the transformer.

# The jar as the memory part of a writing system (`memory_module_test.py`)

Predictions in `PREDICTIONS_memory_module.md`, committed before the run. The trained 128-player
jar stores word embeddings (50,000 random words) instead of one-hot symbols.

| test | result |
|---|---|
| word held 1,000 noisy steps | exactly unchanged (difference 0.0) |
| decode 1 of 50,000 words, exact read | 100% |
| decode 1 of 50,000 words, read noise 1.0 / 1.5 / 2.0 | 100% / 90.9% / 56.0% |
| look up a value by its key (4 pairs), jar alone | 31.8% (cannot look up) |
| same, host model compares keys | 100% |

Exact, compact storage (108 numbers per word) that a host model can read and search; it cannot
do content lookup by itself. My prediction that noise would break it near 1.0 was too pessimistic.

# Generalization step 1: concept cells (`concept_jar.py`, law in `dotlaw/originals/concept.c`)

Each concept cell holds a vector that becomes the average of the inputs it wins, so new inputs
are answered by the nearest concept. MNIST, k labelled examples per digit, 10 fresh draws:

| model | k = 1 | k = 5 | k = 10 | k = 50 |
|---|---|---|---|---|
| **jar with concept cells** | **48.3%** | **67.8%** | **75.5%** | **86.9%** |
| nearest neighbour | 45.2% | 64.3% | 72.7% | 85.5% |
| backprop neural network | 47.7% | 69.1% | 76.6% | 87.7% |
| backprop conv network | 52.4% | 75.2% | 82.7% | 92.2% |
| jar before | 15.7% | 28.2% | 35.9% | 52.9% |

Full MNIST: 95.8% with 2,000 concept cells (27x fewer than the training images). Learning digits
5-9 after 0-4: the old concepts keep 99.4% exactly; overall 0-4 accuracy goes 99.4% -> 97.3%
because new digits resemble old ones, not because old concepts drift.

# Generalization step 2: relations between concepts (`relate_jar.py`, law in `dotlaw/originals/relate.c`)

Each concept cell keeps up to 8 directed links that strengthen when concepts occur together and
fade when unused. Unused links fade by the cell's own activity ("use it or lose it"); the fade
over all windows that the prompt first specified erased everything not recently rehearsed.

| test | result | target |
|---|---|---|
| key -> value, 1,000 pairs | **100%** (31.8% without relations) | >= 90% |
| chains A->B->C->D learned as separate pairs, 2 / 3 hops | **100% / 100%** | 90% / 80% |
| 500 old pairs kept after 500 new | **100% -> 100%** | kept |
| complete a digit from its top half | 85.1% (nearest-neighbour completion: 89.6%) | >= 85% |

# Generalization step 3: rules (`rule_jar.py`, law in `dotlaw/originals/rule.c`)

A rule cell learns the shift that many example pairs share and applies it to inputs it never
saw; it answers only on evidence (fits the context, >= 3 examples, lands on a known concept) and
otherwise says "I don't know". Synthetic concept space, 5 hidden rules, 20 examples each:

| test | result |
|---|---|
| rule applied to unseen inputs | 100% right, 0% wrong |
| context that fits no rule | 100% abstain |
| 10% noise | 100% right |
| exceptions (specific beats general) | 100% own partner; regular cues 100% |
| two rules in a row, never shown | 100% right |
| noise 75-150% | abstains on everything, 0% wrong |

Idealized (rules are exact shifts); real data such as word analogies is the next test.

# Rules on real data: word analogies (`analogy_test.py`)

GloVe word vectors and Google's analogy questions (14 categories). The jar learns rules from
example pairs of all categories mixed together, never told the category, then answers questions
about words never used in training (384 test queries):

| method | right | wrong | abstain |
|---|---|---|---|
| **jar, best effort** | **65.4%** | **19.8%** | 14.8% |
| classic method (king - man + woman, one pair) | 65.9% | 34.1% | 0% |
| **jar, careful** | 31.0% | **1.3%** | 67.7% |
| mean offset with the category given (oracle) | 78.9% | 21.1% | 0% |

Same right answers as the classic method with 42% fewer wrong ones; it found the categories by
itself (92% purity); careful mode answers a third of questions at 96% precision. It does not reach
the oracle that is told the category.

# Merging fragmented rules (`merge_test.py`, law in `dotlaw/originals/merge.c`)

After learning, rule cells that agree merge in a consolidation phase. Two ways of measuring
"agree" were run (the law is the same):

| test | as specified | statistical |
|---|---|---|
| real analogies, best effort | **70.6% right / 15.9% wrong** (was 65.4% / 19.8%) | 65.4% / 19.8% (barely merged) |
| two close but different rules kept apart | no (merged) | **yes, 100%** |
| protected rules unchanged | yes | yes |

The as-specified merge now beats the classic analogy method on right answers (70.6% vs 65.9%) with
half its wrong answers, but over-merges some categories; the statistical version never merges
different rules but is too cautious. Combining the two is the next step.

# Merge law v2 (`merge2_test.py`, law in `dotlaw/originals/merge2.c`)

Each rule's own spread decides merges instead of a fixed threshold. It never merged two different
rules (100% / 100%) and protected rules stayed unchanged, but it barely merged at all (real
analogies 65.9% right, no gain; v1 reached 70.6%). Cause: the noise of small fragments is estimated
from the closest pairs, so it comes out too small and merging stalls. An unbiased noise estimate is
the open problem.

# Replay: re-homing every example in "sleep" (`replay_test.py`, law in `dotlaw/originals/replay.c`)

Every stored example is replayed and moved to the rule that fits it best, judged against each
rule's average without that example. Fresh synthetic worlds: at 75% noise right answers went
15% -> 84% with 0% wrong, and two close but different rules stayed apart in 5 of 5 worlds. On a
fresh split of real word analogies: 68.8% right vs 61.7% for the classic method and 66.1% without
replay, but with more wrong answers (29.4%), and the careful mode's 2% guarantee did not hold on
the fresh test (5.2% wrong).

# Patch features and bigger datasets (`develop_test.py`, `big_words_test.py`)

Feature cells on small image patches (feature + development laws, no labels, no gradients), with
concept cells on top:

| examples per class | 1 | 5 | 10 | 50 | full data |
|---|---|---|---|---|---|
| **jar, MNIST** | **59.9%** | **82.1%** | **88.7%** | **94.8%** | **98.3%** |
| backprop CNN, MNIST | 52.4% | 75.2% | 82.7% | 92.2% | - |
| **jar, Fashion-MNIST** | **53.6%** | **67.9%** | **71.9%** | 77.5% | **86.2%** |
| backprop CNN, Fashion-MNIST | 47.4% | 63.4% | 69.0% | 78.0% | - |

CIFAR-10: 45.6% (backprop MLP 43.3%). Word relations on fresh splits: BATS 29.5% right vs 26.3% for
the classic method (wrong answers 60.8% vs 73.7%); MSR 68.2% vs 59.3% (wrong 27.7% vs 40.7%).
Open problem: the critical period never fully closes (55-70% of cells lock), so a second layer never
starts.

# Tenure law: locked cells stay in the competition (`TENURE=1 python3 develop_test.py ...`)

Locked cells keep only their eagerness adjustable. Churn vanished (locked-cell recycles 873 -> 0),
far more cells lock (MNIST up to 95%, and a second layer started for the first time), but accuracy
fell (MNIST 10 examples 88.7% -> 84-86%, CIFAR-10 45.6% -> 40-41%): cells now lock too early and stay
locked. The churn had been doing useful relearning. Next: a statistical "stopped improving" test so
cells lock only when learning has truly stopped.

# Exact stability (`TENURE=1 STALL=stat FREEZE=1 python3 develop_test.py ...`)

Cells lock only when their feature merely jitters, and a cell freezes once anything reads it. On all
six runs (MNIST, Fashion-MNIST, CIFAR-10, two seeds) concept accuracy was EXACTLY unchanged after 5
more passes of learning; MNIST and Fashion lock 95-96% and start a second layer; zero churn. MNIST is
back at its best (88.7% with 10 examples, 98.2% full), but Fashion (84%) and CIFAR-10 (40%) stay below
the churning version (86.2%, 45.6%): a stability-plasticity trade-off.

# Rematch vs MeZO and vs Forward-Forward (`finetune_v2.py`, `ff_test.py`)

Fine-tuning a pretrained network to new digits (3 seeds, 30,000-run budget): with the newer laws the
jar reaches 89.9% (answer layer) and 95.9% (last two layers), up from 85.9% / 91.1%, using only 1-2%
of the budget. MeZO, fully tuned: 89.7% / 93.3% (a tie, then a jar win on every seed). Backprop:
94.2% / 98.4%.

Forward-Forward (Hinton 2022; 4 x 2,000 units, hard negatives, 60 epochs, settings on validation):

| | 1 | 5 | 10 | 50 per class | full data |
|---|---|---|---|---|---|
| **jar, MNIST** | **59.9%** | **82.1%** | **88.7%** | **94.8%** | **98.3%** |
| Forward-Forward, MNIST | 34.9% | 58.0% | 68.1% | 83.3% | 97.5% |
| **jar, Fashion-MNIST** | **53.6%** | **67.9%** | **71.9%** | **77.5%** | 86.2% |
| Forward-Forward, Fashion-MNIST | 34.1% | 59.8% | 65.8% | 73.9% | **88.0%** |

CIFAR-10: Forward-Forward 50.0%, jar 45.6%. The jar wins every few-shot point and MNIST; FF wins full
Fashion and CIFAR-10.

# Reopen law (`TENURE=1 STALL=stat FREEZE=1 REOPEN=1 python3 develop_test.py ...`)

Locked cells that nothing reads may be unlocked (at most twice each) when they are duplicates, fit
poorly, or starve while the layer is short of features. Exact stability held on all six runs, and
churn stayed bounded (184-208 unlocks per layer), but accuracy did not come back: Fashion 83.2-84.3%
(target 86.2%), CIFAR-10 40.7% (target 45.6%). The unlock budget is spent in the first ~5 passes,
while the useful churn of the best run lasted all 20 passes.

# Hybrid: churn while developing, freeze on read (`STALL=fit FREEZE=1 python3 develop_test.py ...`)

Cells relearn freely while they develop and freeze the moment a concept reads them. Best accuracy
and exact stability together, on all six runs: MNIST 88.7% (10 per class) / 98.3% full, Fashion
71.9-72.0% / 86.2-86.5%, CIFAR-10 44.9-45.6%; after 5 more passes of learning every read cell is bit
for bit unchanged and accuracy is exactly the same. Limit: once concepts read every cell, the layer
stops learning new features (next: the online law).

# Online law (`online_test.py A|B|freshA`)

The hybrid jar gets free slots; when new data arrives, new cells are grown (or copied from drifted
cells), while every cell the old concepts read stays frozen. Old knowledge stayed EXACTLY unchanged
in all eight runs (digits 0-4 at 99.47/99.59% after learning 5-9; MNIST at 98.27/97.96% after
learning Fashion). But the frozen features already handled the new data nearly as well as a fresh jar
(digits 5-9: 98.6-98.7% vs 98.7-98.8%; Fashion on MNIST features: 85.4-86.1% vs 86.2-86.5%), so the
new cells added little (best +0.45) and judging all ten digits together dropped when many cells were
added (84-90%), likely from comparing scores across two views.

# Forgetting: Forward-Forward vs the jar (`ff_continual.py`)

Learn old data, then new data, no replay. Forward-Forward (fairest version: wrong labels only from the
current task): old digits 99% -> 61-62% after learning 5-9; MNIST 96% -> 42-80% after learning Fashion,
and Fashion only 38-63%. The jar: old digits and MNIST EXACTLY unchanged (99.47/99.59%, 98.27/97.96%),
new digits 98.6-99.1%, Fashion 84.5-86.1%. (Forward-Forward's first two protocols collapsed or learned
backwards; all recorded in RESEARCH.md section 29.)

# Judging old and new together (`VIEW=union python3 online_test.py A|B`)

New cells get their own code block appended to the old view, and a two-stage judge first picks old
task vs new task in the shared old view, then lets that pool decide. All ten digits learned in two
steps: 97.8-98.0% (a jar trained on all ten at once: 98.0-98.3%); MNIST + Fashion judged together:
91.8-92.1% (Forward-Forward after the same sequence: 48.7-54.9%). Old knowledge still exactly
unchanged in every run.
