# Superoptimizer prompt: THE STRUCTURE LAW v2 (a locked cell can be reopened when it traps a partner)

```text
TASK
Author THE STRUCTURE LAW v2 for the jar, in the same form as v1 and the other laws: for ONE symbol cell at ONE
consolidation round, one byte of measured facts in, one act out. Branchless lanes, priority by lowest set bit
(EMIT(m) = m & -m, then ctz), an independent branchy oracle, and a self-check main() that verifies: agreement with the
oracle on all 256 words, totality over all 2^32 inputs, that every act stays in range BY CONSTRUCTION (no free rung whose
value could leave the range), monotonicity of every gate and hazard you declare, every rule below, the flip test for
every bit you call inert, the act partition counts, and that no two rules demand different acts on any word.

WHAT THE JAR DID WITH v1 (why v2 is needed)
v1 (symbol cells hold 16 phases; a fact says its parts compose, by adding, to its whole; MOVE half way to the consensus
of where its facts say it belongs; LOCK when it fits, agrees and stops improving; answer an unseen combination only
when every part is LOCKED and the composition lands on a whole):
  a + b mod 97, learn half, answer the other half     100% on 4 of 5 seeds, 0% wrong, 12 rounds, 0.1 s
                                                       (backprop MLP 89-92% after 5,000 steps, 52,000x the operations)
  the same from 20% of the facts                       98-100%, 0% wrong                (backprop 0%)
  no structure / a symbol never seen                   locks nothing / abstains 100%
  learn mod 97, then mod 89                            mod 97 positions bit for bit unchanged
  10-bit parity, learn half, answer the other half     0%, abstained on all
The cells DISCOVERED the structure: every coordinate settled on theta_x = 2 pi k x / 97 with k != 0 (the Fourier
features backprop finds when it "groks"). For parity they also found it (on 7-11 of 16 coordinates every bit flips by
exactly pi), and four body fixes, each judged on fresh seeds, brought parity to 95.5% and 98.8% on 2 of 5 seeds,
27-50% on the other 3, never wrong. The fixes (now part of the body below): MOVE is shared by the cells of a fact; STUCK
means no new best; the margins for fitting, agreeing and landing grow with the cells in a fact.
What is left is in v1's RULES. On every failing seed one or two cells never lock: each sits at residual 0.184 against a
0.183 bar, because its PARTNERS locked first with small errors and a LOCKED cell never moves again, so the last cell
inherits an error floor it cannot get under. Its facts AGREE (they all point to one place), so v1 keeps it moving (S6)
and never reseeds it (S10 made AGREE override STUCK); a reseed would return to the same place anyway. The cell is
TRAPPED: only a partner can release it. v1 also locked a cell as soon as its improvement fell under 0.01, which froze
those small errors in early. v2 must (1) lock only when a cell has stopped finding a better position, and (2) REOPEN the
one locked partner most to blame for a trapped cell, so the structure can re-fit around it, without ever touching what
an old skill owns and without endless reopening.

THE BODY (continuous half; owns every number, decides nothing)
A SYMBOL CELL exists for every symbol seen in a fact. Each holds a POSITION of m = 16 phases, a LOCKED latch, its best
mean residual so far, rounds since that best, a reseed count and a REOPEN count.
A FACT: PARTS compose to a WHOLE (a + b mod 97 = c: parts {a, b}, whole c; parity: parts {"bit i is x_i"}, whole
"even" / "odd"). Composition theta(P) = sum of the parts' phases (mod 2 pi); residual r = 1 - mean_k cos(theta(P)_k -
theta(whole)_k). n_f = the number of cells in fact f (parts + whole); a cell's n is the mean n_f over its facts.
TARGET of cell s in fact f: theta(whole) - theta(P without s) if s is a part, theta(P) if s is the whole. CONSENSUS =
circular mean of its targets; AGREEMENT = their mean resultant length (mean over coordinates).
Margins grow with the cells in a fact (equal precision per cell): fit 0.05 n / 3, agreement 1 - 0.1 n / 3, landing
1 - 0.1 n / 3 (for a + b: 0.05, 0.9, 0.9; for 10-bit parity: 0.183, 0.633, 0.633).
TRAPPED (a body notion, not a bit): a free cell that is INVOLVED, does not FIT, AGREEs, and is STALLED.
BLAME: for every trapped cell, the body names ONE of its partners: the LOCKED, unPROTECTED partner (a cell sharing a fact
with it) with the highest own mean residual (ties: lowest index) whose REOPEN count is below 2. A cell can be blamed by
several trapped cells; it is still one cell.
In a round the body measures the byte for every symbol cell, applies all acts at once, and does exactly:
  FOLLOW   ordinary jar physics (not a symbol cell)
  HOLD     nothing changes
  MOVE     theta_s += (0.5 / n) * wrap(consensus - theta_s), per coordinate
  RESEED   theta_s = fresh random phases; best and rounds-since-best restart; reseed count += 1
  LOCK     LOCKED = 1
  REOPEN   LOCKED = 0; the position is KEPT (it re-fits from where it is); best and rounds-since-best restart;
           REOPEN count += 1
Rounds repeat until one changes nothing or 1,000 rounds pass. Because a cell can be reopened at most twice, reopening
cannot go on forever.
ANSWERING (body, never a law act; changes nothing): an unseen combination is answered only when EVERY part is LOCKED:
compose, and give the closest whole if its mean cosine with the composition reaches the landing margin; else abstain.

THE EIGHT MEASURED FACTS (bits), for one symbol cell at one round
  bit 0 SYMBOL     fixed per dot: this dot is a symbol cell
  bit 1 INVOLVED   it takes part in at least 2 facts
  bit 2 FITS       its facts' mean residual <= 0.05 n / 3
  bit 3 AGREE      its agreement >= 1 - 0.1 n / 3
  bit 4 BLAMED     LOCKED, unPROTECTED, reopened fewer than 2 times, and named by the body as the partner most to blame for
                   at least one TRAPPED cell (always 0 on a free or PROTECTED cell)
  bit 5 STALLED    its mean residual has not reached a new best for 5 rounds
  bit 6 LOCKED     the latch
  bit 7 PROTECTED  it belongs to an old, finished skill (the routing law)
Body facts: FITS => AGREE (with these margins, a fitting cell's targets lie at its own position); BLAMED => LOCKED &
~PROTECTED; FITS, AGREE and STALLED are measured only when INVOLVED (0 otherwise); v1's IMPROVING and STUCK are replaced
by STALLED (one measurement, a new best or not), which frees the bit for BLAMED.
You may propose replacing up to two bits if you can argue they carry more information; every bit must stay measurable
from positions, residuals, targets, best-so-far, counts, latches and ownership.

OUTPUT
act 0 FOLLOW, 1 HOLD, 2 MOVE, 3 RESEED, 4 LOCK, 5 REOPEN. Every act must stay in 0..5 by construction.

RULES THE LAW MUST DISCHARGE (by construction, not by test)
S1 Gate: ~SYMBOL -> FOLLOW on every word.
S2 Owned structure is absolute: SYMBOL & PROTECTED -> HOLD, whatever any other bit says (BLAMED included).
S3 Release a trapped partner: SYMBOL & LOCKED & BLAMED & ~PROTECTED -> REOPEN.
S4 Structure is kept otherwise: SYMBOL & LOCKED & ~BLAMED & ~PROTECTED -> HOLD.
S5 No evidence, no change: SYMBOL & ~LOCKED & ~PROTECTED & ~INVOLVED -> HOLD.
S6 Settle only when it has stopped finding better: free & INVOLVED & FITS & AGREE & STALLED -> LOCK.
S7 Refine while it still finds better: free & INVOLVED & FITS & AGREE & ~STALLED -> MOVE.
S8 Unreachable but total: free & INVOLVED & FITS & ~AGREE -> HOLD (never LOCK on it).
S9 Follow agreement, trapped or not: free & INVOLVED & ~FITS & AGREE -> MOVE (a trapped cell stays at its consensus;
   its release comes from the partner the body blames, S3).
S10 Keep searching: free & INVOLVED & ~FITS & ~AGREE & ~STALLED -> MOVE.
S11 Escape a frustrated position: free & INVOLVED & ~FITS & ~AGREE & STALLED -> RESEED.
   ("free" = SYMBOL & ~LOCKED & ~PROTECTED.)
S12 Safety, prove all: no LOCK without INVOLVED & FITS & AGREE & STALLED; REOPEN only on LOCKED & BLAMED & ~PROTECTED;
   no act but HOLD on a PROTECTED cell; no act but HOLD or REOPEN on a LOCKED cell; no RESEED of a cell that FITS or
   AGREEs; no RESEED, LOCK or REOPEN without STALLED or BLAMED as stated; MOVE and RESEED only when INVOLVED and free.
S13 Inert where stated: BLAMED is ignored on a free or PROTECTED cell; INVOLVED, FITS, AGREE and STALLED are ignored on a
   LOCKED or PROTECTED cell; FITS, AGREE and STALLED are ignored when ~INVOLVED; STALLED is ignored when ~FITS & AGREE
   (S9); every fact but SYMBOL is ignored when ~SYMBOL.
   Prove each by the flip test.
S14 State your priority order and why; in particular why PROTECTED sits above BLAMED (an old skill's answers rest on it),
   why a blamed cell reopens instead of reseeding (its position is nearly right and its partners rest on it; it only
   needs to share the error), why a trapped cell moves instead of reseeding (a reseed returns to the same consensus while
   its partners stay locked), and why LOCK now waits for STALLED (v1 locked on a small improvement and froze errors in).

WHAT SUCCESS MEANS (fixed before any run; the jar will be tested exactly like this, one CPU core; FRESH seeds 20-24)
T1 a + b mod 97, learn half, answer the other half: >= 90% right and <= 2% wrong on ALL 5 seeds.
T2 10-bit parity, learn half, answer the other half: >= 90% right and <= 2% wrong on at least 4 of 5 seeds.
   (v1 with the fixed body: 2 of 5)
T3 a + b mod 97 from 20% of the facts: >= 80% right, <= 2% wrong on all 5 seeds.
T4 No structure (random wholes): at most 5% of cells lock, >= 95% of questions abstained; a symbol never seen: 100%
   abstained.
T5 Never forget: learn mod 97 (routing protects its locked cells), then mod 89 on new symbols: every protected position
   bit for bit unchanged (no reopen may touch it) and T1 still holds.
T6 Bounded: every run ends within 1,000 rounds; no cell is reopened more than twice; report the reopens per run.
T7 Cheap: no gradients; at most 1/10 of the backprop MLP's training multiply-adds on T1 (4.7e12); at most 60 s on one
   CPU core; the learned state at most 1 MB.
```
