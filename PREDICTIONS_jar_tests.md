# The user's four tests of the jar: protocol and predictions, written before any run (2026-10-11)

The user's tests (verbatim intent): 1 never-ending sequence (zero degradation of task A after B..Z),
2 logic flip (instant local adaptation), 3 power cap (learning on edge-device budgets), 4 fragmented
input (cells link fragments into one macro-concept). Run in the order 1, 2, 4, 3. Any detail fixed
during implementation is added here as a dated addendum BEFORE that test runs.

## Test 1: the never-ending sequence (`seq_test.py`)
10 tasks, each seen once, no replay: Split-MNIST {0,1} {2,3} {4,5} {6,7} {8,9}, then Split-Fashion
{0,1} ... {8,9} (labels 10-19). The jar: feature cells develop (hybrid: development law, freeze on
read) on task 1's images only, then are frozen; each task adds its own concept pool (rho 0.5, 2
passes, the section-27 full-data setting); tasks judged together by the two-stage rule (task chosen in
the shared view, then the task's pool decides). Baselines: a backprop CNN (fewshot.py's) with one
20-way head trained task after task (2 epochs each, Adam 1e-3, no replay), and the same CNN trained
on all tasks at once (upper bound). Measured after every task: task 1's accuracy (its own classes),
and accuracy over all classes seen so far.
| | predicted |
|---|---|
| jar, task 1 after tasks 2-10 | EXACTLY unchanged (same predictions, bit for bit), by construction |
| CNN in sequence, task 1 (own classes) after task 10 | falls from ~99.9% to 50-95% |
| CNN in sequence, all 20 classes at the end | 9-20% (only the last task survives) |
| jar, all 20 classes at the end (two stages) | 70-90% |
| CNN trained on everything at once | 93-97% |

## Test 2: the logic flip (`flip_test.py`)
A rule on real inputs: MNIST digit even -> RIGHT, odd -> LEFT, on the jar's patch features (saved
hybrid MNIST state). A stream: 20,000 examples under the rule, then the rule INVERTS (even -> LEFT)
for 20,000, then inverts back for 20,000. Every learner predicts each example, then learns from it.
Jar: concept cells (concept law) learning online. Gradient learners: online logistic regression and a
small MLP with SGD, learning rate chosen on the first phase only (no peeking at the flips).
Measured: accuracy on the first 10 / 100 examples after each flip, and examples until the rolling
accuracy (100) is back to 90%.
| | predicted |
|---|---|
| jar, examples to recover after the first flip | 100-1,000 (each wrong answer recruits a corrected cell for that region; many regions to fix) |
| logistic / MLP, examples to recover | 50-2,000 (depends on the rate) |
| jar after the flip BACK | faster than after the first flip (old cells are only repelled, not erased) |
| single-step adaptation (one example flips the whole rule) | no, for any learner here |

## Test 4: fragmented input (`fragment_test.py`)
Objects are Fashion-MNIST images shown ONLY as quarters (top-left, top-right, bottom-left,
bottom-right): each object's 4 quarters arrive close together in time in random order, with gaps and
other objects' quarters interleaved; no labels; whole images never shown. The jar: concept cells on
the quarters, the relate law linking concepts that occur close in time; macro-concepts = groups of
strongly linked quarter-concepts. Tests: (a) whole test images (never seen whole) assigned to a
macro-concept through their quarters: purity against the true classes; (b) completion: from one
quarter, do the linked quarter-concepts belong to the same class? Baselines: the same quarter
clusters without links; spectral clustering of the same co-occurrence counts.
| | predicted |
|---|---|
| purity of macro-concepts on whole unseen images | 45-65% (10 classes; chance 10%) |
| without links (quarters cannot be joined) | no macro-concept: purity of quarter clusters only |
| spectral clustering of co-occurrence counts | within +-5 points of the jar |
| completion: linked quarters of the same class | 50-75% |

## Test 3: the power cap (`power_test.c`)
The jar's online learning step written in plain C (float32, fixed arrays, no allocation), learning a
new sensor pattern as a microcontroller would; compared with an SGD-trained MLP of similar accuracy.
Measured: memory, operations per learning step, time per step on one core; power and energy per step
measured with `sudo powermetrics` run by the user while the loop runs.
| | predicted |
|---|---|
| memory | < 100 KB (fits a microcontroller) |
| energy per learning step | micro-joules (1-50 uJ on this Mac's CPU) |
| package power while learning | well under 10 W |
| vs SGD MLP per step | similar order of magnitude (both small); the jar needs no backward pass |
