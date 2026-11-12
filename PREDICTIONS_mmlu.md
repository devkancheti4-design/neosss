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
