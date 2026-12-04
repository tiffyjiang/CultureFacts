# Culture Facts AI Coder

A multi-agent code generator. Analyst, Coder and Tester agents, powered by Gemini, communicate over MCP to turn plain-English requirements into a runnable Python app and a pytest test suite.

## Setup

Requires Python 3.10 or newer.

1. Install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Add a Gemini API key.
   ```bash
   cp .env.example .env              # Windows: copy .env.example .env
   ```
   Then open `.env` and replace `your-key-here` with your key. You can instead set `GEMINI_API_KEY` as an environment variable.

   `.env` is in `.gitignore`. Do not commit it or include it in a submission.

## Running the web app

Activate the virtual environment first, in every new terminal window. Your prompt shows `(.venv)` when it is active. Without it you get `python: command not found` on macOS, or import errors.

```bash
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python api.py
```

Then open http://localhost:8000. Enter a description and requirements (or keep the defaults), and click **Generate code & tests**. The page shows each agent's progress, the generated code and tests, the test results, and the model usage report, which you can download as `usage_report.json`.

If port 8000 is already in use, pick another port:

```bash
PORT=8001 python api.py              # Windows PowerShell: $env:PORT=8001; python api.py
```

The badge in the top-right corner shows whether the backend is ready. If it says the API key is missing, add the key to `.env` and restart `api.py`. Open the page through `api.py`. Opening `frontend/index.html` directly will show "Backend offline".

## Running from the command line

With the virtual environment active:

```bash
python main.py                                  # uses requirements/culture_facts.md
python main.py path/to/other_requirements.md   # or your own requirements file
```

A run usually takes under a minute, but it can take up to about three minutes when Gemini is busy and the agents retry or switch to the backup model. Only one run can happen at a time.

## Output

- `workspace/`: the generated app (`app/culture_facts.py`) and tests (`tests/test_culture_facts.py`). Each run replaces the previous files. To run them yourself:
  ```bash
  cd workspace
  python -m app.culture_facts       # run the generated app
  python -m pytest tests            # run the generated tests
  ```
- `logs/messages.jsonl`: every message the agents sent each other over MCP.
- `logs/usage_report.json`: API calls and tokens per model, in the form `{"model-name": {"numApiCalls": n, "totalTokens": n}}`.

If `GEMINI_API_KEY` is missing, the pipeline stops at the Analyst with an error saying the key is missing.

## Running the project's tests

```bash
pytest tests
```

These test the MCP server, the pipeline, the agents' error handling, the usage tracker and the web API. They do not call Gemini. Use `pytest tests`, not plain `pytest`. Plain `pytest` also picks up the generated tests in `workspace/`, which fail to import when run from the project root.

## Project structure

| Path | What it does |
| --- | --- |
| `agents/` | Analyst, Coder and Tester agents, plus `llm.py` (all Gemini calls: retries, backup model, usage tracking) |
| `mcp_server/` | MCP server with the tools the agents use: files, messages, `run_tests` |
| `mcp_client/` | MCP client that starts the server and calls its tools |
| `orchestrator/` | `run_pipeline()`: runs the agents in order and collects the results |
| `usage/` | Model usage tracker and JSON report |
| `api.py` | Web API (`/api/generate`, `/api/health`) that also serves the frontend |
| `frontend/` | Web page: `index.html`, `styles.css`, `app.js` |
| `main.py` | Command-line entry point |
| `requirements/` | Example requirements (`culture_facts.md`) |
| `tests/` | The project's own tests |
