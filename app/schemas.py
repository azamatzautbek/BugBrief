"""Pydantic models shared by the API, the analyzers and the evaluation."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# The information a good bug report must contain. The AI marks each one that is missing.
REQUIRED_FIELDS: list[str] = [
    "steps_to_reproduce",
    "expected_result",
    "actual_result",
    "environment",
    "frequency",
    "error_details",
]

FieldName = Literal[
    "steps_to_reproduce",
    "expected_result",
    "actual_result",
    "environment",
    "frequency",
    "error_details",
]
Severity = Literal["critical", "high", "medium", "low"]
SEVERITY_ORDER: list[str] = ["low", "medium", "high", "critical"]


class AnalyzeRequest(BaseModel):
    description: str = Field(min_length=10, max_length=5000)

    @field_validator("description")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("description is empty")
        return v.strip()


class BugReport(BaseModel):
    title: str = Field(max_length=120)
    summary: str
    steps_to_reproduce: list[str] = Field(default_factory=list)
    expected_result: str | None = None
    actual_result: str | None = None
    environment: str | None = None
    frequency: str | None = None
    error_details: str | None = None
    severity: Severity
    severity_reason: str
    missing_info: list[FieldName] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("missing_info")
    @classmethod
    def unique_missing(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class DuplicateCandidate(BaseModel):
    id: int
    title: str
    similarity: float


class AnalyzeResponse(BaseModel):
    id: int
    analyzer: str
    report: BugReport
    duplicates: list[DuplicateCandidate] = Field(default_factory=list)
    created_at: datetime


class ReportListItem(BaseModel):
    id: int
    title: str
    severity: str
    analyzer: str
    created_at: datetime
