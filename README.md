# BugBrief — AI Bug Report Assistant

Student teams lose time on bug reports like *"login doesnt work pls fix"*. BugBrief takes a rough bug
description and uses an LLM (**Claude**, or a free model through **OpenRouter**) to turn it into a structured ticket:

- title, summary, steps to reproduce, expected / actual result, environment, frequency, error details
- **missing information** — which of these the reporter did not give
- **follow-up questions** to send back to the reporter
- **severity** (critical / high / medium / low) with a one-sentence reason *(stretch goal 1)*
- **possible duplicates** among saved reports, TF-IDF similarity *(stretch goal 2)*
- export of the ticket as Markdown (paste into GitHub Issues / Jira)

Team: **Zautbek Azamat** (backend, Claude integration, evaluation) · **Kunanbai Darkhan** (frontend, UI, testing).
Course: Artificial Intelligence, Narxoz University, Final Project 2026.

## How it works

```
browser (app/static) ──POST /api/analyze──► FastAPI (app/main.py)
                                              │
                         ┌────────────────────┴──────────────────┐
                 ClaudeAnalyzer (app/analyzers/claude.py)   BaselineAnalyzer (rule-based, no AI)
                 Claude API, forced tool call with the          used without an API key and as
                 BugReport JSON schema, Pydantic check,         the baseline in the evaluation
                 1 retry with the validation error
                                              │
                        duplicates.py (TF-IDF cosine)  ──►  SQLite / PostgreSQL (SQLAlchemy)
```

## Setup (clean machine)

Needs Python 3.11+ and git.

```bash
git clone https://github.com/azamatzautbek/BugBrief.git
cd BugBrief
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
# put ONE key in .env:
#   OPENROUTER_API_KEY=...   free model, key from https://openrouter.ai/settings/keys
#   ANTHROPIC_API_KEY=...    Claude API (paid)
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

**Free option (what we use).** With `OPENROUTER_API_KEY` the app uses a free model on OpenRouter
(`OPENROUTER_MODEL`, a comma-separated fallback list, default starts with `recursive/flint-v1.1:free`). Free models allow about
20 requests per minute and 50 per day; the analyzer waits and retries on HTTP 429. The list of free
models changes often: if the default disappears, pick another one that supports tool calling at
https://openrouter.ai/models?max_price=0&supported_parameters=tools.

**No API key at all?** Leave both keys empty: the app starts with the rule-based *baseline*
analyzer (the badge in the top right shows which analyzer is active). Everything works, only the
quality is lower.

**React frontend (`frontend/`).** The backend also serves a simple built-in page at `/`. The React
version (Vite) is in `frontend/`: `cd frontend && npm install && npm run dev` → http://localhost:5173.
It calls the same API (CORS is allowed for port 5173).

Docker: `docker build -t bugbrief . && docker run -p 8000:8000 --env-file .env bugbrief`

## API

| Method | Path | What |
|---|---|---|
| GET | `/api/health` | status and active analyzer |
| POST | `/api/analyze` | `{"description": "..."}` → structured report + duplicates |
| GET | `/api/reports` | saved reports |
| GET | `/api/reports/{id}` | one report |
| GET | `/api/reports/{id}/markdown` | report as Markdown |

Interactive docs: http://127.0.0.1:8000/docs

## Tests

```bash
python -m pytest -q
```

37 tests: API endpoints, validation, error handling (502 when the model fails), the Claude analyzer
with a **fake client** (valid answer, invalid → retry, no tool call, no key), the OpenRouter analyzer
with a **mock HTTP transport** (model fallback, busy provider, JSON mode, broken JSON, rate limit),
baseline rules, duplicate detection, dataset labels. Tests need no API key and no network.

## Evaluation of the AI feature

Test set: `eval/dataset.jsonl` — 18 rough bug descriptions (English and one Russian), labelled by hand
with the fields that are really missing, the correct severity, and duplicate groups.

```bash
python -m eval.run_eval --analyzer baseline
python -m eval.run_eval --analyzer openrouter  # needs OPENROUTER_API_KEY, 18 free calls
python -m eval.run_eval --analyzer claude      # needs ANTHROPIC_API_KEY, ~18 API calls (paid)
python -m eval.run_eval --compare              # writes eval/results/summary.md
```

**Results (20 Dec 2026, see `eval/results/summary.md`):** on the 13 cases where the free LLM answered,
severity accuracy 0.923 vs 0.615 for the rules and missing-info F1 0.889 vs 0.854; but the free model gave
no valid answer in 5 of 18 cases and needs ~95 s per report.

Metrics: precision / recall / F1 of missing-info detection, exact-set match, severity accuracy and
"within one level", valid-JSON rate, duplicate precision / recall. Clarity and faithfulness are scored
by a person with `eval/RUBRIC.md`. Results are in `eval/results/` and discussed in `DECISIONS.md`.

## Repository

| Path | Content |
|---|---|
| `app/` | FastAPI backend, analyzers, DB, built-in static page |
| `frontend/` | React (Vite) frontend |
| `tests/` | pytest suite |
| `eval/` | dataset, evaluation script, rubric, results |
| `PLAN.md`, `AGENTS.md`, `DECISIONS.md`, `REFLECTION.md`, `agent-logs/` | course process files |

## Libraries

FastAPI, Uvicorn, Pydantic, SQLAlchemy, Anthropic Python SDK, pytest, httpx. No external dataset is
used; the test cases were written by the team. Built with agentic coding tools (see `AGENTS.md`).

## Security

No secrets are in the repository: the API key is read from the environment / `.env`, and `.env`
is in `.gitignore`. Input is limited to 5000 characters; text is inserted into the page with
`textContent` (no HTML injection).
