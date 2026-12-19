# Session 01 — backend, AI feature, tests, evaluation (Claude)

Date: 19 Dec 2026 · Member: Zautbek Azamat · Tool: Claude (agentic session with shell, file editing
and test runs in a cloud workspace). This is a summary of the session; the full conversation export
is attached by the member as `01-backend-build-claude-export.*`.

## Prompt (short)
> Read our proposal (BugBrief_Proposal.docx) and the Final Project requirements page, then build the
> whole project carefully, in student format, and make a report with screenshots.

## What the agent did, in order
1. Read the proposal and the requirements page in Canvas (the member signed in himself).
2. Checked the environment (Python 3.13; FastAPI, Anthropic SDK were not installed → installed them).
3. Wrote `app/schemas.py` first (one `BugReport` model for API, DB, tool schema and tests), then
   `config.py`, the baseline analyzer, the Claude analyzer (forced tool call + validation + 1 retry),
   `duplicates.py`, `db.py`, `main.py` with a `create_app()` factory, and the static frontend.
4. Smoke test through FastAPI `TestClient` with the baseline: health, analyze, duplicates, markdown → OK.
5. Wrote 18 labelled test cases and `eval/run_eval.py`; first baseline run: missing-info F1 0.794.
6. Wrote 24 pytest tests. **2 failed**: `\b(crash|freez)\b` does not match "crashes". The agent fixed the
   regex to `crash\w*` / `freez\w*`; 24/24 passed.
7. Wrote README, PLAN, AGENTS, DECISIONS. While writing about the duplicate threshold it made a claim
   without data; the threshold sweep showed the claim was wrong (0.2 has no false alarm). Default
   changed 0.35 → 0.25 and the limitation written down.
8. Could not run `--analyzer claude`: no API key and no network access to the API in its sandbox.
   It said so and left the Claude numbers to be produced locally instead of inventing them.
9. Took screenshots of the running app (headless Chrome) for the report.

## What the member checked / decided
- _Fill in: what you changed after reading the code, which labels you changed, what you asked again._
