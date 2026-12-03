# Name: Partha khundrakpam   ID: 12207727
"""Requirements Analyst agent: turns raw requirements into a structured spec."""

import json

from agents.base import Agent
from agents.llm import ask_json
from usage import tracker
from mcp_client.client import MCPClient

# Where the Coder will write the app; the Tester imports from this module.
MODULE_PATH = "app/culture_facts.py"

# Role instructions sent to Gemini with every request
SYSTEM_PROMPT = """You are a software requirements analyst.
You turn plain-English functional requirements into a precise plan
that a programmer can implement as a single Python module with no external dependencies.
Every input requirement must map to at least one function. Do not invent features
that were not asked for."""

# The JSON shape the Coder and Tester expect
PROMPT_TEMPLATE = """Requirements:
{requirements}

Reply with JSON in exactly this shape:
{{
  "app_name": "short name of the application",
  "summary": "one sentence describing the application",
  "features": [
    {{
      "id": "R1",
      "requirement": "the original requirement text",
      "function": "python_function_name",
      "signature": "python_function_name(arg1: type, ...) -> return_type",
      "behavior": "what the function does, including edge cases and error behavior"
    }}
  ]
}}
Use one entry per requirement, numbered R1, R2, ... in the order given."""


class AnalystAgent(Agent):
    """Converts requirement text into a JSON spec for the Coder, using Gemini."""

    name = "analyst"
    role = "Turns raw functional requirements into a structured spec"
    output_type = "spec"

    async def process(self, content: str, mcp: MCPClient) -> str:
        """Send the requirements to Gemini, check the spec it returns, and pass it on as JSON."""
        if not content.strip():
            raise ValueError("No requirements were given to the Analyst")

        # The Analyst is always the first agent, so a new run starts here: clear the usage counts
        tracker.reset()

        spec = await ask_json(PROMPT_TEMPLATE.format(requirements=content), system=SYSTEM_PROMPT)

        # Error handling: make sure the spec has what the next agents rely on
        if not spec.get("features"):
            raise ValueError(f"Analyst produced a spec with no features: {spec}")
        spec.setdefault("app_name", "Culture Facts")
        spec["module"] = MODULE_PATH  # fixed location so Coder and Tester agree on it

        print(f"[analyst] spec has {len(spec['features'])} features")
        return json.dumps(spec)