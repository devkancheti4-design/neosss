# Predictions: MMLU with the flagship jar + a frontier model (written and committed BEFORE the run)

**The user's request:** "mmlu our flagship model + a frontier"; the jar "as brain understands and reteaches frontier";
"use claude code of my account and run the full test with sonnet".

**Setup (`mmlu/mmlu_jar.py`):**
- **Frontier:** Claude Sonnet 5.5, called through the user's Claude Code account (`claude -p --model sonnet`, no tools,
  a minimal system prompt).
- **Data:** the full MMLU test set, 14,042 questions in 57 subjects (cais/mmlu, downloaded with permission). Questions go
  in batches of 40 and the model answers "<number> <letter>".
- **Twins:** two independent reads. Read A uses the original order. Read B shuffles the order of the questions in each
  batch and the order of each question's choices, then maps the answers back.
- **The jar as a brain** (the flagship's concept law, `concept_jar.ConceptPool`):
  - every question is embedded (local bge-base) and presented to concept cells, which form concepts with no labels;
  - the jar holds, exactly, the answers both twins agreed on, inside each concept cell.
- **Re-teaching:** for each question where the twins disagree, the jar gives Sonnet up to 5 agreed questions from the
  same concept cell (the nearest ones) as worked examples, and Sonnet answers again (arm JAR). If the jar holds nothing
  in that cell, it abstains and gives no example.
- **Control:** the same disagreed questions are re-asked without examples (arm CONTROL). This separates the jar's
  teaching from just asking a third time.
- **Scoring:** every answer is scored against the MMLU key.

## Predictions

- **M1** Read A (standard zero-shot MMLU) is 88-93% right.
- **M2** The twins agree on 93-97% of questions, and agreed answers are 92-96% right.
- **M3** On the questions where the twins disagree, a single read is 35-55% right.
- **M4** The jar's re-teaching beats the control on the disagreed questions by 0 to +6 points. Overall, final accuracy
  changes by at most about +0.4 points (agreed answers plus the third read). Most likely the difference is not
  significant.
- **M5** The jar's honest option: answering only where the twins agree gives the M2 precision at the M2 coverage.

The jar cannot add knowledge the frontier does not have: it can only hand the frontier's own consistent answers back.
A failed prediction is reported as failed.

## Results (full test, 14,042 questions, 57 subjects; Sonnet 5.5 through Claude Code; 1,015 calls, $28.66 at list price)

| measure | result |
|---|---|
| read A (standard zero-shot) | **87.6%** right |
| read B (questions and choices shuffled) | 86.8% |
| the twins agree | on 90.2% of questions; agreed answers are **92.1%** right |
| twins disagree | 1,376 questions; a single read is right on 46.1% (A) and 38.7% (B) of them |
| the jar's concept cells | 12,042 cells for 14,042 questions. The jar re-taught only 384 disagreed questions and abstained on 992 (no agreed question in the same cell) |
| re-taught questions (384): jar / fair control / first control | 60.4% / 58.6% / 65.1% |
| jar minus fair control, on the re-taught questions | **+1.8 points, 95% CI -3.9 to +7.3** (not significant) |
| abstained questions (992), both arms with the identical prompt | 59.7% vs 58.1%: the run-to-run noise is about 1.6 points |
| final accuracy (agreed answers plus a third read) | jar 88.90%, fair control 88.74%, first control 88.56% (single read 87.56%) |

**A fault in my design, found at scoring.** The first control asked 40 questions per call, but the JAR arm asked 10. The
JAR arm's +3.5 points over that control (CI +0.6 to +6.5) came from the batch size: on the 992 questions where the jar
abstained, the JAR arm's prompt was the plain one and it still beat the control by 6.7 points. A fair control (the JAR
arm's exact prompt, 10 per call, no worked examples) was added and run after the first score. It is the comparison above.

**Verdicts:**
- **M1 FAIL** (87.6%, just below 88-93%).
- **M2** coverage FAIL (90.2%, predicted 93-97%); precision PASS (92.1%).
- **M3 PASS** (46.1% / 38.7%).
- **M4** The jar's teaching shows no measurable effect: +1.8 points on the questions it taught, inside the noise. The
  "most likely not significant" part was right; there is no evidence that the jar re-teaching the frontier helps on MMLU.
- **M5** Answering only where the twins agree: 92.1% right at 90.2% coverage (against 87.6% answering everything).

**Why the jar added nothing:**
1. It can only hand back the frontier's own agreed answers, which are 8% wrong.
2. Its concept cells were nearly one question each (rho 0.86 on bge embeddings, set before the run, not tuned), so it
   abstained on 72% of the disagreements.
3. The 1 point gained over a single read comes from the frontier asking itself again, not from the jar.
