# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test validation and error handling in the Tester Agent.

import asyncio
import json
import pytest
from unittest.mock import AsyncMock
from agents import tester
from agents.tester import _count_tests, _problems


def make_test_code(count):
    """Generate sample test functions for validation testing."""
    return "\n\n".join(
        f"def test_example_{i}():\n    pass"
        for i in range(count)
    )


def test_count_valid_tests():
    """Verify that valid test functions are counted correctly."""
    assert _count_tests(make_test_code(12)) == 12


def test_invalid_python_syntax():
    """Verify that invalid Python syntax is detected."""
    assert _count_tests("def test_invalid(") == -1


def test_insufficient_test_count():
    """Verify that fewer than 10 tests are rejected."""
    problems = _problems(make_test_code(9), None)

    assert len(problems) > 0


def test_minimum_test_count():
    """Verify that exactly 10 test functions meet the minimum."""
    assert _problems(make_test_code(10), None) == []


def test_below_pass_threshold():
    """Verify that a pass rate below 80 percent is rejected."""
    results = {
        "passed": 7,
        "failed": 3,
        "error": 0,
        "total": 10
    }

    assert len(_problems(make_test_code(10), results)) > 0


def test_exact_pass_threshold():
    """Verify that an 80 percent pass rate is accepted."""
    results = {
        "passed": 8,
        "failed": 2,
        "error": 0,
        "total": 10
    }

    assert _problems(make_test_code(10), results) == []


def test_collection_error():
    """Verify that pytest collection errors are detected."""
    results = {
        "passed": 0,
        "failed": 0,
        "error": 1,
        "total": 1
    }

    assert len(_problems(make_test_code(10), results)) > 0


def test_zero_executed_tests():
    """Verify that zero executed tests are rejected."""
    results = {
        "passed": 0,
        "failed": 0,
        "error": 0,
        "total": 0
    }

    assert len(_problems(make_test_code(10), results)) > 0


def test_repair_attempts_exhausted(monkeypatch):
    """Verify that unsuccessful test repairs produce a clear error."""

    generated_tests = make_test_code(10)

    # Simulate Gemini returning tests that continue to fail.
    mock_ask = AsyncMock(return_value=generated_tests)
    monkeypatch.setattr(tester, "ask", mock_ask)

    async def mock_call_tool(tool_name, **kwargs):
        """Simulate MCP tool responses without external services."""

        if tool_name == "read_file":
            return "def example(): pass"

        if tool_name == "write_file":
            return None

        if tool_name == "run_tests":
            return {
                "passed": 7,
                "failed": 3,
                "error": 0,
                "total": 10,
                "exit_code": 1,
                "output": "7 passed, 3 failed"
            }

        raise ValueError(f"Unexpected tool: {tool_name}")

    mcp = AsyncMock()
    mcp.call_tool.side_effect = mock_call_tool

    agent = tester.TesterAgent(next_agent="orchestrator")

    content = json.dumps({
        "files": ["app/culture_facts.py"],
        "spec": {}
    })

    # The agent should not report unsuccessful tests as ready.
    with pytest.raises(RuntimeError):
        asyncio.run(agent.process(content, mcp))