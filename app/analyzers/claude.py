"""Claude analyzer: turns a rough bug description into a structured BugReport.

We force Claude to answer through a tool ("submit_bug_report") whose input schema is the
BugReport JSON schema. This gives us structured JSON instead of free text. The result is
validated with Pydantic; if validation fails we retry once and show Claude the error.
"""
import json
import logging

from pydantic import ValidationError

from app.analyzers.base import AnalyzerError
from app.schemas import REQUIRED_FIELDS, BugReport

log = logging.getLogger(__name__)

SYSTEM_PROMPT = f"""You are BugBrief, an assistant that helps student software teams write good bug reports.
You receive a rough bug description written by a student developer or QA tester.

Your job:
1. Rewrite it as a clear, structured bug report. Use ONLY facts that are in the description.
   Never invent steps, versions, browsers or error messages. If a fact is not given, leave the field null
   (or an empty list for steps) and list the field in missing_info.
2. missing_info: list every field from {REQUIRED_FIELDS} that the description does not give clearly enough
   for another developer to reproduce the bug.
   - steps_to_reproduce is missing if the reader could not repeat the actions.
   - expected_result is missing if the correct behaviour is not stated or obvious.
   - environment means browser/OS/device/app version or which environment (local, staging, prod).
   - frequency means how often it happens (always, sometimes, 1 of 5 tries...).
   - error_details means an error message, status code, log or screenshot description.
3. follow_up_questions: one short, specific question per missing field (max 6), written so the reporter
   can answer it quickly. Make the questions specific to this bug, not generic.
4. severity: critical (data loss, security, payments, whole app down), high (a main feature is blocked or
   the app crashes, no workaround), medium (a feature is wrong but there is a workaround),
   low (cosmetic, typo, layout). Explain the choice in severity_reason in one sentence.
5. title: short, max 80 characters, describes the symptom and where it happens.
The input may be in English, Russian or Kazakh. Always answer in English.
Always answer by calling the submit_bug_report tool."""

TOOL_NAME = "submit_bug_report"


def _tool_schema() -> dict:
    schema = BugReport.model_json_schema()
    schema.pop("title", None)
    return schema


class ClaudeAnalyzer:
    name = "claude"

    def __init__(self, api_key: str | None, model: str, client=None, max_retries: int = 1):
        if client is None:
            if not api_key:
                raise AnalyzerError("ANTHROPIC_API_KEY is not set")
            import anthropic  # imported here so tests do not need a key

            client = anthropic.Anthropic(api_key=api_key)
        self.client = client
        self.model = model
        self.max_retries = max_retries

    def _call(self, messages: list[dict]):
        return self.client.messages.create(
            model=self.model,
            max_tokens=1500,
            temperature=0,
            system=SYSTEM_PROMPT,
            tools=[{
                "name": TOOL_NAME,
                "description": "Submit the structured bug report.",
                "input_schema": _tool_schema(),
            }],
            tool_choice={"type": "tool", "name": TOOL_NAME},
            messages=messages,
        )

    @staticmethod
    def _extract(response) -> tuple[dict, str]:
        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == TOOL_NAME:
                return block.input, block.id
        raise AnalyzerError("Claude did not call the submit_bug_report tool")

    def analyze(self, description: str) -> BugReport:
        messages: list[dict] = [{"role": "user", "content": f"Bug description:\n<<<\n{description}\n>>>"}]
        last_error = ""
        for attempt in range(self.max_retries + 1):
            response = self._call(messages)
            data, tool_id = self._extract(response)
            try:
                return BugReport.model_validate(data)
            except ValidationError as e:
                last_error = str(e)
                log.warning("Invalid report from Claude (attempt %s): %s", attempt + 1, last_error)
                # Show Claude its own answer and the validation error, ask it to fix it.
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "is_error": True,
                        "content": f"Validation failed, call the tool again with fixed JSON:\n{last_error}",
                    }]},
                ]
        raise AnalyzerError(f"Claude returned an invalid report: {last_error}")


def report_to_json(report: BugReport) -> str:
    return json.dumps(report.model_dump(), ensure_ascii=False)
