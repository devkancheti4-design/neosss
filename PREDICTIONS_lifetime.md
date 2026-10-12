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

## Body version 2 results (fresh seeds 63-65, lifetime_results_v2.json)
With the law 11 / 10 / 8 of 12, without 3 / 1 / 1 (prediction 11-12: WRONG on 2 seeds). Wrong answers 0.1-2.4% (2.4% on
seed 64: over the 2% bar). Remaining losses: (a) a SPAWN took over symbols another jar had already learned (a fact mixing
a jar's symbols with new ones went to the pool, and the new jar re-owned all its symbols), so that jar's questions went to
an untrained jar; (b) dissolves after mixed pools. The 89-symbol skill never reached 90% on 2 seeds.

# Body version 3 (stated before its run; fresh seeds 66-68)
As version 2, and: a fact with exactly one LIVING owner goes to it, and the jar adopts the fact's new symbols (new cells at
random); SPAWN only takes symbols no jar owns. Prediction: 11-12 of 12 on every seed, no skill lost after reaching 90%,
wrong <= 2%; without the law 1-4.

## Body version 3 results (fresh seeds 66-68, lifetime_results_v3.json)
With the law 9 / 11 / 10 of 12, without 5 / 5 / 6 (prediction 11-12: WRONG on 2 seeds; without 1-4: WRONG, adoption helped
the control too). Wrong <= 2.3%. The losses were mostly the skill right after the noise skill: one SPAWN takes the whole
pool, so the noise facts and the next skill's facts were born into one jar that never settled.

# Body version 4 (stated before its run; fresh seeds 69-71)
As version 3, and a SPAWN takes only the LARGEST group of pool facts connected by shared symbols (one jar per group of
related unexplained data). Prediction: 11-12 of 12 on every seed; the noise skill in a jar of its own; without the law 5-6.

## Body version 4 results (fresh seeds 69-71, lifetime_results_v4.json; 83 s)
With the law: 12 / 12 / 12 of 12 skills; without: 6 / 6 / 6 (predictions right). Every skill >= 90% within 2-3 checkpoints,
skill 12 as fast as skill 1 (J1: no loss of plasticity); 12 jars retired, all bit for bit (J2); at most 2 living (J3); no
jar that answered right dissolved (J4); the noise skill never right, never mixed with a real skill, 0% wrong (J5); without
the law exactly the first 6 skills (J6); ~25 s per stream, 232 MB (J7). All of J1-J7 met.
