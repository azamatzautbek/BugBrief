# Session 02 — React frontend connected to the API (Claude)

Date: 20 Dec 2026 · Member: Kunanbai Darkhan · Tool: Claude (agentic session with shell, file editing,
a headless browser and git in a cloud workspace). This is a summary of the session; the full conversation
is exported from the Claude app by the member.

## Prompt (short)
> Our final project is BugBrief. Here is what my teammate wrote: connect the React frontend in `frontend/`
> to the FastAPI backend — POST /api/analyze, show the full report with a severity badge, missing-info chips,
> follow-up questions and the duplicate warning, loading and error states (422 / 502), the saved reports list,
> Copy as Markdown, run build and lint, update frontend/README.md, small commits.

## What the agent did, in order
1. Cloned the repository and read `AGENTS.md`, `README.md`, `app/main.py`, `app/schemas.py` and the old
   `frontend/src/App.jsx` (it only printed the typed text, there was no API call).
2. Installed the backend, ran `pytest` (36 passed), started it with the baseline analyzer and called every
   endpoint with curl, including a 422 and the CORS preflight from `localhost:5173`.
3. Noticed that `created_at` comes without a time zone (SQLite drops it, the backend saves UTC), so the
   browser would show the time 5 hours wrong in Almaty. Fixed on the frontend: add `Z` before parsing.
4. Wrote `src/api.js` (all fetch calls and error messages), `src/App.jsx` (state, form, loading, errors),
   `src/ReportView.jsx` (the report), `src/SavedReports.jsx` (the list). `VITE_API_URL` is read from
   `frontend/.env`; `.env` is git-ignored by the root `.gitignore`, so it added `frontend/.env.example`
   and a default URL in the code.
5. Replaced the Vite template styles in `index.css` (they centred all text and limited the page width) and
   extended `App.css` with severity colours, chips and a two-column layout, keeping the original look.
6. `npm run build` and `npm run lint` (oxlint): no errors. It checked that oxlint really reports problems
   by adding a temporary file with an unused variable.
7. Tested the page in headless Chrome: empty text (button disabled), 422, a vague report, a detailed report,
   a duplicate, clicking saved reports and the duplicate link, Copy as Markdown (read the clipboard),
   502 and "backend not running" (simulated by intercepting the request), loading state, phone width.
8. The backend was not changed.
9. Committed in four small commits under the member's GitHub account. Push from the agent's workspace was
   refused (no write access yet), a second try after the member accepted the collaborator invitation was refused too (the Claude GitHub connection had no write access), so the agent made a patch file and the member applied it with `git am` and pushed from his own computer.

## Problems seen in the session
- The first version of the "Copy as Markdown" button had no font size and looked smaller than the rest;
  the agent saw it on its own screenshot and fixed it.
- With the baseline analyzer a detailed report shows every field as "not provided" but also
  "Nothing is missing, the report is complete": the baseline finds the keywords but does not extract the
  text. The frontend shows exactly what the API returns, so this is visible on the page. Left for the team
  to decide (backend).
- The agent could not test with a real AI model (no API key in its workspace); the screenshot for the
  report is taken by the member with the OpenRouter key.

## What the member checked / decided
_Darkhan: fill in yourself — what you read in the code, what you ran on your computer, what you changed._
