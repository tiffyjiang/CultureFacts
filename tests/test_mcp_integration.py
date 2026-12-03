# Group 14
# Connor Ng - 24947750
# Tiffany Yan - 51494306
# Partha Khundrakpam - 12207727
# Sohail Sandhu - 36449639
# Author: Sohail Sandhu
# Purpose: Test MCP client-server integration and error handling.

import asyncio
import pytest

from mcp_client.client import MCPClient


def test_mcp_connection():
    """Verify that the MCP client connects and discovers tools."""

    async def run():
        async with MCPClient() as mcp:
            expected_tools = {
                "send_message",
                "read_messages",
                "write_file",
                "read_file",
                "list_files",
                "reset_workspace",
                "run_tests",
            }

            assert expected_tools.issubset(set(mcp.tool_names))

    asyncio.run(run())


def test_mcp_message_round_trip():
    """Verify that agents can exchange messages through MCP."""

    async def run():
        async with MCPClient() as mcp:
            message = await mcp.call_tool(
                "send_message",
                sender="integration_test",
                recipient="integration_test_receiver",
                msg_type="test",
                content="MCP communication test",
            )

            messages = await mcp.call_tool(
                "read_messages",
                recipient="integration_test_receiver",
            )

            assert message in messages
            assert message["content"] == "MCP communication test"

    asyncio.run(run())


def test_mcp_invalid_tool():
    """Verify that calling an unknown MCP tool raises an error."""

    async def run():
        async with MCPClient() as mcp:
            with pytest.raises(RuntimeError):
                await mcp.call_tool("nonexistent_tool")

    asyncio.run(run())


def test_mcp_disconnected_client():
    """Verify that tool calls without a connection are rejected."""

    async def run():
        mcp = MCPClient()

        with pytest.raises(RuntimeError, match="Not connected"):
            await mcp.call_tool("list_files")

    asyncio.run(run())


def test_mcp_workspace_security():
    """Verify that unsafe file paths are rejected through MCP."""

    async def run():
        async with MCPClient() as mcp:
            with pytest.raises(RuntimeError):
                await mcp.call_tool(
                    "read_file",
                    path="../outside.txt",
                )

    asyncio.run(run())
