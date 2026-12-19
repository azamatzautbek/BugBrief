from typing import Protocol

from app.schemas import BugReport


class AnalyzerError(Exception):
    """Raised when an analyzer cannot produce a valid report."""


class Analyzer(Protocol):
    name: str

    def analyze(self, description: str) -> BugReport: ...
