import pytest
from fastapi.testclient import TestClient

from app.analyzers.base import AnalyzerError
from app.analyzers.baseline import BaselineAnalyzer
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(analyzer=BaselineAnalyzer(), database_url=f"sqlite:///{tmp_path}/test.db")
    return TestClient(app)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "analyzer": "baseline"}


def test_analyze_saves_and_lists(client):
    r = client.post("/api/analyze", json={"description": "the app crashes on android when i rotate the phone"})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == 1 and body["report"]["severity"] == "high"
    items = client.get("/api/reports").json()
    assert len(items) == 1 and items[0]["id"] == 1
    assert client.get("/api/reports/1").json()["description"].startswith("the app crashes")


def test_markdown_export(client):
    client.post("/api/analyze", json={"description": "profile photo upload is broken"})
    md = client.get("/api/reports/1/markdown").text
    assert md.startswith("# [BUG-1]") and "## Questions for the reporter" in md


def test_duplicate_warning(client):
    client.post("/api/analyze", json={"description": "clicking save on the course edit page shows a 500 error"})
    r = client.post("/api/analyze", json={"description": "course edit page save shows 500 error"}).json()
    assert r["duplicates"] and r["duplicates"][0]["id"] == 1


@pytest.mark.parametrize("bad", ["", "short", "   " * 10])
def test_validation_errors(client, bad):
    assert client.post("/api/analyze", json={"description": bad}).status_code == 422


def test_unknown_report_404(client):
    assert client.get("/api/reports/999").status_code == 404


def test_analyzer_failure_returns_502(tmp_path):
    class Broken:
        name = "broken"

        def analyze(self, d):
            raise AnalyzerError("model is down")

    c = TestClient(create_app(analyzer=Broken(), database_url=f"sqlite:///{tmp_path}/t.db"))
    r = c.post("/api/analyze", json={"description": "something is wrong here"})
    assert r.status_code == 502 and "model is down" in r.json()["detail"]


def test_index_page(client):
    assert "BugBrief" in client.get("/").text
