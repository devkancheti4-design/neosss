# Superoptimizer prompt: THE LIFETIME LAW (jars are born, retire and die, so the big jar keeps learning)

```text
TASK
Author THE LIFETIME LAW for the jar, in the same form as the structure, routing, concept and other laws: for ONE small jar
inside a big jar at ONE life checkpoint, one byte of measured facts in, one act out. Branchless lanes, priority by lowest
set bit (EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with
the oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no free rung
whose value could leave the range), monotonicity of every gate and hazard you declare, every rule below, the flip test for
every bit you call inert, the act partition counts, and that no two rules demand different acts on any word.

PURPOSE (the user: "each jar has a lifetime: when a jar's potential goes down, new ones rise, so they keep learning
constantly")
The jar is now a big jar of SMALL JARS: each small jar is a group of symbol cells that learn together under the structure
law (v3) and answer together. Cells already have a life cycle (the online law grows and prunes cells; the development and
tenure laws lock and retire them; ultimate v2 shelves and wakes them). Jars do not: so far a jar is built once and lives
forever. A learner that never retires anything fills up, and one that never makes room stops learning: ML calls this
LOSS OF PLASTICITY. With a lifetime, a jar that has SETTLED retires (its knowledge becomes a finished skill, protected and
kept for good, and its place is freed); a jar that has stopped improving AND is no longer used dies (its cells are freed);
and when data arrives that no living jar explains, a NEW jar is born. The big jar keeps a bounded number of LIVING jars
and keeps learning at the same pace, while everything it finished stays exactly as it was.

WHAT THE JAR DID (why this law is needed)
  structure law v2 / v3: a + b mod 97 and mod 997 held-out 100% on fresh seeds, 0% wrong; 10-bit parity 98-100%; old
  skills bit for bit unchanged (routing law). But one jar learns one structure at a time and is built once.
  recursive jar (small jars inside a big jar, the same laws at every level): parity 10 bits 100% on 3 of 3 fresh seeds,
  small jars compressing 32 patterns into 12-26 outputs; at 14+ bits nothing settled in 20,000 rounds.
  Nothing yet decides when a jar is finished, when one is useless, or when a new one is needed.

THE BODY (continuous half; owns every number, decides nothing)
The big jar has K jar SLOTS for LIVING jars (K = 6 in the test). A small jar in a slot holds symbol cells (structure-law
cells: positions, latches, residuals). The data arrive as a STREAM of batches of facts; after each batch the jar runs its
consolidation rounds (structure law v3 in every living jar), then reaches a LIFE CHECKPOINT where every slot measures the
byte below and the acts are applied at once:
  FOLLOW    nothing (not a jar slot)
  KEEP      nothing changes
  RETIRE    the jar is finished: the routing law claims all its cells (PROTECTED: never moved again); the jar moves to the
            big jar's archive, where it still answers whatever its cells answer; its slot becomes EMPTY
  DISSOLVE  the jar dies: its cells are freed (positions and latches cleared), the data it held return to the stream's pool
            of unexplained facts, its slot becomes EMPTY
  SPAWN     an EMPTY slot gives birth to a new jar: fresh cells (random positions) for the unexplained facts of the window
Routing of data: each new fact goes to the living or archived jar whose cells it involves (its symbols); a fact whose
symbols belong to no jar is UNEXPLAINED, and so is a fact that a living jar's cells answer wrongly or not at all after
consolidation (the jar's positions do not compose it).
THE WINDOW is the stretch since the last checkpoint.

THE EIGHT MEASURED FACTS (bits), for one jar slot at one life checkpoint
  bit 0 SLOT       fixed: this dot is a jar slot
  bit 1 ALIVE      the slot holds a living jar (it was SPAWNed and has not retired or dissolved)
  bit 2 LEARNING   its potential: the jar's mean residual fell by at least 1% of max(its residual, its fit margin) over the
                   window, OR it was born less than 2 windows ago (a newborn is given time)
  bit 3 SETTLED    every one of its active cells is LOCKED (it has become structure)
  bit 4 USED       at least one fact of the window was answered RIGHT through its cells (it is still worth something)
  bit 5 NOVEL      the window left at least F unexplained facts (F = 50 in the test): data no living or archived jar
                   explains. The SAME value for every slot (a fact about the window)
  bit 6 NEXTBORN   this is the lowest-index EMPTY slot (exactly one slot, or none when all are alive)
  bit 7 PROTECTED  the slot's jar is owned by a finished skill and must not change (always 0 on an empty slot)
Body facts: NEXTBORN => ~ALIVE; PROTECTED => ALIVE; LEARNING, SETTLED and USED are measured only when ALIVE (0 otherwise).
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay measurable
from residuals, latches, answers in the window, the unexplained count, slot indices and ownership.

OUTPUT
act 0 FOLLOW, 1 KEEP, 2 RETIRE, 3 DISSOLVE, 4 SPAWN. Every act must stay in 0..4 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
L1 Gate: ~SLOT -> FOLLOW on every word.
L2 Owned is absolute: SLOT & PROTECTED -> KEEP, whatever any other bit says.
L3 Birth on novelty: SLOT & ~ALIVE & NEXTBORN & NOVEL -> SPAWN.
L4 Empty otherwise: SLOT & ~ALIVE & ~(NEXTBORN & NOVEL) -> KEEP (an empty slot waits; only one is born per checkpoint).
L5 Retire when finished: SLOT & ALIVE & SETTLED & ~PROTECTED -> RETIRE.
L6 Live while it has potential: SLOT & ALIVE & ~SETTLED & LEARNING & ~PROTECTED -> KEEP.
L7 Live while it is used: SLOT & ALIVE & ~SETTLED & ~LEARNING & USED & ~PROTECTED -> KEEP.
L8 Die without potential and use: SLOT & ALIVE & ~SETTLED & ~LEARNING & ~USED & ~PROTECTED -> DISSOLVE.
L9 Safety, prove all: no SPAWN on a living slot, without NOVEL, or anywhere but NEXTBORN; no DISSOLVE of a jar that is
   LEARNING, USED, SETTLED or PROTECTED; no RETIRE without SETTLED; nothing but KEEP on a PROTECTED slot; NOVEL never
   causes RETIRE or DISSOLVE (new data never kills an old jar); at most one SPAWN per checkpoint follows from NEXTBORN.
L10 Inert where stated: NOVEL and NEXTBORN are ignored on a living slot; LEARNING, SETTLED and USED are ignored on an empty
   slot and on a PROTECTED slot; USED is ignored when LEARNING or SETTLED; LEARNING is ignored when SETTLED; every fact but
   SLOT is ignored when ~SLOT. Prove each by the flip test.
L11 State your priority order and why; in particular why SETTLED (retire) sits above LEARNING (a finished jar is retired
   even if its residual still creeps: its knowledge is structure and its slot is worth more to new data), why USED alone
   keeps a jar alive (a jar that answers right must not be killed for being slow), why NOVEL can only create and never
   destroy, and why a newborn counts as LEARNING for 2 windows.

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this)
The stream: 12 skills arrive one after another, each a + b mod p_i on its OWN fresh symbols (p_i = 97, 89, 83, 79, 73,
71, 67, 61, 59, 53, 47, 43), 30 facts per symbol, in batches of 500 facts; the big jar has K = 6 slots (fewer than the
skills), structure law v3 in every jar, the routing law protecting retired jars; FRESH seeds; held-out facts of every
skill asked at the end and after each skill.
J1 Constant learning: every skill reaches >= 90% held-out (<= 2% wrong) within the stream, and the batches it needs to
   get there do not grow along the stream (skill 12 within 1.5x of skill 1): no loss of plasticity.
J2 Never forget: at the end, every retired skill is bit for bit unchanged since its retirement and still >= 90%.
J3 Bounded: never more than K living jars; every slot that empties is reused; a SPAWN happens only when the window has
   unexplained data.
J4 No waste, no murder: a jar that never learns is dissolved within 3 checkpoints; no jar that answered right in the window
   is ever dissolved.
J5 No structure, no answer: a skill with random wholes inserted in the stream never settles; its jar dies or keeps
   abstaining; <= 2% wrong answers anywhere.
J6 The law matters: the same stream with the same K = 6 jars but NO lifetime law (jars are built once in order and live
   forever) learns at most the first 6 skills; with the law, all 12.
J7 Cheap: the cost per skill (operations, seconds) does not grow along the stream; the living state stays bounded (K jars).
```
