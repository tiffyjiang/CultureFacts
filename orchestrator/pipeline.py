"""
Orchestrator: runs the full pipeline. Every handoff is an MCP message:
requirements -> Analyst -> Coder -> Tester -> run_tests
The GUI should call run_pipeline(requirements_text) and display the result.
"""

from agents.analyst import AnalystAgent
from agents.coder import CoderAgent
from agents.tester import TesterAgent
from mcp_client.client import MCPClient

AGENT_NAMES = ["analyst", "coder", "tester", "orchestrator"]


async def run_pipeline(requirements: str) -> dict:
    """Run every agent in order; return tools, messages, files and test results."""
    agents = [
        AnalystAgent(next_agent="coder"),
        CoderAgent(next_agent="tester"),
        TesterAgent(next_agent="orchestrator"),
    ]

    async with MCPClient() as mcp:
        await mcp.call_tool("reset_workspace")

        # Kick off: send the requirements to the first agent
        await mcp.call_tool(
            "send_message",
            sender="orchestrator",
            recipient=agents[0].name,
            msg_type="requirements",
            content=requirements,
        )

        # Each agent reads its inbox and hands off to the next via MCP
        for agent in agents:
            print(f"[orchestrator] running {agent.name}: {agent.role}")

            try:
                await agent.step(mcp)

            except Exception as exc:
                # Stop the pipeline and report which agent failed.
                print(f"[orchestrator] {agent.name} failed: {exc}")

                return {
                    "success": False,
                    "failed_agent": agent.name,
                    "error": str(exc),
                    "tools": mcp.tool_names,
                    "messages": [],
                    "files": [],
                    "test_results": None,
            }

        # Collect every message for the GUI/demo, in send order
        messages = []
        for name in AGENT_NAMES:
            messages += await mcp.call_tool("read_messages", recipient=name)

        # Execute the final tests and validate the assignment requirements.
        test_results = await mcp.call_tool("run_tests")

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
            "tools": mcp.tool_names,
            "messages": sorted(messages, key=lambda m: m["id"]),
            "files": await mcp.call_tool("list_files"),
            "test_results": test_results,
        }