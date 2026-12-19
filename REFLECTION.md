# REFLECTION

## Zautbek Azamat — backend, Claude integration, evaluation

### What I delegated to the agent
I used Claude as an agent: it read our proposal and the Final Project requirements page, then planned,
wrote, ran and fixed the code in a workspace. I delegated almost all first versions of the backend: the
`BugReport` schema, both analyzers, the API, the database layer, the 24 tests, the evaluation script and
first drafts of the documents (README, PLAN, DECISIONS).

I kept these decisions for myself:
- the problem, the users and the scope (our proposal);
- the stack — Python, FastAPI, SQLAlchemy, the same as in my internships, so I can explain every part;
- to keep the React frontend that was already in `frontend/` instead of replacing it with the agent's static page;
- that the repository history shows only our own accounts (I rewrote the author of one commit made from a
  laptop where git was configured with a different account, and force-pushed it);
- to delay the final numbers for Claude until we run them with our own key, instead of using numbers
  the agent could not measure.

### Where the agent helped
- Boring but error-prone code: FastAPI routes, SQLAlchemy models, pytest fixtures with a temporary
  database, and a fake Anthropic client so the tests need no key and no internet.
- It proposed a forced tool call with the Pydantic JSON schema for structured output. I did not have to
  parse text, and the validation + one retry logic is small and tested.
- It ran the tests after each change and fixed its own failures.
- It took the screenshots for the report from the running app itself.

### Where the agent failed
- **Regex bug.** It wrote `\b(crash|freez)\b`, which does not match "crashes". Only a failing test showed
  it; without tests this would be a silent wrong severity.
- **Conclusion before data.** It first wrote that a lower duplicate threshold "gives false alarms". The
  threshold sweep showed 0.2–0.25 has none. After that I ask it to run the experiment first.
- **It cannot test the real model.** Its environment had no API key and no access to the API, so "24 tests
  passed" says nothing about prompt quality. This is visible only in the evaluation we run ourselves.
- **Layout bug.** The long example texts in the dropdown pushed the button outside the page. It noticed this
  on its own screenshot and fixed the CSS, but it shows the agent does not see the UI unless it looks.
- **It does not know our team.** It did not know a frontend already existed in the repository until it
  cloned it; it would have overwritten it if I had told it to simply "replace the project".

### What I would do differently
- Write the evaluation set in week 1, before the prompt, and keep 10 held-out cases for the final
  numbers. Our duplicate threshold was chosen on the same 18 cases, so that score is optimistic.
- Give the agent the repository from the first minute, so it builds on what the team already has.
- Use embeddings for duplicates instead of TF-IDF ("photo" vs "picture" problem).
- Shorter sessions with one task each — the logs are easier to read and to defend.

### What I think of the tools
The agent made a working first version of the whole backend in one evening, which I could not do alone.
But it is confident even when it is wrong, and it cannot check the thing that matters most here — how
good the model's answers are. The value came from tests, an evaluation set, screenshots and reading the
code, not from trusting the output. For the defense I must be able to explain every file in `app/` and
`eval/`, because "the agent wrote it" is not an answer.

## Kunanbai Darkhan — frontend, UI, testing

### What I did myself and what I delegated
I wrote the first version of the React frontend in `frontend/` myself: the page with the text area,
the button and the layout, before the backend existed. For connecting it to the backend I used
**Claude** as an agent (session log: `agent-logs/02-frontend-darkhan.md`). I gave it the task from our
team plan: call `POST /api/analyze`, show the whole structured report with a severity badge,
missing-info chips, questions and the duplicate warning, loading and error states, the saved reports
list and "Copy as Markdown". Claude wrote `api.js`, `ReportView.jsx`, `SavedReports.jsx`, the new
`App.jsx` and the styles, ran build and lint, and tested the page in a browser. I chose how to commit
and push, ran everything on my own Mac and took the screenshot for the report.

### What I liked
- It checks its own work: it ran `npm run build`, `npm run lint` and clicked through the page in a
  browser (errors 422 and 502, duplicates, Copy as Markdown) before saying it was done.
- It works on its own: it read the backend code first, so it used the real API and field names, and it
  found small things itself, for example that the time from the API comes without a time zone.
- It is fast: the frontend part was ready and tested in less than an hour.

### Where it failed
Overall the work went well for me. The problems were with my computer, not with the frontend code:
my Mac has only Python 3.15, and the backend crashed. Claude first made two wrong guesses about the
cause, and only the crash trace (`python -X faulthandler`) showed the real problem in SQLAlchemy
(DECISIONS.md, item 8). It also could not push to GitHub from its own environment, so I pushed myself.

### What I would do differently
I would keep the same way of working: give the agent one clear task, let it check its work, and then
run it myself on my own computer.

