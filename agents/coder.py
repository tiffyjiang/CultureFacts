# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Partha Khundrakpam

"""Coder agent: generates application code from the Analyst's spec."""

import ast
import json
import re

from google.genai import types

from agents.base import Agent
from agents.llm import ask
from mcp_client.client import MCPClient

# The Coder has the hardest job, so it uses a stronger model than the Analyst and Tester
CODER_MODEL = "gemini-3.5-flash"

# Limit how long the model reasons before writing code; full thinking made calls hit the 3-minute timeout
CODER_THINKING = types.ThinkingLevel.LOW

MAX_FIX_ATTEMPTS = 2  # error handling: how many times to ask Gemini to repair broken code

# Role instructions sent to Gemini with every request
SYSTEM_PROMPT = """You are a senior Python developer.
You write one complete, runnable Python module from a JSON spec.
Rules:
- Use only the Python standard library.
- Implement every feature in the spec, using exactly the function names and signatures given.
- Store the built-in data in module-level constants so the module works on import.
- Raise ValueError for invalid input where the spec asks for an error.
- Functions that use randomness must accept an optional `seed: int | None = None` argument
  so results can be reproduced in tests.
- Add a module docstring, and a docstring for every function.
- Include an `if __name__ == "__main__":` block that demonstrates each feature with print statements.
Reply with the Python code only."""

PROMPT_TEMPLATE = """Write the module `{module}` for this spec:

{spec}"""


def _extract_code(reply: str) -> str:
    """Pull the Python code out of Gemini's reply, removing ``` fences if present."""
    match = re.search(r"```(?:python)?\s*\n(.*?)```", reply, re.DOTALL)
    return (match.group(1) if match else reply).strip() + "\n"


def _find_problems(code: str, spec: dict) -> list[str]:
    """Check the code parses and defines every function the spec asks for; return any problems."""
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return [f"SyntaxError on line {error.lineno}: {error.msg}"]

    defined = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    return [
        f"Missing function `{feature['function']}` for {feature['id']}"
        for feature in spec["features"]
        if feature.get("function") and feature["function"] not in defined
    ]


class CoderAgent(Agent):
    """Asks Gemini for the application code, checks it, and saves it to the workspace via MCP."""

    name = "coder"
    role = "Generates runnable application code from the spec"
    output_type = "code_ready"

    async def process(self, content: str, mcp: MCPClient) -> str:
        """Generate code from the spec, repair it if checks fail, then write it with the MCP write_file tool."""
        spec = json.loads(content)
        module_path = spec.get("module", "app/culture_facts.py")
        prompt = PROMPT_TEMPLATE.format(module=module_path, spec=json.dumps(spec, indent=2))

        code = _extract_code(await ask(prompt, system=SYSTEM_PROMPT, model=CODER_MODEL, thinking=CODER_THINKING))

        # Error handling: if the code doesn't parse or is missing functions, send the problems back to Gemini
        problems = _find_problems(code, spec)
        for attempt in range(1, MAX_FIX_ATTEMPTS + 1):
            if not problems:
                break
            print(f"[coder] fixing {len(problems)} problem(s), attempt {attempt}: {problems}")
            fix_prompt = (
                f"{prompt}\n\nYour previous code had these problems:\n- "
                + "\n- ".join(problems)
                + f"\n\nPrevious code:\n```python\n{code}```\nReturn the corrected full module."
            )
            code = _extract_code(
                await ask(fix_prompt, system=SYSTEM_PROMPT, model=CODER_MODEL, thinking=CODER_THINKING)
            )
            problems = _find_problems(code, spec)

        if problems:
            raise RuntimeError(f"Coder could not produce valid code: {problems}")

        await mcp.call_tool("write_file", path="app/__init__.py", content="")
        await mcp.call_tool("write_file", path=module_path, content=code)
        print(f"[coder] wrote {module_path} ({len(code.splitlines())} lines)")

        return json.dumps({"files": [module_path], "spec": spec})