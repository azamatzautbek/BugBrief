"""BugBrief FastAPI application."""
import json
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app.analyzers.base import Analyzer, AnalyzerError
from app.analyzers.baseline import BaselineAnalyzer
from app.config import get_settings
from app.db import ReportRow, make_sessionmaker
from app.duplicates import find_duplicates
from app.schemas import AnalyzeRequest, AnalyzeResponse, BugReport, DuplicateCandidate, ReportListItem

logging.basicConfig(level=logging.INFO)
STATIC_DIR = Path(__file__).parent / "static"


def build_analyzer() -> Analyzer:
    s = get_settings()
    if s.analyzer == "claude":
        from app.analyzers.claude import ClaudeAnalyzer
        return ClaudeAnalyzer(api_key=s.anthropic_api_key, model=s.model)
    if s.analyzer == "openrouter":
        from app.analyzers.openrouter import OpenRouterAnalyzer
        return OpenRouterAnalyzer(api_key=s.openrouter_api_key, model=s.openrouter_model)
    return BaselineAnalyzer()


def to_markdown(rid: int, r: BugReport) -> str:
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(r.steps_to_reproduce, 1)) or "_missing_"
    lines = [
        f"# [BUG-{rid}] {r.title}", "",
        f"**Severity:** {r.severity} — {r.severity_reason}", "",
        "## Summary", r.summary, "",
        "## Steps to reproduce", steps, "",
        "## Expected result", r.expected_result or "_missing_", "",
        "## Actual result", r.actual_result or "_missing_", "",
        "## Environment", r.environment or "_missing_", "",
        "## Frequency", r.frequency or "_missing_", "",
        "## Error details", r.error_details or "_missing_", "",
    ]
    if r.follow_up_questions:
        lines += ["## Questions for the reporter"] + [f"- [ ] {q}" for q in r.follow_up_questions]
    return "\n".join(lines) + "\n"


def create_app(analyzer: Analyzer | None = None, database_url: str | None = None) -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="BugBrief", version="1.0.0",
                  description="AI assistant that turns rough bug descriptions into structured tickets.")
    app.state.analyzer = analyzer or build_analyzer()
    # The React dev server (frontend/, Vite on port 5173) calls the API from another origin.
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    SessionLocal = make_sessionmaker(database_url or settings.database_url)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "analyzer": app.state.analyzer.name}

    @app.post("/api/analyze", response_model=AnalyzeResponse)
    def analyze(req: AnalyzeRequest):
        try:
            report = app.state.analyzer.analyze(req.description)
        except AnalyzerError as e:
            raise HTTPException(status_code=502, detail=str(e))
        with SessionLocal() as db:
            existing = [(r.id, r.title, r.description) for r in db.scalars(select(ReportRow)).all()]
            dups = find_duplicates(req.description, existing, settings.duplicate_threshold)
            row = ReportRow(description=req.description, title=report.title, severity=report.severity,
                            analyzer=app.state.analyzer.name, report_json=report.model_dump_json())
            db.add(row)
            db.commit()
            db.refresh(row)
        return AnalyzeResponse(
            id=row.id, analyzer=row.analyzer, report=report, created_at=row.created_at,
            duplicates=[DuplicateCandidate(id=i, title=t, similarity=s) for i, t, s in dups],
        )

    @app.get("/api/reports", response_model=list[ReportListItem])
    def list_reports():
        with SessionLocal() as db:
            rows = db.scalars(select(ReportRow).order_by(ReportRow.id.desc())).all()
            return [ReportListItem(id=r.id, title=r.title, severity=r.severity, analyzer=r.analyzer,
                                   created_at=r.created_at) for r in rows]

    def _get(rid: int) -> ReportRow:
        with SessionLocal() as db:
            row = db.get(ReportRow, rid)
        if row is None:
            raise HTTPException(status_code=404, detail="report not found")
        return row

    @app.get("/api/reports/{rid}")
    def get_report(rid: int):
        row = _get(rid)
        return {"id": row.id, "description": row.description, "analyzer": row.analyzer,
                "created_at": row.created_at, "report": json.loads(row.report_json)}

    @app.get("/api/reports/{rid}/markdown", response_class=PlainTextResponse)
    def get_markdown(rid: int):
        row = _get(rid)
        return to_markdown(row.id, BugReport.model_validate_json(row.report_json))

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


app = create_app()
