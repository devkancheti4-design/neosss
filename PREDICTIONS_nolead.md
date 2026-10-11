# The jar without lookahead: predictions before any run (2026-10-11)

The user's idea: take the ability to "see the future" out of the jar's physics and let the cells find
and connect to each other on their own, then test. The lookahead is LEAD = 3: chasers aim at where
the free player WILL be (position + 3 x velocity) and the free player flees from where chasers WILL be.
Without it (LEAD = 0) every player reacts only to the present.
Test: retrain the memory jar from scratch with LEAD = 0, exactly the protocol of the 30-of-30 result
(memory law, protocol v2, 8 symbols, 64 players, seeds 21-30, same seeds for a paired comparison):
`LEAD=0 PROTOCOL=v2 JAR=memory OUT=replicate_mem_nolead python3 replicate.py 10 21 ... 30`.
Then measure how the cells connect (who catches whom) in every trained jar, with and without
lookahead: `connect_test.py`.
Original (LEAD = 3), seeds 21-30: recall 100% at delay 100 on 10/10; 99.4-100% at 500 and 1,000;
15-23 memory cells; 23-34 players left the chase.

## Predictions
| | predicted (LEAD = 0) |
|---|---|
| recall >= 90% at delay 100 | 9 or 10 of 10 seeds (memory cells sit out of the chase, so the lookahead does not touch them) |
| mean recall at 100 / 500 / 1,000 | >= 98% each |
| memory cells formed | 13-25 per jar (about the same) |
| catches (connections) per 1,000 steps | 30-80% fewer than with lookahead (chasers aiming at the present lag behind a moving target) |
| distinct catcher -> caught pairs | fewer |
| training time per seed | about the same (~1 hour) |
Honest expectation: the memory result survives without lookahead; the chase (how cells connect)
becomes slower and sparser. Recall is unlikely to improve, because it is already ~100%.
