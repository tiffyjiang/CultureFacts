# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Tiffany Yan

"""
Web API for the Culture Facts AI Coder: lets the frontend run the pipeline.
Also serves the frontend, so the page and the API share one address.

Run:  python api.py          (or: uvicorn api:app --reload)
Open: http://localhost:8000  (set PORT=... to use another port)
"""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from orchestrator.pipeline import run_pipeline

load_dotenv()  # so /api/health sees GEMINI_API_KEY from .env

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"

app = FastAPI(title="Culture Facts AI Coder")

# All runs share the workspace folder, so only one pipeline may run at a time
_run_lock = asyncio.Lock()


class GenerateRequest(BaseModel):
    """What the frontend sends when the user clicks Generate."""

    requirements: str
    description: str = ""


@app.get("/api/health")
def health() -> dict:
    """Report whether the backend is ready: the API key is set and no run is in progress."""
    return {
        "api_key_set": bool(os.getenv("GEMINI_API_KEY")),
        "running": _run_lock.locked(),
    }


@app.post("/api/generate")
async def generate(request: GenerateRequest) -> dict:
    """
    Run the full pipeline and return its result.
    A pipeline that fails (e.g. an agent error) still returns 200 with success: false,
    because that is a normal result for the UI to show, not a server error.
    """
    if not request.requirements.strip():
        raise HTTPException(status_code=400, detail="Requirements are empty.")

    if _run_lock.locked():
        raise HTTPException(status_code=409, detail="A run is already in progress. Please wait for it to finish.")

    async with _run_lock:
        try:
            return await run_pipeline(request.requirements, request.description)
        except Exception as exc:  # e.g. the MCP server failed to start
            raise HTTPException(status_code=500, detail=f"Pipeline crashed: {exc}") from exc


# Serve the frontend at "/"; registered last so the /api routes above take priority
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    # PORT=8001 python api.py  if 8000 is already used by another program
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
