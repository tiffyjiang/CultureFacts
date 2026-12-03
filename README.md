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

## Running

```bash
python main.py                                  # uses requirements/culture_facts.md
python main.py path/to/other_requirements.md   # or your own requirements file
```

A run takes one to two minutes. The generated app and tests are written to `workspace/`. Agent messages go to `logs/messages.jsonl`, and the model usage report goes to `logs/usage_report.json`.

If `GEMINI_API_KEY` is missing, the pipeline stops at the Analyst with an error saying the key is missing.

## Frontend

See [frontend/README.md](frontend/README.md). The UI is not yet connected to the backend.
