# DECISIONS

## D1. Structured output through a forced tool call
**Decision:** Claude answers by calling `submit_bug_report`, whose input schema is generated from the
Pydantic `BugReport` model (`tool_choice = {"type": "tool"}`), at temperature 0.
**Why:** asking for "JSON in the answer" gives text around the JSON and broken quotes. With one schema
for the tool, the API, the DB and the tests, a change in the model is a change in one place.

## D2. Validation + one retry
If the tool input fails Pydantic validation (for example a severity value that is not in the list),
we send the validation error back as a `tool_result` with `is_error: true` and ask again, once.
After a second failure the API returns **502** instead of saving a broken report. Covered by tests.

## D3. Rule-based baseline
We kept a regex/keyword analyzer. It lets the app and the tests run without a key, and it is the
baseline the evaluation compares against: if Claude were not clearly better, the AI feature would not
be worth its cost.

## D4. Duplicates with hand-written TF-IDF, not embeddings
Embeddings would need a second API or a large local model. For short bug texts TF-IDF is enough for an
MVP and has no cost. **Threshold:** with 0.35 the evaluation found only 1 of 2 duplicate pairs
("profile photo upload is broken" vs "upload a profile picture…" share few words). At 0.20–0.25 both
pairs are found with no false alarm, at 0.15 one false alarm appears. We set **0.25**.
Honest limitation: the threshold was chosen on the same 18 cases we evaluate on, so the duplicate score
is optimistic; TF-IDF still cannot see synonyms ("photo" vs "picture"). Next step would be embeddings.

## D5. SQLite by default, PostgreSQL by `DATABASE_URL`
The README must work on a clean machine without installing a database server.

## D6. Static page served by FastAPI (plus the React frontend)
The React frontend lives in `frontend/`. The backend also serves a small static page so the README demo needs no Node build step. One `index.html`, `app.js`, `style.css`. All user text is inserted with
`textContent` to avoid HTML injection.

## D7. Tool choice (recorded switch)
The proposal planned OpenAI Codex. For the backend the main agent was **Claude** (an agentic session
that planned, wrote, ran and fixed the code and the tests in the repository). Reason: the same vendor as
the model in the product, and it ran the tests itself after each change.
The React frontend in `frontend/` was started before the backend; the backend allows CORS for its Vite dev
server so both frontends use the same API.

## D9. Free model through OpenRouter instead of the paid Claude API
**Decision:** for the evaluation and the demo we use a free model on OpenRouter
(a fallback list in `OPENROUTER_MODEL`, first `google/gemma-4-31b-it:free`; all of them list tool calling). The Claude analyzer
stays in the code and works with `ANTHROPIC_API_KEY`.
**Why:** the Claude API is billed separately from a Claude chat subscription (minimum top-up $5) and our
team has no budget; the course does not require a paid tool. OpenRouter is OpenAI-compatible with
function calling, so the design did not change: the same system prompt, the same forced tool with the
`BugReport` schema, the same Pydantic validation and one retry.
**Why a fixed model and not `openrouter/free`:** that router picks a random free model for every request,
so the evaluation would mix several models and could not be repeated. Each result row in
`eval/results/openrouter.json` records which model really answered.
**Trade-offs:** free models are weaker and less stable than Claude, have limits (≈20/min, 50/day) and can
disappear from the free list; the analyzer retries on HTTP 429 and the model is set in `.env`.

## Where the agent was wrong and how we noticed
1. **Regex word boundary bug.** The agent wrote the severity rule `\b(crash|freez)\b`. It does not match
   "crashes" or "freezes". We noticed because the agent's own test
   `test_severity_rules` failed ("the app crashes…" was rated *medium*). Fixed to `crash\w*`, `freez\w*`.
2. **Assuming it can measure Claude.** The agent's sandbox has no API key and no access to
   api.anthropic.com, so it could not run `--analyzer claude`. The Claude numbers in the report must be
   produced by us locally with our key — we did not accept placeholder numbers.
3. **Dataset labels are judgement calls.** The agent proposed the first labels; for example it first marked
   steps and expected result as missing for "nobody can log in since the last deploy…", then removed them
   because the steps are obvious. Both team members re-checked every label (rule 7 in AGENTS.md).
4. **A claim it did not check.** While writing D4 the agent first wrote that lowering the threshold to 0.2
   "also gives false alarms". When we ran the threshold sweep (0.15 / 0.2 / 0.25 / 0.35) it turned out
   0.2 gives none. Lesson: ask the agent to run the experiment before writing the conclusion.
5. **It did not know the repository.** The agent first built the project in its own folder with its own
   static page. Only when it cloned our GitHub repository it saw that `frontend/` (React) already existed.
   I decided to keep the React frontend and add the backend next to it, with CORS for the Vite dev server.
6. **Layout bug it found itself.** Long example texts in the dropdown pushed the button outside the card.
   The agent saw it on its own screenshot and fixed it with `min-width: 0` on the select.

