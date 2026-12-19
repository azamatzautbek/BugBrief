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
9. Committed in four small commits under the member's GitHub account. Push from the agent's cloud workspace
   was refused (no write access), also after the member accepted the collaborator invitation. With the
   member's permission the agent cloned the repository into his `~/Projects` folder through the Claude
   desktop app and applied the commits there with `git am`; pushing from that shell is blocked too, so the
   member pushed from his own Terminal (first try: 403 because the invitation was not accepted yet).
10. Running on the member's Mac: Node.js was not installed (`npm: command not found`), the member installed
    it. The backend crashed on Python 3.15; after two wrong guesses the crash trace showed SQLAlchemy's
    compiled module (see DECISIONS.md, item 8). After the fix the page worked end to end; the member took
    the screenshot `docs/screenshots/11_react_frontend.png` (duplicate warning, saved reports list).
## Problems seen in the session
- The first version of the "Copy as Markdown" button had no font size and looked smaller than the rest;
  the agent saw it on its own screenshot and fixed it.
- With the baseline analyzer a detailed report shows every field as "not provided" but also
  "Nothing is missing, the report is complete": the baseline finds the keywords but does not extract the
  text. The frontend shows exactly what the API returns, so this is visible on the page. Left for the team
  to decide (backend).
- Two wrong guesses about the Python 3.15 crash (uvloop/httptools, then an environment variable that
  SQLAlchemy 2.1 ignores) before it asked for a crash trace.
- The agent could not test with a real AI model (no API key in its workspace); the screenshot for the
  report is taken by the member with the OpenRouter key.

## What the member checked / decided
- Gave the task from the team plan and chose the commit identity (`darhanqfzx`) and how to push.
- Accepted the collaborator invitation and pushed the commits from his own computer.
- Ran the backend and the frontend on his Mac, tested the page in Safari and reported every error with
  the full terminal output, which is how the real cause of the crash was found.
- Took the screenshot for the report.
