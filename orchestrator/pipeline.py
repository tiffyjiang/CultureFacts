# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639

"""
Orchestrator: runs the full pipeline. Every handoff is an MCP message:
requirements -> Analyst -> Coder -> Tester -> run_tests
The GUI should call run_pipeline(requirements_text, description) and display the result.
"""

import time

from agents.analyst import AnalystAgent
from agents.coder import CoderAgent
from agents.tester import TesterAgent
from mcp_client.client import MCPClient
from usage import tracker

AGENT_NAMES = ["analyst", "coder", "tester", "orchestrator"]


async def run_pipeline(requirements: str, description: str = "") -> dict:
    """Run every agent in order; return status, messages, files, test results and usage."""
    agents = [
        AnalystAgent(next_agent="coder"),
        CoderAgent(next_agent="tester"),
        TesterAgent(next_agent="orchestrator"),
    ]

    # One entry per pipeline step, for the GUI; "orchestrator" is the final test run
    steps = [{"name": name, "status": "skipped", "seconds": 0.0} for name in AGENT_NAMES]

    # Start each run with fresh usage counts
    tracker.reset()

    # The description, if given, gives the Analyst context for the requirements
    content = requirements
    if description.strip():
        content = f"Description: {description.strip()}\n\nRequirements:\n{requirements}"

    async with MCPClient() as mcp:
        await mcp.call_tool("reset_workspace")

        # Kick off: send the requirements to the first agent
        await mcp.call_tool(
            "send_message",
            sender="orchestrator",
            recipient=agents[0].name,
            msg_type="requirements",
            content=content,
        )

        # Each agent reads its inbox and hands off to the next via MCP
        for agent, step in zip(agents, steps):
            print(f"[orchestrator] running {agent.name}: {agent.role}")
            started = time.perf_counter()

            try:
                await agent.step(mcp)
                step["status"] = "done"

            except Exception as exc:
                # Stop the pipeline and report which agent failed,
                # but still return whatever was produced before the failure.
                print(f"[orchestrator] {agent.name} failed: {exc}")
                step["status"] = "failed"
                step["seconds"] = round(time.perf_counter() - started, 1)

                return {
                    "success": False,
                    "failed_agent": agent.name,
                    "error": str(exc),
                    "test_results": None,
                    "steps": steps,
                    **await _collect_results(mcp),
                }

            step["seconds"] = round(time.perf_counter() - started, 1)

        # Execute the final tests and validate the assignment requirements.
        started = time.perf_counter()
        test_results = await mcp.call_tool("run_tests")
        steps[-1]["status"] = "done"
        steps[-1]["seconds"] = round(time.perf_counter() - started, 1)

        total = test_results["total"]
        passed = test_results["passed"]

        pass_rate = passed / total if total > 0 else 0

        # Require at least 10 tests, an 80% pass rate,
        # no execution errors, and a normal pytest exit status.
        success = (
            total >= 10
            and pass_rate >= 0.8
            and test_results["error"] == 0
            and test_results["exit_code"] in (0, 1)
        )

        return {
            "success": success,
            "failed_agent": None if success else "tester",
            "error": None if success else (
                f"Final test validation failed: "
                f"{passed}/{total} tests passed "
                f"({pass_rate:.1%})."
            ),
            "test_results": test_results,
            "steps": steps,
            **await _collect_results(mcp),
        }


async def _collect_results(mcp: MCPClient) -> dict:
    """Gather the tools, messages, generated files (with contents) and usage for the GUI."""
    messages = []
    for name in AGENT_NAMES:
        messages += await mcp.call_tool("read_messages", recipient=name)

    files = await mcp.call_tool("list_files")
    file_contents = {path: await mcp.call_tool("read_file", path=path) for path in files}

    return {
        "tools": mcp.tool_names,
        "messages": sorted(messages, key=lambda m: m["id"]),
        "files": files,
        "file_contents": file_contents,
        "usage": tracker.get_report(),
    }