7. **A free model chosen from an old list.** The agent picked `nvidia/nemotron-3-ultra-550b-a55b:free` from a
   list checked two weeks earlier. On the first real run every request failed with HTTP 400
   "DEGRADED function cannot be invoked" (the Nvidia provider was down), and the evaluation printed
   valid rate 0.0 for all 18 cases — it also used 18 of our 50 free daily requests. Fixes:
   `OPENROUTER_MODEL` is now a fallback list (the next model is tried when a provider is down), and the
   evaluation stops after the first 3 failures instead of burning the quota.
   On the second run the Google Gemma free models answered "temporarily rate-limited upstream" (429), and
   the agent's code waited 5+10+15 s before trying the next model. Now an upstream 429 switches to the next
   model at once (only our own 20/min limit is waited for), the list has 7 models with `openrouter/free`
   as the last resort, and the evaluation waits 3.5 s between cases. Because the last resort can be a
   random model, every result row records `answered_by`, and the summary lists which models answered.
   Third run: `recursive/flint-v1.1:free` answered (6 of the first 10 cases) but slowly (60–100 s) and often
   wrote the JSON as plain text instead of calling the tool. Worse, a bug in the agent's retry: when the
   tool arguments were broken JSON, it echoed them back in the history, providers rejected that with
   HTTP 400 and the code treated it as "model down" and walked through all models. Fixes: broken tool JSON
   is never echoed back; JSON written as text is accepted (outermost `{...}` + `json.loads`, still validated
   by Pydantic; counted in `json_as_text_fallbacks`); the paid-only `particle-1` was removed; progress is
   saved after each case.
   Fourth run (20 Dec): Flint still failed about half of the cases — it answered in prose instead of calling
   the tool, even after a retry. Fix: when there is no usable tool call, the next attempt does not send
   tools at all but asks for one JSON object (`response_format: json_object`, the schema in the system
   prompt), and there are now 2 retries. The answer still goes through `BugReport.model_validate`.

8. **Python 3.15 crash: two wrong guesses (frontend session, Darkhan).** On Darkhan's Mac the backend
   started, but Python crashed ("Python quit unexpectedly") on the first request from the React page. The
   agent first guessed that uvicorn's optional native parts (uvloop, httptools, watchfiles) were the cause
   and suggested `--loop asyncio --http h11`: the server still crashed on the first database query. Then it
   suggested `DISABLE_SQLALCHEMY_CEXT_RUNTIME=1`, which SQLAlchemy 2.1 ignores: it crashed again. Only
   `python -X faulthandler` showed the real place: a segmentation fault in SQLAlchemy's compiled Cython
   module `sql/_cache_key_cy` built for Python 3.15 (the only Python installed on that Mac). Workaround on
   that machine: the `*_cy*.so` files were moved out of the venv, SQLAlchemy then uses its pure-Python code
   and everything works. Lessons: get the crash trace before guessing; the README says "Python 3.11+", but
   the project is tested on 3.12/3.13 and very new Python versions can break compiled dependencies.

8. **The word "null" as a value.** While checking the app on our laptop through the React frontend, the
   report showed `null` as text in "Expected result", "Environment" and other fields: the free model
   wrote the string "null" instead of JSON null, and our schema accepted it as a normal value. Found by
   looking at the real UI, not by tests. Fix: a Pydantic validator turns "null", "none", "n/a" and similar
   words into an empty field; test `test_null_word_becomes_empty_field`.

## D8. Clean commit history
One early commit was made from a laptop where git was configured with a different GitHub account. We
rewrote its author to `azamatzautbek` and force-pushed, so the history shows only the team's accounts.

## Evaluation results
See `eval/results/summary.md`. Baseline (rule-based): missing-info F1 0.794 (precision 0.675,
recall 0.963), exact set 0.278, severity accuracy 0.611 (0.833 within one level).
The baseline finds almost every missing field but also flags many fields that are present
(for example `actual_result` precision 0.1): the keywords cannot tell "it shows a blank page" is an
actual result. This is exactly where the LLM should help.
**LLM (free OpenRouter, run on 20 Dec):** all valid answers came from `recursive/flint-v1.1:free`.

| analyzer | valid | missing F1 | severity acc |
|---|---|---|---|
| baseline, all 18 cases | 1.000 | 0.794 | 0.611 |
| LLM, all 18 cases (a failure counts as wrong) | 0.722 | 0.815 | 0.667 |
| baseline, the 13 cases the LLM answered | — | 0.854 | 0.615 |
| LLM, the same 13 cases | — | 0.889 | **0.923** |

When it answers, the LLM is clearly better on severity (it found 3 of the 4 critical bugs, the baseline 0;
the 4th critical case is one the LLM did not answer) and a bit better on missing info (fewer false alarms).
But the free model failed in 5 of 18 cases (empty answer / no tool call after 2 retries) and took about
95 s per report. It over-flags `steps_to_reproduce` (precision 0.583). Claude was not measured (no budget);
a stronger model would probably fix reliability, but that is a hypothesis, not a result.
