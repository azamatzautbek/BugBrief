"""OpenRouter analyzer: the same task as ClaudeAnalyzer, but through a free model on OpenRouter.

We switched to it because the team has no budget for the Claude API (see DECISIONS.md D9).
OpenRouter has an OpenAI-compatible chat completions API with function calling, so the design
is the same: one forced tool whose parameters are the BugReport JSON schema, Pydantic
validation, and one retry with the validation error.
"""
import json
import logging
import time

import httpx
from pydantic import ValidationError

from app.analyzers.base import AnalyzerError
from app.analyzers.claude import SYSTEM_PROMPT, TOOL_NAME, _tool_schema
from app.schemas import BugReport

log = logging.getLogger(__name__)
API_URL = "https://openrouter.ai/api/v1/chat/completions"


class _BadJson(AnalyzerError):
    """The model called the tool but the arguments are broken JSON."""


class _ProviderDown(Exception):
    """The chosen free model / provider cannot answer now (try another model)."""


class OpenRouterAnalyzer:
    name = "openrouter"

    def __init__(self, api_key: str | None, model: str, client: httpx.Client | None = None,
                 max_retries: int = 2, rate_limit_retries: int = 3):
        if not api_key and client is None:
            raise AnalyzerError("OPENROUTER_API_KEY is not set")
        self.api_key = api_key
        # OPENROUTER_MODEL may list several models separated by commas: if a free provider is down
        # ("DEGRADED", 404, 5xx) we try the next one. The first model that works is kept.
        self.models = [m.strip() for m in model.split(",") if m.strip()]
        self.model = self.models[0]
        self.client = client or httpx.Client(timeout=90)
        self.max_retries = max_retries
        self.rate_limit_retries = rate_limit_retries
        self.last_model: str | None = None  # the model that really answered (logged in the evaluation)
        self.text_fallbacks = 0  # how many answers came as JSON text instead of a tool call

    def _post(self, messages: list[dict], json_mode: bool = False) -> dict:
        errors = []
        for model in list(self.models):
            try:
                data = self._post_one(model, messages, json_mode)
            except _ProviderDown as e:
                errors.append(f"{model}: {e}")
                log.warning("Model %s is not available, trying the next one: %s", model, e)
                self.models.remove(model)
                self.models.append(model)  # move it to the end of the list
                continue
            self.model = model
            return data
        raise AnalyzerError("No free model is available right now: " + " | ".join(errors))

    def _post_one(self, model: str, messages: list[dict], json_mode: bool = False) -> dict:
        body = {
            "model": model,
            "temperature": 0,
            "max_tokens": 2000,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
        }
        if json_mode:
            # Fallback for weak free models that do not call tools: ask for one JSON object instead.
            body["messages"][0] = {"role": "system", "content": SYSTEM_PROMPT.replace(
                "Always answer by calling the submit_bug_report tool.",
                "Answer with ONE JSON object only (no text, no markdown) that matches this JSON schema:\n"
                + json.dumps(_tool_schema(), separators=(",", ":")))}
            body["response_format"] = {"type": "json_object"}
        else:
            body["tools"] = [{"type": "function", "function": {
                "name": TOOL_NAME, "description": "Submit the structured bug report.",
                "parameters": _tool_schema()}}]
            body["tool_choice"] = {"type": "function", "function": {"name": TOOL_NAME}}
        headers = {"Authorization": f"Bearer {self.api_key}", "X-Title": "BugBrief"}
        for attempt in range(self.rate_limit_retries + 1):
            try:
                r = self.client.post(API_URL, json=body, headers=headers)
            except httpx.HTTPError as e:
                raise AnalyzerError(f"OpenRouter request failed: {e}") from e
            if r.status_code == 429 and ("Provider returned error" in r.text or "upstream" in r.text):
                # This free model is overloaded at its provider: do not wait, try the next model.
                raise _ProviderDown(f"429 upstream: {model} is busy")
            if r.status_code == 429 and attempt < self.rate_limit_retries:
                wait = float(r.headers.get("Retry-After", 5 * (attempt + 1)))
                log.warning("OpenRouter rate limit, waiting %.0fs", wait)
                time.sleep(wait)
                continue
            if r.status_code in (401, 402, 403):
                raise AnalyzerError(f"OpenRouter returned {r.status_code} (check the API key): {r.text[:300]}")
            if r.status_code != 200:
                raise _ProviderDown(f"{r.status_code} {r.text[:200]}")
            data = r.json()
            if "error" in data:
                raise _ProviderDown(str(data["error"])[:200])
            self.last_model = data.get("model")
            return data
        raise AnalyzerError("OpenRouter rate limit: too many retries")

    @staticmethod
    def _json_from_text(text: str) -> dict | None:
        """Fallback for weak free models that write the JSON as text instead of calling the tool.
        No regex: take the outermost {...} and let json.loads decide. Pydantic still validates it."""
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            obj = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
        if isinstance(obj, dict) and isinstance(obj.get("arguments"), dict):  # {"name":..., "arguments": {...}}
            obj = obj["arguments"]
        return obj if isinstance(obj, dict) else None

    def _extract(self, data: dict) -> tuple[dict, bool]:
        """Returns (arguments, from_tool_call)."""
        try:
            msg = data["choices"][0]["message"]
        except (KeyError, IndexError) as e:
            raise AnalyzerError("OpenRouter returned no message") from e
        for call in msg.get("tool_calls") or []:
            fn = call.get("function", {})
            if fn.get("name") == TOOL_NAME:
                try:
                    return json.loads(fn.get("arguments") or "{}"), True
                except json.JSONDecodeError as e:
                    raise _BadJson(f"Tool arguments are not valid JSON: {e}") from e
        args = self._json_from_text(msg.get("content") or "")
        if args is not None:
            self.text_fallbacks += 1
            return args, False
        snippet = (msg.get("content") or "").strip().replace("\n", " ")[:120]
        raise AnalyzerError(f"The model did not call the submit_bug_report tool (text: {snippet!r})")

    def analyze(self, description: str) -> BugReport:
        messages: list[dict] = [{"role": "user", "content": f"Bug description:\n<<<\n{description}\n>>>"}]
        last_error = ""
        json_mode = False
        for attempt in range(self.max_retries + 1):
            data = self._post(messages, json_mode)
            from_tool = False
            try:
                args, from_tool = self._extract(data)
                return BugReport.model_validate(args)
            except (ValidationError, AnalyzerError) as e:
                last_error = str(e)
                log.warning("Invalid report from %s (attempt %s): %s", self.model, attempt + 1, last_error)
                calls = (data.get("choices") or [{}])[0].get("message", {}).get("tool_calls") or []
                # Only echo the tool call back when its JSON is valid: providers reject a history that
                # contains broken tool arguments (HTTP 400), which looked like "model is down".
                if calls and from_tool and not isinstance(e, _BadJson):
                    messages += [
                        {"role": "assistant", "content": None, "tool_calls": calls},
                        {"role": "tool", "tool_call_id": calls[0].get("id", "call_0"),
                         "content": f"Validation failed, call the tool again with fixed JSON:\n{last_error}"},
                    ]
                else:
                    # No tool call or broken JSON: switch to JSON mode for the next attempt.
                    json_mode = True
                    messages.append({"role": "user", "content":
                                     f"Your answer could not be used ({last_error[:200]}). "
                                     "Answer again with one valid JSON object only."})
        raise AnalyzerError(f"The model returned an invalid report: {last_error}")
