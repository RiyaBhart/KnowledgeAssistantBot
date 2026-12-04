"""Run the explicit Part D ReAct-style loop with Ollama and MCP stdio.

Examples:
    uv run python steps/05_react_agent.py --challenge
    uv run python steps/05_react_agent.py "What time does the café close Friday?"

Each loop iteration asks the model to choose one available MCP tool or finish.
Python validates and executes a tool call, records its observation, then loops.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
from typing import Any

from client.agent import CHALLENGE_REQUEST, run_agent_loop
from server.config import AGENT_MAX_ITERATIONS, OLLAMA_HOST, OLLAMA_MODEL


async def run(request: str, max_iterations: int, is_challenge: bool) -> None:
    try:
        import ollama
    except ImportError as exc:
        raise SystemExit("Ollama Python package is missing; run `uv sync` first.") from exc
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except ImportError as exc:
        raise SystemExit("MCP SDK is missing; run `uv sync` first.") from exc

    ollama_client = ollama.Client(host=OLLAMA_HOST)
    server = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "server.main"],
        env=dict(os.environ),
    )
    print(f"Model: {OLLAMA_MODEL}; MCP transport: stdio; max iterations: {max_iterations}")

    async with stdio_client(server, errlog=subprocess.DEVNULL) as (read, write):
        async with ClientSession(read, write) as session:
            info = await session.initialize()
            print(f"Connected to MCP server: {info.server_info.name}")
            available_tools = (await session.list_tools()).tools
            print("Available MCP tools and schemas:")
            for tool in available_tools:
                schema = tool.input_schema
                print(
                    f"  {tool.name}: {schema.get('properties', {})}; "
                    f"required={schema.get('required', [])}"
                )

            result = await run_agent_loop(
                session=session,
                ollama_client=ollama_client,
                mcp_tools=available_tools,
                user_request=request,
                max_iterations=max_iterations,
                minimum_distinct_searches=3 if is_challenge else 0,
            )
            if result.stopped_by_limit:
                print("\nAgent stopped safely at its configured iteration limit.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", nargs="?", help="user request for the café assistant")
    parser.add_argument(
        "--challenge",
        action="store_true",
        help="run the required cat, food, and allergy challenge request",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=AGENT_MAX_ITERATIONS,
        help=f"maximum LLM decisions (default: {AGENT_MAX_ITERATIONS})",
    )
    args = parser.parse_args()
    if args.challenge and args.request:
        parser.error("provide a request or --challenge, not both")
    if args.max_iterations < 1:
        parser.error("--max-iterations must be at least 1")
    if args.challenge and args.max_iterations < 4:
        parser.error("--challenge needs at least 4 iterations to gather 3 searches and answer")
    return args


def main() -> None:
    args = parse_args()
    request: str | None = args.request
    if args.challenge:
        request = CHALLENGE_REQUEST
    elif request is None:
        request = input("Café request> ").strip()
    if not request:
        raise SystemExit("Enter a non-empty request")

    try:
        asyncio.run(run(request, args.max_iterations, args.challenge))
    except KeyboardInterrupt:
        print("Stopped.")
    except SystemExit:
        raise
    except Exception as exc:
        # Do not print exception details: provider URLs may contain credentials.
        print(
            f"Agent setup or MCP session failed ({type(exc).__name__}). "
            "Check `uv sync`, the indexed ChromaDB database, and the Ollama service/model."
        )


if __name__ == "__main__":
    main()
