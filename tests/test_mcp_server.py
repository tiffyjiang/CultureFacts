# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test MCP file operations and workspace error handling.

import pytest
from mcp_server import server
import subprocess

@pytest.fixture(autouse=True)
def isolate_workspace(monkeypatch, tmp_path):
    """Create an isolated workspace for each test."""
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    log_file = tmp_path / "messages.jsonl"

    monkeypatch.setattr(server, "WORKSPACE", workspace)
    monkeypatch.setattr(server, "LOG_FILE", log_file)
    monkeypatch.setattr(server, "_messages", [])

    return workspace


def test_write_file(isolate_workspace):
    """Verify that a file is written successfully."""
    server.write_file("example.py", "print('Hello')")

    assert (isolate_workspace / "example.py").exists()


def test_read_file():
    """Verify that saved file content can be retrieved."""
    server.write_file("example.txt", "Hello World")

    assert server.read_file("example.txt") == "Hello World"


def test_write_nested_file(isolate_workspace):
    """Verify that missing subdirectories are created."""
    server.write_file("app/example.py", "print('Hello')")

    assert (isolate_workspace / "app/example.py").exists()


def test_list_files():
    """Verify that workspace files are listed correctly."""
    server.write_file("first.py", "first")
    server.write_file("second.py", "second")

    assert server.list_files() == ["first.py", "second.py"]


def test_read_missing_file():
    """Verify that reading a nonexistent file raises an error."""
    with pytest.raises(FileNotFoundError):
        server.read_file("missing.txt")


def test_write_outside_workspace():
    """Verify that writing outside the workspace is rejected."""
    with pytest.raises(ValueError):
        server.write_file("../outside.txt", "Invalid")


def test_read_outside_workspace():
    """Verify that reading outside the workspace is rejected."""
    with pytest.raises(ValueError):
        server.read_file("../outside.txt")


def test_reset_workspace():
    """Verify that resetting removes generated files."""
    server.write_file("example.py", "print('Hello')")
    server.reset_workspace()

    assert server.list_files() == []


def test_send_message():
    """Verify that an agent can send a message."""
    message = server.send_message(
        "analyst", "coder", "specification", "Build an application"
    )

    assert message["sender"] == "analyst"
    assert message["recipient"] == "coder"
    assert message["type"] == "specification"
    assert message["content"] == "Build an application"


def test_read_messages():
    """Verify that an agent can retrieve its messages."""
    message = server.send_message(
        "analyst", "coder", "specification", "Build an application"
    )

    assert server.read_messages("coder") == [message]


def test_message_recipient_filtering():
    """Verify that agents only receive messages addressed to them."""
    server.send_message("analyst", "coder", "specification", "Requirements")
    server.send_message("coder", "tester", "code", "Generated code")

    messages = server.read_messages("tester")

    assert len(messages) == 1
    assert messages[0]["sender"] == "coder"


def test_no_messages():
    """Verify that an agent with no messages receives an empty list."""
    assert server.read_messages("tester") == []


def test_message_order():
    """Verify that messages are returned in chronological order."""
    server.send_message("analyst", "coder", "specification", "First")
    server.send_message("analyst", "coder", "specification", "Second")

    messages = server.read_messages("coder")

    assert len(messages) == 2
    assert messages[0]["content"] == "First"
    assert messages[1]["content"] == "Second"
    assert messages[0]["id"] == 1
    assert messages[1]["id"] == 2


def test_reset_clears_messages():
    """Verify that resetting the workspace clears agent messages."""
    server.send_message("analyst", "coder", "specification", "Requirements")

    server.reset_workspace()

    assert server.read_messages("coder") == []
    assert server.LOG_FILE.read_text() == ""


def test_run_tests_timeout(monkeypatch):
    """Verify that test execution timeouts are handled gracefully."""

    def simulate_timeout(*args, **kwargs):
        """Simulate a subprocess exceeding its execution timeout."""
        raise subprocess.TimeoutExpired(
            cmd="pytest", timeout=120
        )

    monkeypatch.setattr(
        server.subprocess, "run", simulate_timeout
    )

    result = server.run_tests()

    assert result["error"] >= 1
    assert result["exit_code"] != 0
    assert "timeout" in result["output"].lower()