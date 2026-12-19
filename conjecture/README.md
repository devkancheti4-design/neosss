# THE CONJECTURE LAW
Lets the jar hold a dream it **cannot prove yet** but that fits, try it only in a shadow, and later confirm it, refute it, or let it expire. Discovery = a dream that is unprovable today and true tomorrow.

## Files
| File | What it is |
|---|---|
| `conjecture.c` | The law (branchless), the independent branchy oracle, and the self-check `main()`. Build: `cc -O2 -fwrapv -o conjecture conjecture.c && ./conjecture` |
| `conjecture_law.py` | Python port for the jar (expressions verbatim). `python3 conjecture_law.py` checks it against the compiled C: 256/256 equal |
| `supply.py` | The rule table (C1–C9), the lane cut and the stated choices. It contains no expression |
| `selfcheck.txt` | Self-check output: CLEAN |
| `lanes.json`, `author.py` | Authoring record. **Private** (names the engine); keep local |

## The law (one dream cell, one judging round)
- **Input:** one byte, `x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | SUPPORT<<6 | STALE<<7`.
- **Acts:** FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.
- **Lanes:** 9 priority lanes, each one fires a bit of `mask` (bit 9 = HOLD is always set). The lowest set bit decides: `emit = mask & -mask`, then `ctz`, then `ACT_OF`.

| Bit | Lane | Fires on | Act |
|---|---|---|---|
| 0 | FOLLOW | ~CAND | FOLLOW |
| 1 | REFUTE | CONTRA & HELD | REFUTE |
| 2 | REJECTC | CONTRA | REJECT |
| 3 | CONFD | DERIVES | CONFIRM |
| 4 | ADMIT | FITS & ~HELD | ADMIT |
| 5 | REJECTN | ~HELD | REJECT |
| 6 | EXPIREN | HELD & ~FITS | EXPIRE |
| 7 | CONFE | GAIN & SUPPORT | CONFIRM |
| 8 | EXPIRES | STALE | EXPIRE |
| 9 | — | always | HOLD |

Every lane and ACT_OF is machine-authored by integer program synthesis. Each comes from one fresh, strictly alive colony with all shields intact, and the engine hashes were the same before and after the run. Act partition over 256 words: FOLLOW 128, HOLD 3, ADMIT 8, REJECT 40, CONFIRM 34, REFUTE 32, EXPIRE 11.

## Self-check (all pass)
- Agreement with the oracle on all 256 words.
- Totality over all 2^32 inputs: always in range, and depends only on the low byte.
- Range by construction: ACT_OF is in 0..6 for every index 0..9.
- Monotone gates: each lane rises with its positive bits, falls with its negated bits, and ignores the bits it does not read.
- Every rule C1–C10, every C11 flip test, the partition counts, and no two rules demanding different acts.

## Choices made (owner may overrule)
1. **C3:** a new dream the jar already DERIVES is CONFIRMed on arrival. It is already provable, so storing it adds nothing unproven.
2. **C6 vs C8 conflict in the brief:** a held conjecture with GAIN & SUPPORT that no longer FITS gets **EXPIRE**. This is the safe side for K3, and it is how C6 is read here ("needs FITS").
3. **STALE:** H = 4 judging rounds (100 consolidation rounds). That leaves room for two more dream rounds to bring SUPPORT.
4. **ROOM:** not a bit. The body caps conjectures at 1× the originals and admits the best fits first.

**Priority, and why:**
- CONTRA sits above CONFIRM because data beats dreams: one contradiction outweighs any support.
- Two kinds of evidence are needed because GAIN alone can be one lucky shadow move, and SUPPORT alone can be the same wrong dream repeated.
- Expiry is not refutation: no evidence yet is not evidence of falsehood, so an expired dream may return, but a refuted one never does.

## The body algorithm (owns every number, decides nothing)
1. **Keep four fact kinds:**
   - ORIGINAL feeds the real cells and the shadow.
   - DERIVED feeds the real cells and the shadow.
   - CONJECTURE feeds the **shadow only**.
   - DREAM is not yet judged.
2. **Move both sets of cells.** The real cells move on ORIGINAL + DERIVED. The shadow (a copy of the cells) moves on ORIGINAL + DERIVED + CONJECTURE. Nothing locks because of a conjecture.
3. **Measure each candidate.** Every 25 consolidation rounds (a judging round), for each DREAM and CONJECTURE cell d:
   - CAND, HELD: from d's kind.
   - DERIVES, CONTRA: the twin-agreed real jar's answer for d's question, compared with d (CONTRA also when d makes two different ORIGINAL answers equal).
   - FITS: d's residual under the REAL cells is within the fit margin of the median ORIGINAL residual.
   - GAIN: the shadow fits the originals at least as well as the real cells (median residual not higher), and leave-one-out over d's symbols' originals answers ≥ 1 more right with 0 new wrong.
   - SUPPORT: d was dreamed again independently, or another conjecture combines with d into an ORIGINAL or DERIVED fact.
   - STALE: age ≥ 4 judging rounds.
4. **Pack and apply.** Pack the byte, call `conjecture_act`, and apply every act at once:
   - ADMIT puts d in the shadow, best fits first, up to 1× the originals.
   - CONFIRM makes d a DERIVED fact.
   - REFUTE removes d and marks it FALSE forever.
   - EXPIRE removes d, which may return later.
   - REJECT discards d.
   - HOLD and FOLLOW change nothing.

## Not run yet
K1–K7 (the discovery runs with the frozen Qwen dreamer, fresh seeds) have not been run. This delivers the law and its proofs only.
