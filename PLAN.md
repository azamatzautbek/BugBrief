# PLAN — BugBrief

Written before the code. Changes are recorded in DECISIONS.md.

## Goal
A local web app: the user pastes a rough bug description → gets a structured bug report, the list of
missing information, follow-up questions, a severity estimate and a duplicate warning.

## Users
Student developers and QA testers in course / capstone teams (2–6 people, GitHub Issues or Trello).

## Architecture
- Backend: Python 3.12, FastAPI, Pydantic, SQLAlchemy (SQLite locally, PostgreSQL possible).
- AI: Claude API through the official SDK. Structured output by forcing a tool call whose
  `input_schema` is the `BugReport` JSON schema; validate with Pydantic; one retry with the error.
- Baseline: a rule-based analyzer (regex keywords). Needed for (a) running without a key, (b) the evaluation.
- Frontend: one static HTML page + vanilla JS served by FastAPI (no build step, easy README).
- Duplicates: TF-IDF + cosine over saved descriptions, threshold in an env variable.

## Data model
`BugReport`: title, summary, steps_to_reproduce[], expected_result, actual_result, environment,
frequency, error_details, severity, severity_reason, missing_info[], follow_up_questions[].
The six "required fields" are the ones a teammate needs to reproduce a bug.

## Milestones
| Week | Work | Owner |
|---|---|---|
| 1 (to 16 Nov, checkpoint) | schema, baseline analyzer, `/api/analyze`, first Claude call, minimal page — end to end | Azamat (API), Darkhan (page) |
| 2 | Claude prompt + tool schema + validation/retry; SQLite history; UI for missing info / questions | Azamat / Darkhan |
| 3 | evaluation dataset (15–20 cases, labelled by both), `run_eval.py`, first numbers | both |
| 4 | stretch goals: severity, duplicates; Markdown export; tests | Azamat / Darkhan |
| 5 (to 6 Dec, freeze) | prompt fixes from eval, README from clean machine, REFLECTION, tag v1.0 | both |

## Evaluation plan
- 15–20 hand-labelled descriptions: which fields are missing, correct severity, duplicate pairs.
- Automatic: missing-info P/R/F1, severity accuracy, valid-JSON rate, duplicates P/R.
- Compare Claude with the rule-based baseline on the same set.
- Human rubric (clarity, faithfulness, question quality, 1–5).
- MVP target: missing-info F1 ≥ 0.85, severity accuracy ≥ 0.75, valid rate = 1.0, no invented facts.

## Risks
- API cost → small dataset, temperature 0, cache results in `eval/results/`.
- Model invents facts → prompt rule "only facts from the description", faithfulness in the rubric.
- Agent request limits → plan first, short focused sessions.

## Out of scope
User accounts, real GitHub/Jira integration, deployment.
