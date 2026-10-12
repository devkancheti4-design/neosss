# THE LIFETIME LAW: predictions (written before the test on fresh seeds 60-62; one development run on seed 59 was seen)

The law: dotlaw/originals/lifetime.c (verbatim), -Werror, self-check CLEAN (it notes my prompt's L3 lacked ~PROTECTED: 8
unreachable words, settled by L2); port lifetime_law.py equal to the C on all 256 bytes. Body and stream as
prompts/lifetime_law_prompt.md (lifetime_test.py): 12 skills a + b mod p on fresh symbols plus a noise skill (random
wholes) after the 6th, through K = 6 slots, structure law v3 in every jar (300 rounds per batch), routing protects retired
jars. Development (seed 59, no change made): all 12 skills 98-100%, each within 2-4 batches; noise 0% right; 13 retired,
15 dissolved, 29 spawned; at most 2 jars living at once; retired jars bit for bit; wrong <= 1.8%.

| test | prediction (seeds 60-62) |
|---|---|
| J1 every skill >= 90% held-out, <= 2% wrong | with the law: 12 of 12 on every seed |
| J1 no loss of plasticity | checkpoints to 90% for skill 12 within 1.5x of skill 1 on every seed |
| J2 retired skills bit for bit, still >= 90% | yes |
| J3 never more than 6 living jars; spawns only on novelty | yes (development: at most 2 living) |
| J4 no jar that answered right dissolved | yes (the law forbids it) |
| J5 the noise skill | never right; it churns (spawned and dissolved again) or settles wrongly; wrong answers <= 2% overall |
| J6 without the law | at most 6 skills learned (only 6 jars are ever built and they live forever) |

## Results (lifetime_results.json; 2.5 min)
| seed | with the lifetime law | without |
|---|---|---|
| 60 | 10 of 12 skills >= 90% | 4 of 12 |
| 61 | 7 of 12 | 2 of 12 |
| 62 | 8 of 12 | 3 of 12 |
- J1 12 of 12: WRONG (7-10). Every skill reached >= 90% at some checkpoint except the noise; checkpoints to 90% were 2 for
  most skills, late skills as fast as early ones (no loss of plasticity in learning). J2 retired jars bit for bit: right.
  J3 at most 2-4 living, spawns only on novelty: right. J4 no jar that answered right in the window dissolved: right (by
  the law). J5 noise never right, 0% wrong everywhere: right. J6 without the law at most 6 skills: right (2-4).
- What lost the skills (every case traced): a jar reached 100% held-out, its skill's data then stopped arriving, a few of
  its cells had not locked (not SETTLED), its residual had stopped falling (not LEARNING), and with no fact of the window
  routed to it, it was not USED either: the law DISSOLVED it, as written. Its facts returned to the pool (2,000-10,000 facts
  of several skills) and were respawned as one mixed jar that never settled. The fault is my prompt's USED ("a fact of the
  window answered right"): a finished jar whose data has ended is never "used" by the stream.

# Body version 2 (stated before its run; fresh seeds 63-65)
USED = a fact of the window answered right through its cells, OR, when no fact of the window reached it, at least 90% of
its OWN stored facts answered right through its cells (it still explains its data; training facts only, no test answers).
Prediction: 11-12 of 12 skills on every seed; no skill lost after reaching 90%; without the law unchanged (2-4).
