# REFLECTION

> Draft. Each member rewrites it in their own words before v1.0 — the defense asks about *your*
> experience. Lines with `_..._` must be filled in.

## What we delegated to the agent
Almost all first versions of the code: the schema, both analyzers, the API, the database layer, the
test suite and the evaluation script, and first drafts of the documentation. We kept for ourselves:
the problem and the scope (proposal), the list of six required fields, the labels in the dataset
(checked by both of us), the severity definitions, and the final review of every file.

## Where the agent helped most
- Boilerplate that is boring but easy to get wrong: FastAPI routes, SQLAlchemy models, pytest fixtures
  with a temporary database, a fake Anthropic client for tests.
- It ran the tests after each change and fixed its own failures without being asked.
- It proposed using a forced tool call for structured output, which removed all JSON-parsing problems.

## Where the agent failed
- A regex bug (`\bcrash\b` does not match "crashes") — caught only because there was a test.
- It wrote a conclusion about the duplicate threshold before running the experiment; the numbers said
  the opposite. Now we ask it to *run first, write second*.
- It cannot test the real Claude calls in its sandbox (no key, no network), so "all tests pass" does not
  mean the prompt is good. The prompt quality is only visible in the evaluation that we run ourselves.
- Dataset labels are judgement calls; the agent would happily label in a way that makes its own system
  look good, so AGENTS.md forbids changing labels without us.
- _Azamat: add your own example._
- _Darkhan: add your own example from the frontend._

## What we would do differently
- Write the evaluation set in week 1, before the prompt, so the prompt is not tuned on the same cases.
  (Our duplicate threshold was chosen on the test set — the result is optimistic.)
- Have a second, held-out set of 10 cases for the final numbers.
- Use embeddings for duplicates instead of TF-IDF.
- Keep agent sessions shorter, one task per session, so the logs are easier to read.

## What we think of the tools
- Claude: _paid or free for you, what it cost, what you liked / did not like._
- OpenAI Codex: _Darkhan / Azamat: your experience, plan, limits._
- Overall: the agent makes a working first version very fast, but it is confident even when it is wrong.
  The value comes from tests, an evaluation set and reading the diff — not from trusting the output.
