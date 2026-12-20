"""Tests for ClaudeAnalyzer with a fake Anthropic client (no network, no API key)."""
from types import SimpleNamespace

import pytest

from app.analyzers.base import AnalyzerError
from app.analyzers.claude import TOOL_NAME, ClaudeAnalyzer

VALID = {
    "title": "500 error when saving course title",
    "summary": "Saving the course edit page returns a 500 error.",
    "steps_to_reproduce": ["Open course edit page", "Change title", "Click Save"],
    "expected_result": "Title is saved",
    "actual_result": "500 Internal Server Error",
    "environment": "Chrome 131, Windows 11, staging",
    "frequency": "Every time",
    "error_details": "500 Internal Server Error",
    "severity": "high",
    "severity_reason": "Users cannot save course changes.",
    "missing_info": [],
    "follow_up_questions": [],
}


def tool_response(data):
    return SimpleNamespace(content=[SimpleNamespace(type="tool_use", name=TOOL_NAME, id="tu_1", input=data)])


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def test_valid_response_is_parsed():
    client = FakeClient([tool_response(VALID)])
    rep = ClaudeAnalyzer(api_key=None, model="test-model", client=client).analyze("save gives 500")
    assert rep.severity == "high"
    assert rep.steps_to_reproduce[2] == "Click Save"
    call = client.calls[0]
    assert call["tool_choice"] == {"type": "tool", "name": TOOL_NAME}
    assert call["model"] == "test-model"
    assert "save gives 500" in call["messages"][0]["content"]


def test_invalid_then_valid_retries_once():
    bad = dict(VALID, severity="super-urgent")
    client = FakeClient([tool_response(bad), tool_response(VALID)])
    rep = ClaudeAnalyzer(api_key=None, model="m", client=client).analyze("save gives 500")
    assert rep.severity == "high"
    assert len(client.calls) == 2
    retry_msg = client.calls[1]["messages"][-1]["content"][0]
    assert retry_msg["type"] == "tool_result" and retry_msg["is_error"] is True


def test_invalid_twice_raises():
    bad = dict(VALID, severity="super-urgent")
    client = FakeClient([tool_response(bad), tool_response(bad)])
    with pytest.raises(AnalyzerError):
        ClaudeAnalyzer(api_key=None, model="m", client=client).analyze("save gives 500")


def test_no_tool_call_raises():
    client = FakeClient([SimpleNamespace(content=[SimpleNamespace(type="text", text="hi")])])
    with pytest.raises(AnalyzerError):
        ClaudeAnalyzer(api_key=None, model="m", client=client).analyze("save gives 500")


def test_missing_key_raises():
    with pytest.raises(AnalyzerError):
        ClaudeAnalyzer(api_key=None, model="m")


def test_duplicate_missing_fields_are_removed():
    data = dict(VALID, missing_info=["frequency", "frequency"], follow_up_questions=["How often?"])
    rep = ClaudeAnalyzer(api_key=None, model="m", client=FakeClient([tool_response(data)])).analyze("x" * 20)
    assert rep.missing_info == ["frequency"]


def test_null_word_becomes_empty_field():
    data = dict(VALID, expected_result="null", environment="None", frequency="N/A",
                steps_to_reproduce=["null"])
    rep = ClaudeAnalyzer(api_key=None, model="m", client=FakeClient([tool_response(data)])).analyze("x" * 20)
    assert rep.expected_result is None and rep.environment is None and rep.frequency is None
    assert rep.steps_to_reproduce == []
    assert rep.actual_result == "500 Internal Server Error"
