# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Partha Khundrakpam

"""Tester agent: generates pytest tests for the Coder's output."""

import ast
import json
import re

from agents.base import Agent
from agents.llm import ask
from mcp_client.client import MCPClient

TEST_PATH = "tests/test_culture_facts.py"
MIN_TESTS = 10          # project requirement: at least 10 test cases
TARGET_TESTS = 12       # ask for a few extra so we stay above the minimum
PASS_THRESHOLD = 0.8    # project requirement: at least 80% must pass
MAX_FIX_ATTEMPTS = 2    # error handling: how many times to repair failing tests

# Role instructions sent to Gemini with every request
SYSTEM_PROMPT = f"""You are a QA engineer who writes pytest tests.
Rules:
- Write exactly {TARGET_TESTS} test functions named test_<something>.
- Cover every requirement in the spec at least once, and name each test after what it checks.
- Import from the module like this: from app.culture_facts import <names>
- Test only behavior the code actually implements; read the code carefully for exact
  function names, argument names, return types and error messages.
- Tests must be independent: if a function changes module data (e.g. adding a fact),
  use a unique made-up country name so other tests are not affected.
- For functions with randomness, pass a fixed seed or check properties of the result
  (type, membership), never one exact random value.
- Use pytest.raises for expected errors.
Reply with the Python test file only."""

PROMPT_TEMPLATE = """Spec (requirements to test):
{spec}

Code under test (app/culture_facts.py):
```python
{code}
```"""


def _extract_code(reply: str) -> str:
    """Pull the Python code out of Gemini's reply, removing ``` fences if present."""
    match = re.search(r"```(?:python)?\s*\n(.*?)```", reply, re.DOTALL)
    return (match.group(1) if match else reply).strip() + "\n"


def _count_tests(test_code: str) -> int:
    """Count pytest test functions in the file; returns -1 if the file isn't valid Python."""
    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return -1
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
    )


def _problems(test_code: str, results: dict | None) -> list[str]:
    """List what's wrong with the tests: too few, invalid syntax, or too many failures."""
    count = _count_tests(test_code)
    if count == -1:
        return ["The test file is not valid Python."]
    if count < MIN_TESTS:
        return [f"Only {count} tests; at least {MIN_TESTS} are required."]
    if results is None:
        return []
    if results["error"] or results["total"] == 0:
        return ["pytest could not run the tests (import or collection error)."]
    if results["passed"] / results["total"] < PASS_THRESHOLD:
        return [f"Only {results['passed']} of {results['total']} tests passed."]
    return []


class TesterAgent(Agent):
    """Asks Gemini for pytest tests, runs them via MCP, and repairs them if too many fail."""

    name = "tester"
    role = "Generates pytest test cases for the generated code"
    output_type = "tests_ready"

    async def process(self, content: str, mcp: MCPClient) -> str:
        """Read the code via MCP, generate tests, run them, and fix the tests if needed."""
        info = json.loads(content)
        code = await mcp.call_tool("read_file", path=info["files"][0])
        prompt = PROMPT_TEMPLATE.format(spec=json.dumps(info["spec"], indent=2), code=code)

        tests = _extract_code(await ask(prompt, system=SYSTEM_PROMPT))

        for attempt in range(MAX_FIX_ATTEMPTS + 1):
            # Save and run the tests through the MCP server's tools
            results = None
            if _count_tests(tests) >= MIN_TESTS:
                await mcp.call_tool("write_file", path=TEST_PATH, content=tests)
                results = await mcp.call_tool("run_tests")
                print(f"[tester] {results['passed']}/{results['total']} passed, {results['error']} errors")

            problems = _problems(tests, results)
            if not problems or attempt == MAX_FIX_ATTEMPTS:
                break

            # Error handling: send the problems and pytest output back to Gemini to fix the tests
            print(f"[tester] fixing tests, attempt {attempt + 1}: {problems}")
            pytest_output = results["output"] if results else ""
            fix_prompt = (
                f"{prompt}\n\nYour previous tests had these problems:\n- " + "\n- ".join(problems)
                + f"\n\npytest output:\n{pytest_output}\n\nPrevious tests:\n```python\n{tests}```\n"
                "Fix the tests so they match what the code actually does. Keep checking real behavior; "
                f"do not replace checks with trivial assertions. Keep at least {MIN_TESTS} tests."
            )
            tests = _extract_code(await ask(fix_prompt, system=SYSTEM_PROMPT))

        # Validate the final results after all repair attempts.
        final_problems = _problems(tests, results)

        if final_problems:
            raise RuntimeError(
                "Test validation failed after repair attempts: "
                + "; ".join(final_problems)
            )

        await mcp.call_tool("write_file", path=TEST_PATH, content=tests)
        return json.dumps({"test_files": [TEST_PATH]})
