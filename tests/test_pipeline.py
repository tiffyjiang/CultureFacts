# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test orchestrator error handling.

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock

from orchestrator import pipeline


def test_agent_failure(monkeypatch):
    """Verify that the pipeline reports agent failures clearly."""

    analyst = MagicMock()
    analyst.name = "analyst"
    analyst.role = "Analyze requirements"
    analyst.step = AsyncMock(
        side_effect=RuntimeError("Simulated agent failure")
    )

    coder = MagicMock()
    coder.name = "coder"
    coder.step = AsyncMock()

    tester = MagicMock()
    tester.name = "tester"
    tester.step = AsyncMock()

    monkeypatch.setattr(
        pipeline, "AnalystAgent", lambda **kwargs: analyst
    )
    monkeypatch.setattr(
        pipeline, "CoderAgent", lambda **kwargs: coder
    )
    monkeypatch.setattr(
        pipeline, "TesterAgent", lambda **kwargs: tester
    )

    # Simulate MCP communication without starting a server.
    mcp = MagicMock()
    mcp.tool_names = []
    mcp.call_tool = AsyncMock(return_value=[])

    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=mcp)
    client.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        pipeline, "MCPClient", lambda: client
    )

    result = asyncio.run(
        pipeline.run_pipeline("Build Culture Facts")
    )

    assert result["success"] is False
    assert result["failed_agent"] == "analyst"
    assert "Simulated agent failure" in result["error"]

    # Later agents should not run after an earlier agent fails.
    coder.step.assert_not_awaited()
    tester.step.assert_not_awaited()


@pytest.mark.parametrize(
    "passed, failed, errors, exit_code, expected_success",
    [
        (10, 0, 0, 0, True),
        (8, 2, 0, 1, True),
        (10, 2, 0, 1, True),
        (7, 3, 0, 1, False),
        (9, 0, 0, 0, False),
        (0, 0, 0, 5, False),
        (0, 0, 1, 124, False),
        (8, 1, 1, 2, False),
    ]
)
def test_final_validation(
    monkeypatch, passed, failed, errors,
    exit_code, expected_success
):
    """Verify that final pipeline results meet assignment requirements."""

    # Simulate successful agent execution.
    for class_name, agent_name in [
        ("AnalystAgent", "analyst"),
        ("CoderAgent", "coder"),
        ("TesterAgent", "tester"),
    ]:
        agent = MagicMock()
        agent.name = agent_name
        agent.role = agent_name
        agent.step = AsyncMock()

        monkeypatch.setattr(
            pipeline,
            class_name,
            lambda agent=agent, **kwargs: agent
        )

    test_results = {
        "passed": passed,
        "failed": failed,
        "error": errors,
        "total": passed + failed + errors,
        "exit_code": exit_code,
        "output": "Simulated test results"
    }

    async def mock_call_tool(name, **kwargs):
        """Return simulated results for MCP tool calls."""
        if name == "run_tests":
            return test_results
        if name == "list_files":
            return ["app/culture_facts.py"]
        if name == "read_messages":
            return []
        if name == "read_file":
            return "# generated code"
        return None

    mcp = MagicMock()
    mcp.tool_names = ["run_tests"]
    mcp.call_tool = AsyncMock(side_effect=mock_call_tool)

    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=mcp)
    client.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        pipeline, "MCPClient", lambda: client
    )

    result = asyncio.run(
        pipeline.run_pipeline("Build Culture Facts")
    )

    assert result["success"] is expected_success
    assert result["test_results"] == test_results
    assert result["files"] == ["app/culture_facts.py"]

    if expected_success:
        assert result["error"] is None
        assert result["failed_agent"] is None
    else:
        assert result["error"] is not None
        assert result["failed_agent"] == "tester"
