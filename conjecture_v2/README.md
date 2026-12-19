# THE CONJECTURE LAW v2
A conjecture that **endures and is corroborated** may be confirmed. It keeps v1's acts and numbers.

## Files
| File | What it is |
|---|---|
| `conjecture2.c` | The law (branchless), the independent oracle, and the self-check `main()`. Build: `cc -O2 -fwrapv -o conjecture2 conjecture2.c && ./conjecture2` |
| `conjecture2_law.py` | Python port (expressions verbatim). `python3 conjecture2_law.py`: 256/256 equal to the compiled C |
| `supply.py` | The rule table V1–V10, the lane cut and the choices. It contains no expression |
| `selfcheck.txt` | Self-check output: CLEAN |
| `lanes.json`, `author.py` | Authoring record. **Private** (names the engine); keep local |

## The law
- **Input:** one byte, `x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | CORROB<<6 | ENDURED<<7`.
- **Lanes:** 10 priority lanes; bit 10 = HOLD is always set. The lowest set bit decides: `mask & -mask`, then `ctz`, then `ACT_OF`.

| Bit | Fires on | Act |
|---|---|---|
| 0 | ~CAND | FOLLOW |
| 1 | CONTRA & HELD | REFUTE |
| 2 | CONTRA | REJECT |
| 3 | DERIVES | CONFIRM |
| 4 | FITS & ~HELD | ADMIT |
| 5 | ~HELD | REJECT |
| 6 | ~FITS & ~ENDURED | EXPIRE (young misfit) |
| 7 | ~FITS | HOLD (enduring misfit, once) |
| 8 | GAIN & CORROB | CONFIRM |
| 9 | ENDURED & (GAIN \| CORROB) | CONFIRM |
| 10 | always | HOLD |

All 14 lanes (the 10 above, 3 act-bit lanes and ACT_OF) are machine-authored by integer program synthesis. Each comes from one fresh, strictly alive colony with all shields intact, and the engine hashes were the same before and after. Act partition: FOLLOW 128, HOLD 8, ADMIT 8, REJECT 40, CONFIRM 36, REFUTE 32, EXPIRE 4.

**Self-check, all pass:**
- Agreement with the oracle on all 256 words.
- Totality over all 2^32 inputs.
- Range by construction.
- Monotone gates, and every lane ignores the bits it does not read.
- Every rule V1–V11, every V12 flip test, the partition counts, and no two rules disagreeing.

## Priority and why
- **Contradiction first:** data beats dreams.
- **Misfit above every evidence-based CONFIRM:** a held conjecture is confirmed only while it fits, unless the real jar derives it.
- **Endurance stands in for one kind of evidence, never both:** surviving E rounds of re-consolidation is a test passed, but time alone tests nothing new.
- **One misfit is not expiry for an enduring conjecture:** the real cells move when they re-consolidate, so one bad round is noise. A second misfit resets ENDURED in the body, and then V8 expires it.
- **Why the shadow-without-d counts as corroboration:** if the shadow derives d **without d**, then the data plus *other, independent* conjectures point to the same answer. It is not circular, because d is left out (leave-out by folds).

## Choices
1. **No MISFIT2 bit:** V8/V9 are decided by ENDURED.
2. **E = 3 judging rounds.**
3. **V3:** a new dream that DERIVES is CONFIRMed on arrival, as in v1.
4. **The act-level fact that keeps conjectures out of the real cells:** only CONFIRM makes a dream or conjecture a DERIVED fact. ADMIT only moves a DREAM into the shadow, and HOLD changes nothing.
5. **ROOM eviction** is the body's EXPIRE, never a REFUTE.

## Body (owns every number, decides nothing). As in v1, plus:
- **CORROB:** d was dreamed again independently this round, OR the shadow trained without d (leave-out folds over the conjectures) answers d's question with d's answer in both twins.
- **ENDURED:** age ≥ 3 judging rounds, with FITS & ~CONTRA in every round since admission. One misfit while ENDURED → HOLD and ENDURED is reset; a second misfit → EXPIRE (V8).
- **ROOM:** the shadow is capped at 1× the originals. When it is full, the body evicts the oldest conjecture with neither GAIN nor CORROB.

## Not run yet
Q1–Q7 (seeds 41/42/43, Qwen dreamer, 1.5% start) have not been run. This delivers the law and its proofs only.
