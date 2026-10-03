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
- **Concept law:** MNIST with 10 examples per digit on raw pixels 75.5% (earlier jar 35.9%).
- **Relate law:** key -> value 100%, chains 100%, partial cue 85.1% (nearest-neighbour 89.6%).
- **Rule law:** synthetic rules 100%, 0% wrong even under heavy noise (it abstains instead).
- **Word analogies** (GloVe): Google set 65.4% right / 19.8% wrong vs the classic 3CosAdd 65.9% /
  34.1%; careful mode 31.0% / 1.3%. Fresh splits: BATS 29.5% vs 26.3%, MSR 68.2% vs 59.3%.
- **Replay law:** fresh synthetic worlds 84% right, 0% wrong; fresh real split 68.8% vs 61.7%.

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

