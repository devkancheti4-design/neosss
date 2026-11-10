# THE JAR FAMILY: 3D presentation video (v1, 2026-11-10)

- **Format:** 1920x1080, 30 fps, about 176 s.
- **Rendering:** Blender 4.5 EEVEE Next, run headless; every object is procedural.
- **Sound:** synthesized with numpy (`audio.py`). Nothing was downloaded, and no third-party audio or images are used.
- **Transitions:** chapter walls of metal plates that fly in, lock with glowing seams, show the chapter title on a sliding
  band, then swing open. The design is original and uses no robot characters, logos or trademarks.
- **Files:**
  - `lib/jarlib.py` (engine), `scenes/*.py` (one file per scene), `scenes/wall.py` (transition overlay);
  - `pipeline.py` (render), `edit.py` (timeline), `assemble.py` (compositing), `audio.py` (soundtrack);
  - output in `out/` (gitignored).

## Order

| # | scene | length | chapter wall before it |
|---|---|---|---|
| 1 | s01 cold open: the flagship jar assembles; THE JAR | 10 s | (fade in) |
| 2 | s02 how a jar works: cell, fact, law, abstain | 24 s | 01 HOW A JAR WORKS |
| 3 | s03 the jar family | 14 s | 02 THE JAR FAMILY |
| 4 | s04 flagship: learns structure from little data | 22 s | 03 FLAGSHIP · LEARNS STRUCTURE |
| 5 | s05 flagship: never forgets (12-skill stream) | 16 s | 04 FLAGSHIP · NEVER FORGETS |
| 6 | s06 jar x transformers: machines training machines | 30 s | 05 JAR × TRANSFORMERS |
| 7 | s07 MemJar: the memory jar | 16 s | 06 MEMJAR · EXACT MEMORY |
| 8 | s08 MemRecall: the open-source recall jar | 16 s | 07 MEMRECALL · OPEN SOURCE |
| 9 | s09 what's next (open problems) | 9 s | 08 WHAT'S NEXT |
| 10 | s10 outro: the three jars | 8 s | (dip to black) |

## Every number on screen, and where it comes from

| scene | on screen | source |
|---|---|---|
| s02 | a cell holds 16 phases; a fact: the parts add up to the whole; it answers only when its cells lock | RESEARCH §54 |
| s02 | a law: 8 measured facts in, 1 act out, checked on every possible input | §54, §56, §63: one byte in, one act out; self-check CLEAN over every input |
| s03 | FLAGSHIP: private, the full jar · MEMJAR: product, exact memory · MEMRECALL: open source, Apache-2.0 | §31, §77, memrecall LICENSE |
| s04 | taught 1.3% of the mod-307 table: 95–99% right, 0% wrong, 3 fresh seeds | §76 (99.4 / 98.6 / 95.5%) |
| s04 | taught 6% of the addition table: 96% right, 0% wrong, 3 fresh seeds | §76 (96.5 / 95.7 / 96.0%) |
| s04 | 30-bit parity from 1,500 strings: 100% right, 0% wrong, 3 of 3 fresh seeds | §69 |
| s04 | mod 97 taught 20% of the table, unseen pairs: jar 98–100%, backprop 0% | §54 T3 |
| s05 | 12 skills one after another; the noise never answered; jar 11 of 11 kept, backprop on the same stream 0 of 11; 0% wrong; 3 fresh seeds | §66, §67 |
| s06 | the transformer teacher: Qwen2.5-7B, digit sums, 64–66% right | §68 (65 / 64 / 65% on the taught pool), §72 and §75 (66%) |
| s06 | the jar learns from it: 75–78% right, ≤1% wrong, repeats 0% of the teacher's mistakes | §68 (75.4 / 78.0 / 76.9% right; 0.4 / 0.2 / 1.0% wrong) |
| s06 | a network trained by the jar 72–79%; by the transformer directly 25–26%; on the truth 99.6–99.9% (jar: 5,000 questions; transformer: all 2,000 answers) | §75 |
| s06 | a chain of 4 jars: no decay (within 0.4 points); a backprop chain fell from 19% to 13% | §72 |
| s07 | after 1,000 noisy steps: difference 0.0; picked out among 50,000 words: 100% | §12 |
| s07 | learned at 100 steps, held at 1,000: 100% on every seed; a small transformer (100k weights), same test: 4–18% | §11.2 (17.9% with 8 symbols, 3.7% with 32) |
| s08 | 100,000 facts, all recalled exactly; keys never given: 0 answers; chains of 1–3 hops: 100%; ~100 µs to store a fact, ~10 µs to recall one; Apache-2.0 | §77, memrecall README |
| s09 | mod 997 from 0.5% of the table: not yet (the room for derived facts fills up first) | §76 Z2 |
| s09 | a jar-trained network: 21–28 points below a truth-trained one (it never sees what the jar abstained on) | §75 P3 |

## Honesty notes

- **Seeds:** every result shown is a fresh-seed result. The qualifiers are on screen: "3 fresh seeds" and "3 of 3".
- **The two open problems** are shown, not hidden (scene 9).
- **Framing:** the jar is presented as the user frames it: "a training method" for machines training machines, not as a
  rival to frontier models and not as a filter.
- **Network comparison:** the jar-trained network saw 5,000 of the jar's answers, while the Qwen-trained network saw all
  2,000 of Qwen's answers. That footnote is on screen.
