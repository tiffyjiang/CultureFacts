# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test model usage tracking and JSON report generation.

import json
import pytest
from usage import tracker


@pytest.fixture(autouse=True)
def isolate_tracker(monkeypatch, tmp_path):
    """Isolate usage data and report files for each test."""
    monkeypatch.setattr(tracker, "_usage", {})
    report_path = tmp_path / "usage_report.json"
    original_save = tracker.save_report

    monkeypatch.setattr(
        tracker, "save_report",
        lambda: original_save(report_path)
    )

    return report_path


def test_record_single_call():
    """Verify that a single API call is recorded correctly."""
    tracker.record("test-model", 100)

    assert tracker.get_report() == {
        "test-model": {
            "numApiCalls": 1,
            "totalTokens": 100
        }
    }


def test_record_multiple_calls():
    """Verify that API calls and tokens accumulate correctly."""
    tracker.record("test-model", 100)
    tracker.record("test-model", 200)

    report = tracker.get_report()

    assert report["test-model"]["numApiCalls"] == 2
    assert report["test-model"]["totalTokens"] == 300


def test_multiple_models():
    """Verify that usage is tracked separately for each model."""
    tracker.record("model-a", 100)
    tracker.record("model-b", 250)

    report = tracker.get_report()

    assert report["model-a"]["totalTokens"] == 100
    assert report["model-b"]["totalTokens"] == 250
    assert report["model-a"]["numApiCalls"] == 1
    assert report["model-b"]["numApiCalls"] == 1


def test_reset_usage():
    """Verify that resetting clears all recorded usage."""
    tracker.record("test-model", 100)
    tracker.reset()

    assert tracker.get_report() == {}


def test_save_json_report(isolate_tracker):
    """Verify that usage is saved in the required JSON format."""
    tracker.record("test-model", 150)

    with isolate_tracker.open() as file:
        saved_report = json.load(file)

    assert saved_report == tracker.get_report()


def test_report_returns_copy():
    """Verify that modifying a report cannot change stored usage."""
    tracker.record("test-model", 100)

    report = tracker.get_report()
    report["test-model"]["totalTokens"] = 999

    assert tracker.get_report()["test-model"]["totalTokens"] == 100
