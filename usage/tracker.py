# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Partha Khundrakpam

"""
Model usage tracker: counts API calls and tokens for each model and writes
the required JSON report:

    {"model-name": {"numApiCalls": number, "totalTokens": number}, ...}

How the numbers are collected (nothing is estimated or made up):
1. Every Gemini call in the system goes through agents/llm.py.
2. After each successful call, llm.py calls record() below with the model name
   and the total_token_count that Gemini itself returns in the response's
   usage_metadata (prompt tokens + reply tokens, as counted by the API).
3. record() adds 1 to that model's call count, adds the tokens, and saves the
   report file, so logs/usage_report.json is always up to date.
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_FILE = PROJECT_ROOT / "logs" / "usage_report.json"

# Running totals for the current run, keyed by model name
_usage: dict[str, dict[str, int]] = {}


def record(model: str, tokens: int) -> None:
    """Count one API call to `model` that used `tokens` tokens, then save the report."""
    entry = _usage.setdefault(model, {"numApiCalls": 0, "totalTokens": 0})
    entry["numApiCalls"] += 1
    entry["totalTokens"] += tokens
    save_report()


def get_report() -> dict[str, dict[str, int]]:
    """Return a copy of the usage report in the required JSON structure (e.g. for the GUI)."""
    return {model: dict(counts) for model, counts in _usage.items()}


def save_report(path: Path = REPORT_FILE) -> Path:
    """Write the usage report to a JSON file and return its path."""
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(get_report(), indent=2), encoding="utf-8")
    return path


def reset() -> None:
    """Clear all counts; call this before starting a new pipeline run (e.g. each GUI click)."""
    _usage.clear()
    save_report()