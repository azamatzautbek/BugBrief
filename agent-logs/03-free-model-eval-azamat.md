# Session 03 — free models through OpenRouter, debugging the evaluation (Claude)

Date: 19–20 Dec 2026 · Member: Zautbek Azamat · Tool: Claude (same agent session as 01, later part).
Summary of the session; the member exports the full conversation from the Claude app.

## Why
To run the evaluation with Claude we needed the Claude API, which is billed separately from a Claude
subscription (minimum top-up $5). We have no budget, and the course does not require a paid tool. I asked
the agent to explain the difference, and we chose free models on OpenRouter (DECISIONS.md D9).

## What happened, in order
1. The agent wrote `app/analyzers/openrouter.py`: OpenAI-compatible function calling with the same
   system prompt, the same forced `submit_bug_report` tool and the same Pydantic validation + retry.
   7 tests with a mock HTTP transport. I ran the evaluation on my laptop with my own key.
2. **Run 1:** all 18 cases failed — HTTP 400 "DEGRADED function cannot be invoked". The default model
   (`nvidia/nemotron-3-ultra-550b-a55b:free`) came from a list two weeks old and its provider was down.
   The run still used 18 of the 50 free daily requests.
   → Fix: a fallback list of models, and the evaluation stops after 3 failures.
3. **Run 2:** Google Gemma free models answered "temporarily rate-limited upstream" (429), and the code
   waited 5+10+15 s before every switch. I stopped it with Ctrl+C.
   → Fix: an upstream 429 switches to the next model at once; 3.5 s pause between cases.
4. **Run 3:** `recursive/flint-v1.1:free` answered 6 of the first 10 cases, but slowly (60–100 s) and often
   wrote JSON as text instead of calling the tool. One case (b04) failed on *every* model.
   From the log the agent found its own bug: it sent broken tool JSON back in the history, providers
   rejected that with 400, and the code thought each model was down. `particle-1` had become paid-only.
   → Fix: broken JSON is never echoed back; JSON written as text is accepted (still validated);
   `particle-1` removed; progress saved after each case. 36 tests pass.
5. Updated the report (OpenRouter section, Darkhan's React screenshot, 36 tests) and DECISIONS.md.

## What I checked / decided
- Chose the free path instead of paying, after reading the comparison the agent prepared.
- Ran every evaluation myself and sent the agent the real terminal logs — the agent could not reach
  the API from its environment, so every fix was based on my logs.
- Did not accept a result with errors as "the LLM score": the numbers are written only after a full run.
- Accidentally pasted my API key into the chat; the agent told me to revoke it and create a new one.
