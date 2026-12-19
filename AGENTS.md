# AGENTS.md — instructions for the coding agent

You are working on **BugBrief**, a FastAPI app that turns rough bug descriptions into structured
bug reports with Claude. Read `PLAN.md` before you start.

## Rules
1. Stack: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Anthropic SDK. The built-in page in
   `app/static/` is vanilla JS; the React (Vite) frontend is in `frontend/`. Do not add new frameworks
   or dependencies without asking, and do not overwrite `frontend/`.
2. Never put API keys or tokens in code, tests or logs. Read them from environment variables
   (`app/config.py`). `.env` must stay in `.gitignore`.
3. The model must answer through the `submit_bug_report` tool. Do not parse free text with regex.
   Every model answer goes through `BugReport.model_validate`.
4. Keep the rule-based `BaselineAnalyzer` working: the app must start without an API key.
5. Tests must not call the real API. Use the fake client pattern from `tests/test_claude_analyzer.py`.
6. After every change run `python -m pytest -q`. Do not finish a task with failing tests.
7. Do not change `eval/dataset.jsonl` labels to make the numbers look better. If you think a label is
   wrong, say so and let a human decide.
8. Small commits with clear messages (`feat:`, `fix:`, `test:`, `docs:`).
9. If something in this file or in the plan looks wrong, stop and ask instead of guessing.

## Layout
- `app/analyzers/` — `claude.py`, `openrouter.py` (free models), `baseline.py`, `base.py`
- `app/main.py` — routes, `create_app()` factory (tests inject an analyzer and a temp DB)
- `app/duplicates.py`, `app/db.py`, `app/schemas.py`
- `eval/` — dataset, `run_eval.py`, rubric
