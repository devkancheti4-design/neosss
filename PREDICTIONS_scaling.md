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
