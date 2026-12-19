# Manual rubric (human check of report quality)

The automatic metrics in `run_eval.py` check *missing-info detection* and *severity*.
Clarity and faithfulness need a human. For each case in `dataset.jsonl`, one team member
who did **not** write the prompt scores the Claude report from `results/claude.json`:

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| **Clarity** — could another developer start working from this ticket? | confusing | understandable with effort | clear at first read |
| **Faithfulness** — no invented facts (versions, steps, errors not in the input) | invents several facts | one small invented detail | nothing invented |
| **Question quality** — are the follow-up questions specific to this bug? | generic / useless | partly specific | specific and easy to answer |

Target for the MVP: average ≥ 4 on each criterion and **zero** cases with faithfulness = 1.
Write the scores in `results/manual_scores.csv` (`id,clarity,faithfulness,questions,comment`).
