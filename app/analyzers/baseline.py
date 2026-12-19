"""Rule-based baseline analyzer.

It uses keyword and regex rules only, no AI. We use it for two things:
1. the app still works without an API key (demo / tests);
2. the evaluation compares the Claude analyzer against this baseline.
"""
import re

from app.schemas import REQUIRED_FIELDS, BugReport

QUESTIONS = {
    "steps_to_reproduce": "What exact steps lead to the bug (page, button, input values)?",
    "expected_result": "What did you expect to happen instead?",
    "actual_result": "What actually happened on the screen?",
    "environment": "Which browser / OS / device and app version did you use?",
    "frequency": "Does it happen every time or only sometimes?",
    "error_details": "Was there an error message, status code or console log? Please paste it.",
}

PATTERNS = {
    "steps_to_reproduce": [
        r"(^|\n)\s*\d+[.)]\s+\S",           # numbered list
        r"\bsteps?\b",
        r"\b(first|then|after that|next)\b.*\b(click|press|open|go|enter|type|select|upload|submit)",
        r"\b(when|after) i (click|press|open|go|enter|type|select|upload|submit|log|sign|try|add|save|change)",
    ],
    "expected_result": [r"\bexpect", r"\bshould\b", r"\bsupposed to\b", r"\bnormally\b"],
    "actual_result": [
        r"\binstead\b", r"\bactual", r"\bbut (it|the|i|nothing)\b", r"\b(crash|freez|hang|stuck)",
        r"\bnothing happens\b", r"\bdoesn'?t (work|load|save|show|open)", r"\bis not (working|saved|shown)",
        r"\b(shows?|displays?|returns?|gets?) (an? )?(error|blank|empty|wrong|500|404)",
    ],
    "environment": [
        r"\b(chrome|firefox|safari|edge|opera)\b", r"\b(windows|macos|mac os|linux|ubuntu|android|ios|iphone)\b",
        r"\bv?\d+\.\d+(\.\d+)?\b", r"\b(version|build|staging|production|localhost)\b",
    ],
    "frequency": [
        r"\b(always|every time|each time|sometimes|randomly|intermittent|occasionally|once|twice|\d+ (out of|of) \d+)\b",
        r"\b(often|rarely|consistently|reproducible)\b",
    ],
    "error_details": [
        r"\b(exception|traceback|stack ?trace|errno)\b", r"\b[45]\d\d\b", r"\berror:", r"\"[^\"]{6,}\"",
        r"\bconsole\b", r"\b\w+Error\b",
    ],
}

CRITICAL = r"\b(data loss|lost (all|my)|deleted|security|password (is )?(shown|visible|leak)|anyone can|payment|charged twice|whole (app|site) (is )?down)\b"
HIGH = r"\b(crash\w*|cannot log ?in|can'?t log ?in|can'?t (save|submit|upload|register)|cannot (save|submit|upload|register)|500|blocks?|freez\w*|nobody can)\b"
LOW = r"\b(typo|spelling|color|colour|alignment|misaligned|font|icon|padding|margin|cosmetic|tooltip|dark mode)\b"


def _has(text: str, field: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE | re.MULTILINE) for p in PATTERNS[field])


def _severity(text: str) -> tuple[str, str]:
    t = text.lower()
    if re.search(CRITICAL, t):
        return "critical", "Mentions data loss, security or money."
    if re.search(HIGH, t):
        return "high", "A main feature is blocked or the app crashes."
    if re.search(LOW, t):
        return "low", "Looks like a cosmetic / UI issue."
    return "medium", "Default level: no strong keywords found."


def _title(text: str) -> str:
    first = re.split(r"[.!?\n]", text.strip(), maxsplit=1)[0].strip()
    return (first[:77] + "...") if len(first) > 80 else first or "Untitled bug"


class BaselineAnalyzer:
    name = "baseline"

    def analyze(self, description: str) -> BugReport:
        present = {f: _has(description, f) for f in REQUIRED_FIELDS}
        missing = [f for f in REQUIRED_FIELDS if not present[f]]
        steps = re.findall(r"(?:^|\n)\s*\d+[.)]\s+(.+)", description)
        severity, reason = _severity(description)
        return BugReport(
            title=_title(description),
            summary=description.strip()[:300],
            steps_to_reproduce=[s.strip() for s in steps],
            expected_result=None,
            actual_result=None,
            environment=None,
            frequency=None,
            error_details=None,
            severity=severity,
            severity_reason=reason,
            missing_info=missing,
            follow_up_questions=[QUESTIONS[f] for f in missing][:6],
        )
