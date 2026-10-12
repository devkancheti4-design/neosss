# THE SCALING TEST: predictions (written before the full run; only a SMOKE run on 3,000 images, 1 pass / 1 epoch, was seen)

The user: "the jar itself is a new kind of learning method, just like ML in 2012 by Ilya Sutskever, and better and cheap
and can scale up easily". 2012's evidence was a new method beating the old one on images AND improving as data and
size grew. Test (`scaling_test.py`): MNIST, Fashion-MNIST, CIFAR-10; each method sees 1%, 10% or 100% of the training
images; the jar (no gradients: feature cells under the development and feature laws, concept cells under the concept law)
at 32 / 128 / 512 feature cells, vs backprop MLPs (width 64 / 256 / 1024) and CNNs (16/32, 32/64 channels); every method
picks its settings on validation only; cost = training multiply-adds counted from the work done, CPU and wall seconds.

From the record (sections 21-32): MNIST full jar 98.2 (128 cells), MLP 98.0, CNN 98.8; Fashion full jar 86.2-86.5;
CIFAR full jar 45, MLP 43, Forward-Forward 50; 10 per class MNIST jar 88.9 vs CNN 82.8.

| | prediction |
|---|---|
| P1 better with little data | at 1% the jar's best beats the best backprop on MNIST and Fashion (by >= 2 points); on CIFAR it does not beat the CNN |
| P2 full data | MNIST: CNN >= jar >= MLP, all within 1 point; Fashion: the CNN beats the jar by 2-5 points; CIFAR: the CNN beats the jar by >= 10 points |
| P3 scaling with data | from 1% to 100% the jar's error falls less than the CNN's (a flatter log-log slope) on all three datasets |
| P4 scaling with size | at 100%, 32 -> 512 feature cells gains the jar 1-4 points, with diminishing returns |
| P5 cost | the jar uses fewer training multiply-adds than the CNN at every size of data; its wall-clock is longer than both backprop methods everywhere (one patch at a time in Python) |
| verdict | "better, cheap and scales" holds only with little data: better at 1%, cheaper in multiply-adds, but it scales with data worse than the CNN |

FAST (the user: "i want fast results"): after 26 minutes with no job finished, the run was restarted with the jar's
development at 5 passes (was 20), no rho 1.01 at 100% data, smallest jobs first, 12 workers of 1 thread. No result had
been seen. The predictions above are unchanged.

LIGHT (the user: "both": structure scaling first, then a lighter image scaling, because the full run ran the machine out
of memory with no jar result): one job at a time; the jar at 32 and 128 feature cells (512 dropped); one MLP (256) and one
CNN (16/32); rho {0.5, 0.7, 0.9} x 1 pass; seed 0 only; 5 development passes. Written before the light run. The
predictions above stand, except P4 is now 32 -> 128 cells (gain 0.5-3 points at 100%).

## LIGHT run results (scaling_light_results.json, logs/scaling_light.log; 37 min; one job at a time, 4 threads; the first
## ~20 min shared the CPU with the structure scaling run, so wall-clock times there are inflated; multiply-adds are not)
| data | MNIST jar / MLP / CNN | Fashion jar / MLP / CNN | CIFAR-10 jar / MLP / CNN |
|---|---|---|---|
| 1% | **92.7** / 86.7 / 90.7 | 77.1 / **78.1** / 75.2 | 27.7 / 31.3 / **33.6** |
| 10% | 96.6 / 94.7 / **97.1** | 82.8 / 82.8 / **84.4** | 38.9 / 41.4 / **49.7** |
| 100% | 98.1 / 98.1 / **99.0** | 87.2 / 89.1 / **90.1** | 48.7 / 52.1 / **66.9** |
(jar at its best size, 128 cells everywhere). Training multiply-adds, jar vs CNN: 9x fewer at 1%, 9x at 10%, 4-8x at 100%.
- P1 (better at 1%, by >= 2 on MNIST and Fashion): MNIST right (+2.0 over the CNN); Fashion WRONG (-1.0 behind the MLP);
  CIFAR right (not ahead).
- P2 (full data): right on all three (MNIST CNN 99.0 >= jar 98.07 >= MLP 98.06; Fashion CNN +2.9; CIFAR CNN +18.2).
- P3 (jar's error falls less than the CNN's from 1% to 100%): right on all three; error falls 3.8x vs 9.7x (MNIST), 1.8x vs
  2.5x (Fashion), 1.4x vs 2.0x (CIFAR): the jar's log-log slope is about half the CNN's.
- P4 (32 -> 128 cells gains 0.5-3 at 100%): MNIST +0.7, Fashion +2.2 right; CIFAR +4.5 WRONG (more).
- P5 (fewer multiply-adds than the CNN everywhere; longer wall-clock than both): right (vs the MLP the jar uses fewer
  everywhere except CIFAR at 100%: 6.4e11 vs 5.5e11).
- Verdict (holds only with little data): right, and narrower than predicted: ahead only on MNIST at 1%.

# BIG (512 feature cells): predictions, written before its run
The user: "a big jar scales more, so with big data it wins"; "yes, test 512 image jar". The jar at 512 cells, 10% and 100%
of the data, settings as LIGHT, one job at a time; compared with LIGHT's 32 / 128-cell jars, MLP and CNN.
| | prediction |
|---|---|
| 128 -> 512 cells at 100% | MNIST +0.1-0.5, Fashion +0.5-1.5, CIFAR +1.5-4 points |
| the user's claim, part 1: the bigger jar gains MORE with more data | 512's gain over 128 larger at 100% than at 10% on at least 2 of 3 datasets |
| the user's claim, part 2: with big data it wins | NOT on these sets: still below the CNN at 100% on all three (99.0 / 90.1 / 66.9) |
| cost | multiply-adds about 4x the 128-cell jar's, still under the CNN's on MNIST and Fashion |

## BIG (512 cells) results (scaling_big_results.json, logs/scaling_big.log; 34 min)
| | 512 cells | 128 cells (LIGHT) | CNN |
|---|---|---|---|
| MNIST 10% / 100% | **97.6** / 98.6 | 96.6 / 98.1 | 97.1 / **99.0** |
| Fashion 10% / 100% | 80.3 / 85.1 | **82.8** / **87.2** | 84.4 / 90.1 |
| CIFAR 10% / 100% | 35.1 / 43.2 | **38.9** / **48.7** | 49.7 / 66.9 |
- 128 -> 512 at 100%: MNIST +0.6 (predicted +0.1-0.5: WRONG, a little more); Fashion -2.1 and CIFAR -5.5 (predicted gains:
  WRONG, the bigger jar is WORSE).
- The user's claim, part 1 (the bigger jar gains more with more data): WRONG on all three (MNIST +1.0 at 10% vs +0.6 at
  100%; Fashion -2.5 vs -2.1; CIFAR -3.8 vs -5.5). Part 2 (it does not win at 100%): right, below the CNN on all three;
  it is ahead of the CNN only on MNIST at 10% (97.6 vs 97.1).
- Cost: 4-6x the 128-cell jar's multiply-adds; under the CNN's on MNIST and Fashion (right), above it on CIFAR (2.6e12 vs
  2.4e12).
- Likely reasons, not tested: the representation keeps the top 20 responses whatever the number of cells (sparser codes
  at 512), and 5 development passes give each of 512 cells fewer wins to develop on.
