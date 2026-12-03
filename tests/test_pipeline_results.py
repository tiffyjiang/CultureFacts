# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Tiffany Yan
# Purpose: Test the extra results run_pipeline() returns for the GUI
#          (steps, file contents, usage, description) and per-test results from run_tests.

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from mcp_server import server
from orchestrator import pipeline
from usage import tracker


@pytest.fixture(autouse=True)
def isolate_tracker(monkeypatch, tmp_path):
    """Keep usage counts and the usage report file out of the real project."""
    monkeypatch.setattr(tracker, "_usage", {})
    monkeypatch.setattr(tracker, "REPORT_FILE", tmp_path / "usage_report.json")
    monkeypatch.setattr(tracker, "save_report", lambda path=None: None)


def _fake_agents(monkeypatch, fail_at: str | None = None) -> dict:
    """Replace the three agents with mocks; the one named fail_at raises an error."""
    agents = {}
    for class_name, name in [("AnalystAgent", "analyst"), ("CoderAgent", "coder"), ("TesterAgent", "tester")]:
        agent = MagicMock()
        agent.name = name
        agent.role = name
        error = RuntimeError(f"{name} broke") if name == fail_at else None
        agent.step = AsyncMock(side_effect=error)
        monkeypatch.setattr(pipeline, class_name, lambda agent=agent, **kwargs: agent)
        agents[name] = agent
    return agents


def _fake_mcp(monkeypatch, files: dict[str, str], test_results: dict | None = None) -> MagicMock:
    """Replace the MCP client with a mock that serves the given workspace files."""

    async def call_tool(name, **kwargs):
        if name == "list_files":
            return sorted(files)
        if name == "read_file":
            return files[kwargs["path"]]
        if name == "read_messages":
            return []
        if name == "run_tests":
            return test_results
        return None

    mcp = MagicMock()
    mcp.tool_names = ["run_tests"]
    mcp.call_tool = AsyncMock(side_effect=call_tool)

    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=mcp)
    client.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(pipeline, "MCPClient", lambda: client)
    return mcp


def test_success_returns_steps_contents_and_usage(monkeypatch):
    """A successful run marks every step done and returns file contents and usage."""
    _fake_agents(monkeypatch)
    test_results = {"passed": 10, "failed": 0, "error": 0, "total": 10, "exit_code": 0, "output": "", "tests": []}
    files = {"app/culture_facts.py": "def f(): pass\n", "tests/test_culture_facts.py": "def test_f(): pass\n"}
    _fake_mcp(monkeypatch, files, test_results)

    result = asyncio.run(pipeline.run_pipeline("Build Culture Facts"))

    assert result["success"] is True
    assert [s["status"] for s in result["steps"]] == ["done", "done", "done", "done"]
    assert [s["name"] for s in result["steps"]] == pipeline.AGENT_NAMES
    assert result["file_contents"] == files
    assert result["usage"] == {}


def test_failure_keeps_partial_results(monkeypatch):
    """If the Tester fails, the code the Coder already wrote is still returned."""
    agents = _fake_agents(monkeypatch, fail_at="tester")
    files = {"app/culture_facts.py": "def f(): pass\n"}
    _fake_mcp(monkeypatch, files)

    result = asyncio.run(pipeline.run_pipeline("Build Culture Facts"))

    assert result["success"] is False
    assert result["failed_agent"] == "tester"
    assert "tester broke" in result["error"]
    assert [s["status"] for s in result["steps"]] == ["done", "done", "failed", "skipped"]
    assert result["files"] == ["app/culture_facts.py"]
    assert result["file_contents"] == files
    assert result["test_results"] is None
    agents["coder"].step.assert_awaited_once()


def test_usage_is_reset_and_reported(monkeypatch):
    """Usage counts start from zero each run and appear in the result."""
    tracker.record("old-model", 999)  # left over from an earlier run

    agents = _fake_agents(monkeypatch, fail_at="coder")
    agents["analyst"].step = AsyncMock(side_effect=lambda mcp: tracker.record("gemini-test", 120))
    _fake_mcp(monkeypatch, {})

    result = asyncio.run(pipeline.run_pipeline("Build Culture Facts"))

    assert result["usage"] == {"gemini-test": {"numApiCalls": 1, "totalTokens": 120}}


@pytest.mark.parametrize(
    "description, expected_start",
    [
        ("A facts app", "Description: A facts app\n\nRequirements:\n- Store facts"),
        ("", "- Store facts"),
        ("   ", "- Store facts"),
    ],
)
def test_description_is_sent_to_analyst(monkeypatch, description, expected_start):
    """The description, when given, goes in front of the requirements in the Analyst's message."""
    _fake_agents(monkeypatch, fail_at="analyst")
    mcp = _fake_mcp(monkeypatch, {})

    asyncio.run(pipeline.run_pipeline("- Store facts", description=description))

    sent = [c.kwargs for c in mcp.call_tool.await_args_list if c.args[0] == "send_message"]
    assert sent[0]["recipient"] == "analyst"
    assert sent[0]["content"].startswith(expected_start)


def test_parse_test_outcomes():
    """pytest -rA summary lines become per-test results; collection errors without a test are ignored."""
    output = (
        "PASSED tests/test_app.py::test_one\n"
        "FAILED tests/test_app.py::test_two - AssertionError: assert 'FOOD' == 'food'\n"
        "ERROR tests/test_app.py::test_three - NameError\n"
        "PASSED tests/test_app.py::TestGroup::test_four[case-1]\n"
        "ERROR tests/test_broken.py - ImportError\n"
        "1 failed, 2 passed, 2 errors in 0.10s\n"
    )

    assert server._parse_test_outcomes(output) == [
        {"name": "test_one", "passed": True},
        {"name": "test_two", "passed": False},
        {"name": "test_three", "passed": False},
        {"name": "TestGroup::test_four[case-1]", "passed": True},
    ]


def test_run_tests_reports_each_test(monkeypatch, tmp_path):
    """run_tests runs real pytest and lists every test with its outcome."""
    monkeypatch.setattr(server, "WORKSPACE", tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text(
        "def test_good():\n    assert True\n\n"
        "def test_also_good():\n    assert 1 + 1 == 2\n\n"
        "def test_bad():\n    assert False\n",
        encoding="utf-8",
    )

    result = server.run_tests()

    assert result["passed"] == 2
    assert result["failed"] == 1
    assert sorted(result["tests"], key=lambda t: t["name"]) == [
        {"name": "test_also_good", "passed": True},
        {"name": "test_bad", "passed": False},
        {"name": "test_good", "passed": True},
    ]
