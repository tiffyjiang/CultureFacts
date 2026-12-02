# Frontend

Static web UI for the Culture Facts AI Coder. You enter a description and requirements, then view the agent pipeline (Analyst → Coder → Tester → Orchestrator), the generated code and tests, the test results, and the model usage report.

## Status

**The UI is not connected to the backend yet.** Everything it shows is sample data hardcoded at the top of `app.js` (`STEPS`, `RESULTS`, `USAGE`, `CODE_TEXT`, `TEST_TEXT`). The **Generate** button only switches to the Test results tab, and the header badge reads "Sample data · backend not connected".

## Running it

No build step and no dependencies. Fonts load from Google Fonts. Either open `index.html` in a browser, or serve the folder:

```bash
cd frontend
python -m http.server 8000
# then open http://localhost:8000
```

## Files

| File | Purpose |
| --- | --- |
| `index.html` | Page layout: input card, agent pipeline, output tabs, usage report |
| `styles.css` | All styling |
| `app.js` | Sample data, rendering, input handling (upload `.txt`, clear), usage JSON download |

## Connecting to the backend (planned)

The backend (`orchestrator/pipeline.py`) currently runs only from the command line via `python main.py`. To connect the two:

1. Add a small HTTP endpoint, e.g. `POST /generate`, that takes `{ description, requirements }`, calls `run_pipeline()` and returns JSON.
2. Have the response include everything the UI renders: the per-agent pipeline steps, the generated code and test file contents, the per-test pass/fail results, and the usage report (`numApiCalls` and `totalTokens` per model). Right now `run_pipeline()` returns `tools`, `messages`, `files` and `test_results`, so the file contents, per-test results and usage still need adding.
3. In `app.js`, make the Generate button call that endpoint and render the response in place of the sample constants.
4. Remove the `status-dot-offline` class in `index.html` and set the badge text from a real connection check.
