# Forward-Forward vs the jar on learning new data without forgetting: predictions before any run (2026-10-02)

Note on the premise: Forward-Forward is gradient-free only BETWEEN layers; inside each layer it
uses gradients (each layer has its own loss and Adam). The jar uses none.
Test: ff_continual.py, sequential, no replay, the same scenarios as the jar's online tests:
A: digits 0-4, then 5-9. B: MNIST, then Fashion-MNIST (Fashion classes as labels 10-19, so labels
never collide). FF as in ff_test.py with its validation-picked full-data settings (lr 0.1, theta 2),
20 epochs per phase (the jar: 20 passes), schedule restarted per phase. Seeds 0 and 1.
Jar, same scenarios (online_test.py): old concepts EXACTLY unchanged (A: 99.47 / 99.59%; B MNIST:
98.27 / 97.96%); new data A: 98.6-99.05%; B Fashion: 85.4-86.1% (frozen layer, law runs pending);
A all ten digits: 97.6-97.7% with the frozen layer.

| | predicted Forward-Forward |
|---|---|
| A: old digits after learning 5-9 (old labels only) | falls from ~99% to 60-95% (features drift toward 5-9) |
| A: all ten digits together | 45-75% (old digits pulled to new labels: class-incremental forgetting) |
| A: new digits | ~98-99% |
| B: MNIST after learning Fashion (MNIST labels only) | falls from ~98% to 30-90% |
| B: Fashion | 86-89% (as in its full-data run) |
| winner on keeping old knowledge | the jar, in both (exactly 0 forgetting vs some) |
| winner on the new data | A: tie; B: Forward-Forward by ~1-3 points |

## Addendum after the first runs (before the follow-up): Forward-Forward collapsed in phase 2
Scenario A, both seeds: after digits 0-4, old test 98.50% / 98.54%; after 20 epochs of digits 5-9 at
the restarted lr 0.1, old test 19.91% / 19.44% and new test 18.35% / 18.35%, which is exactly the share
of the digit 5 among the new test digits: the network predicts one label for everything (dead
units), it did not merely forget. Scenario B runs were stopped (same setting, same risk).
Follow-up (labelled, written before it runs): the phase-2 learning rate is picked from
{0.003, 0.01, 0.03} on NEW-data validation only (the old data is never consulted, as a continual
learner would have to), branching from the same phase-1 network. Predictions for the follow-up are
the same as the table above.
