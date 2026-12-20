"""Tests for OpenRouterAnalyzer with a fake HTTP transport (no network, no key)."""
import json

import httpx
import pytest

from app.analyzers.base import AnalyzerError
from app.analyzers.claude import TOOL_NAME
from app.analyzers.openrouter import OpenRouterAnalyzer
from tests.test_claude_analyzer import VALID


def completion(args, model="test/free-model"):
    return {"model": model, "choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": TOOL_NAME, "arguments": json.dumps(args)}}]}}]}


def make(responses):
    """responses: list of (status, json_body). Returns analyzer and the list of sent bodies."""
    sent, queue = [], list(responses)

    def handler(request: httpx.Request):
        sent.append(json.loads(request.content))
        status, body = queue.pop(0)
        return httpx.Response(status, json=body, headers={"Retry-After": "0"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenRouterAnalyzer(api_key="test", model="test/free-model", client=client), sent


def test_valid_tool_call_is_parsed():
    a, sent = make([(200, completion(VALID))])
    rep = a.analyze("save gives 500 error")
    assert rep.severity == "high"
    assert sent[0]["tool_choice"]["function"]["name"] == TOOL_NAME
    assert sent[0]["temperature"] == 0
    assert a.last_model == "test/free-model"


def test_invalid_then_valid_retries_with_tool_message():
    a, sent = make([(200, completion(dict(VALID, severity="urgent"))), (200, completion(VALID))])
    assert a.analyze("save gives 500 error").severity == "high"
    assert sent[1]["messages"][-1]["role"] == "tool"


def test_no_tool_call_then_tool_call():
    no_tool = {"model": "m", "choices": [{"message": {"role": "assistant", "content": "Here is the report..."}}]}
    a, sent = make([(200, no_tool), (200, completion(VALID))])
    assert a.analyze("save gives 500 error").title.startswith("500")
    assert sent[1]["messages"][-1]["role"] == "user"
    # second attempt uses JSON mode instead of tools
    assert "tools" not in sent[1] and sent[1]["response_format"] == {"type": "json_object"}


def test_rate_limit_is_retried():
    a, _ = make([(429, {"error": "slow down"}), (200, completion(VALID))])
    assert a.analyze("save gives 500 error").severity == "high"


def test_http_error_raises():
    a, _ = make([(401, {"error": "bad key"})])
    with pytest.raises(AnalyzerError, match="401"):
        a.analyze("save gives 500 error")


def test_invalid_every_time_raises():
    bad = completion(dict(VALID, severity="urgent"))
    a, _ = make([(200, bad), (200, bad), (200, bad)])
    with pytest.raises(AnalyzerError):
        a.analyze("save gives 500 error")


def test_missing_key_raises():
    with pytest.raises(AnalyzerError):
        OpenRouterAnalyzer(api_key=None, model="m")


def test_fallback_to_next_model_when_provider_is_down():
    down = {"error": {"message": "Provider returned error", "code": 400}}
    sent, queue = [], [(400, down), (200, completion(VALID, model="b/second:free"))]

    def handler(request):
        sent.append(json.loads(request.content))
        status, body = queue.pop(0)
        return httpx.Response(status, json=body)

    a = OpenRouterAnalyzer(api_key="k", model="a/first:free, b/second:free",
                           client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert a.analyze("save gives 500 error").severity == "high"
    assert [s["model"] for s in sent] == ["a/first:free", "b/second:free"]
    assert a.model == "b/second:free" and a.models[0] == "b/second:free"


def test_all_models_down_raises():
    down = {"error": {"message": "Provider returned error"}}
    a, _ = make([(400, down)])
    with pytest.raises(AnalyzerError, match="No free model"):
        a.analyze("save gives 500 error")


def test_upstream_429_switches_model_without_waiting():
    busy = {"error": {"message": "Provider returned error", "code": 429,
                      "metadata": {"raw": "temporarily rate-limited upstream"}}}
    sent, queue = [], [(429, busy), (200, completion(VALID, model="b/second:free"))]

    def handler(request):
        sent.append(json.loads(request.content))
        status, body = queue.pop(0)
        return httpx.Response(status, json=body, headers={"Retry-After": "60"})

    a = OpenRouterAnalyzer(api_key="k", model="a/first:free,b/second:free",
                           client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert a.analyze("save gives 500 error").severity == "high"
    assert len(sent) == 2


def test_json_as_text_is_accepted():
    text = {"model": "m", "choices": [{"message": {"role": "assistant",
            "content": "Here is the report:\n```json\n" + json.dumps(VALID) + "\n```"}}]}
    a, sent = make([(200, text)])
    assert a.analyze("save gives 500 error").severity == "high"
    assert a.text_fallbacks == 1 and len(sent) == 1


def test_broken_tool_json_is_not_echoed_back():
    broken = {"model": "m", "choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "c1", "type": "function", "function": {"name": TOOL_NAME, "arguments": '{"title": "x'}}]}}]}
    a, sent = make([(200, broken), (200, completion(VALID))])
    assert a.analyze("save gives 500 error").severity == "high"
    assert all("tool_calls" not in m for m in sent[1]["messages"])
    assert sent[1]["messages"][-1]["role"] == "user"


def test_json_mode_answer_after_no_tool_call():
    no_tool = {"model": "m", "choices": [{"message": {"role": "assistant", "content": "I think the bug is..."}}]}
    as_json = {"model": "m", "choices": [{"message": {"role": "assistant", "content": json.dumps(VALID)}}]}
    a, sent = make([(200, no_tool), (200, as_json)])
    assert a.analyze("save gives 500 error").severity == "high"
    assert "JSON schema" in sent[1]["messages"][0]["content"]
