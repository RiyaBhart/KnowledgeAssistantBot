"""Perform the same initialize/list/call flow through the official MCP SDK.

Run after indexing:
    uv run python steps/03_mcp_sdk.py
"""

import asyncio
import os
import subprocess

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(
    command="uv",
    args=["run", "python", "-m", "server.main"],
    env=dict(os.environ),
)


async def main() -> None:
    print("[1] Starting server over stdio and initializing the MCP session")
    async with stdio_client(SERVER, errlog=subprocess.DEVNULL) as (read, write):
        async with ClientSession(read, write) as session:
            info = await session.initialize()
            print(f"    server={info.server_info.name}; protocol={info.protocol_version}")

            tools = (await session.list_tools()).tools
            print("[2] tools/list discovered:")
            for tool in tools:
                schema = tool.input_schema
                print(
                    f"    {tool.name}: args={list(schema.get('properties', {}))}; "
                    f"required={schema.get('required', [])}"
                )

            print("[3] tools/call invokes search_cafe")
            result = await session.call_tool(
                "search_cafe",
                {
                    "query": "Can my dog wait somewhere while I am inside?",
                    "top_k": 1,
                    "improved": True,
                },
            )
            print(f"    is_error={result.is_error}")
            for content in result.content:
                if content.type == "text":
                    print(f"    {content.text}")


if __name__ == "__main__":
    asyncio.run(main())
