# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Tiffany Yan
# Purpose: Test the web API the frontend calls (run_pipeline is mocked, so no Gemini calls).

import asyncio

import pytest
from fastapi.testclient import TestClient

import api

client = TestClient(api.app)


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Replace run_pipeline with a mock that records its arguments and returns `result`."""
    calls = []
    state = {"result": {"success": True, "steps": []}}

    async def run_pipeline(requirements, description=""):
        calls.append((requirements, description))
        if isinstance(state["result"], Exception):
            raise state["result"]
        return state["result"]

    monkeypatch.setattr(api, "run_pipeline", run_pipeline)
    return calls, state


def test_generate_success(fake_pipeline):
    """A successful run returns the pipeline result and passes both inputs through."""
    calls, _ = fake_pipeline

    response = client.post("/api/generate", json={"requirements": "- Store facts", "description": "A facts app"})

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert calls == [("- Store facts", "A facts app")]


def test_generate_description_is_optional(fake_pipeline):
    """Description defaults to an empty string."""
    calls, _ = fake_pipeline

    response = client.post("/api/generate", json={"requirements": "- Store facts"})

    assert response.status_code == 200
    assert calls == [("- Store facts", "")]


def test_failed_pipeline_still_returns_200(fake_pipeline):
    """An agent failure is a normal result for the UI, not a server error."""
    _, state = fake_pipeline
    state["result"] = {"success": False, "failed_agent": "coder", "error": "boom"}

    response = client.post("/api/generate", json={"requirements": "- Store facts"})

    assert response.status_code == 200
    assert response.json()["failed_agent"] == "coder"


@pytest.mark.parametrize("requirements", ["", "   \n  "])
def test_empty_requirements_rejected(fake_pipeline, requirements):
    """Empty requirements are rejected before any model is called."""
    calls, _ = fake_pipeline

    response = client.post("/api/generate", json={"requirements": requirements})

    assert response.status_code == 400
    assert calls == []


def test_missing_requirements_field_rejected(fake_pipeline):
    """A request without the requirements field fails validation."""
    response = client.post("/api/generate", json={"description": "A facts app"})

    assert response.status_code == 422


def test_crash_returns_500(fake_pipeline):
    """An unexpected exception becomes a 500 with the error message."""
    _, state = fake_pipeline
    state["result"] = RuntimeError("MCP server did not start")

    response = client.post("/api/generate", json={"requirements": "- Store facts"})

    assert response.status_code == 500
    assert "MCP server did not start" in response.json()["detail"]


def test_second_run_while_busy_returns_409(fake_pipeline, monkeypatch):
    """Only one run at a time, because runs share the workspace folder."""
    lock = asyncio.Lock()
    monkeypatch.setattr(api, "_run_lock", lock)
    asyncio.run(lock.acquire())  # simulate a run in progress

    response = client.post("/api/generate", json={"requirements": "- Store facts"})

    assert response.status_code == 409
    assert client.get("/api/health").json()["running"] is True


@pytest.mark.parametrize("key, expected", [("abc123", True), (None, False)])
def test_health_reports_api_key(monkeypatch, key, expected):
    """Health says whether GEMINI_API_KEY is set, without revealing it."""
    if key is None:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GEMINI_API_KEY", key)

    body = client.get("/api/health").json()

    assert body["api_key_set"] is expected
    assert key is None or key not in str(body)


def test_frontend_is_served():
    """The page is served at / from the same app, so no CORS setup is needed."""
    response = client.get("/")

    assert response.status_code == 200
    assert "Culture Facts AI Coder" in response.text
