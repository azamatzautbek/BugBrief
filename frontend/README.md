# BugBrief — React frontend

React 19 + Vite. The page sends a rough bug description to the FastAPI backend and shows the
structured report: title, severity badge, summary, steps, expected / actual result, environment,
frequency, error details, missing information, follow-up questions and a possible-duplicate warning.
On the right there is the list of saved reports; a report can be copied as Markdown.

## How to run

You need two terminals: one for the backend, one for the frontend.

**1. Backend** (from the repository root, see the main `README.md` for the virtual env and `.env`):

```bash
uvicorn app.main:app --reload
```

It runs on http://127.0.0.1:8000. Without an API key it uses the rule-based *baseline* analyzer.

**2. Frontend** (needs Node.js 20+):

```bash
cd frontend
cp .env.example .env      # Windows: copy .env.example .env
npm install
npm run dev
```

Open http://localhost:5173.

`VITE_API_URL` in `frontend/.env` is the backend address (default `http://127.0.0.1:8000`; the same
address is used if `.env` is missing). The backend allows CORS only for `localhost:5173` and
`127.0.0.1:5173`, so keep the Vite port 5173.

## Other commands

```bash
npm run build   # production build into dist/
npm run lint    # oxlint
npm run preview # serve the built dist/
```

## Files

| File | What it does |
|---|---|
| `src/api.js` | all `fetch` calls to the backend and the error messages (422, 502, 404, backend not running) |
| `src/App.jsx` | page state (text, current report, saved list, loading, error) and the form |
| `src/ReportView.jsx` | shows one report: severity badge, fields, missing-info chips, questions, duplicates, Copy as Markdown |
| `src/SavedReports.jsx` | the saved reports list from `GET /api/reports`; click opens a report |
| `src/App.css` | page styles, severity colours (critical red, high orange, medium yellow, low green) |

## API used

| Method | Path | Used for |
|---|---|---|
| POST | `/api/analyze` | "Generate Bug Report" |
| GET | `/api/reports` | saved reports list |
| GET | `/api/reports/{id}` | open a saved report |
| GET | `/api/reports/{id}/markdown` | "Copy as Markdown" |

Errors shown to the user: **422** — description shorter than 10 or longer than 5000 characters;
**502** — the AI model did not return a valid report; no answer at all — the backend is not running.
