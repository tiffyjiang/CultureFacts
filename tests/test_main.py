# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test command-line execution and error handling.

import sys
import pytest
from unittest.mock import AsyncMock

import main


def test_pipeline_failure(monkeypatch, tmp_path, capsys):
    """Verify that pipeline failures produce a clear error message."""
    requirements = tmp_path / "requirements.md"
    requirements.write_text("Build Culture Facts")

    monkeypatch.setattr(
        sys, "argv", ["main.py", str(requirements)]
    )

    monkeypatch.setattr(
        main,
        "run_pipeline",
        AsyncMock(return_value={
            "success": False,
            "failed_agent": "tester",
            "error": "Test validation failed",
            "test_results": None
        })
    )

    with pytest.raises(SystemExit) as exc:
        main.main()

    assert exc.value.code == 1

    captured = capsys.readouterr()
    assert "Pipeline failed at tester" in captured.err
    assert "Test validation failed" in captured.err


def test_pipeline_success(monkeypatch, tmp_path, capsys):
    """Verify that successful pipeline results are displayed."""
    requirements = tmp_path / "requirements.md"
    requirements.write_text("Build Culture Facts")

    monkeypatch.setattr(
        sys, "argv", ["main.py", str(requirements)]
    )

    monkeypatch.setattr(
        main,
        "run_pipeline",
        AsyncMock(return_value={
            "success": True,
            "failed_agent": None,
            "error": None,
            "tools": ["run_tests"],
            "messages": [],
            "files": ["app/culture_facts.py"],
            "test_results": {
                "passed": 10,
                "failed": 0,
                "error": 0,
                "total": 10
            }
        })
    )

    main.main()

    captured = capsys.readouterr()
    assert "10 passed" in captured.out
    assert "0 failed" in captured.out
    assert "app/culture_facts.py" in captured.out
