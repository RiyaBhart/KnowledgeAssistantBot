"""Walk through MCP over stdio using hand-written JSON-RPC 2.0 messages.

Run after indexing:
    uv run python steps/02_mcp_raw.py

The client starts the SDK-based server as a child process. Only this client
constructs JSON by hand; the server's MCP routing and tool definitions remain
in server.main and server.retrieval respectively.
"""

import json
import subprocess
from typing import Any

PROTOCOL_VERSION = "2025-06-18"
MAX_RAW_CHARS = 420


def show(line: str) -> str:
    """Print complete short messages and explicitly mark truncated long ones."""
    if len(line) <= MAX_RAW_CHARS:
        return line
    return f"{line[:MAX_RAW_CHARS]}\n   ... (truncated; {len(line)} characters total)"


def send(process: subprocess.Popen[str], message: dict[str, Any]) -> None:
    """Write exactly one newline-delimited JSON-RPC message to server stdin."""
    if process.stdin is None:
        raise RuntimeError("MCP server stdin is unavailable")
    line = json.dumps(message, ensure_ascii=False)
    print("\n-- sent --\n" + show(line))
    process.stdin.write(line + "\n")
    process.stdin.flush()


def receive(process: subprocess.Popen[str], expected_id: int) -> dict[str, Any]:
    """Read and validate one response, matching it to its request id."""
    if process.stdout is None:
        raise RuntimeError("MCP server stdout is unavailable")
    line = process.stdout.readline()
    if not line:
        raise RuntimeError(
            "MCP server exited without a response. Run `uv sync` and index the café documents first."
        )
    print("\n-- received --\n" + show(line.rstrip("\r\n")))
    try:
        response = json.loads(line)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Server returned malformed JSON: {exc}") from exc
    if not isinstance(response, dict) or response.get("jsonrpc") != "2.0":
        raise RuntimeError("Server response is not a JSON-RPC 2.0 object")
    if response.get("id") != expected_id:
        raise RuntimeError(
            f"Response id {response.get('id')!r} did not match request id {expected_id}"
        )
    if "error" in response:
        error = response["error"]
        raise RuntimeError(f"MCP request failed: {error.get('message', error)}")
    if "result" not in response:
        raise RuntimeError("Server response has neither a result nor a JSON-RPC error")
    return response


def request(
    process: subprocess.Popen[str], request_id: int, method: str, params: dict | None = None
) -> dict[str, Any]:
    message: dict[str, Any] = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
    }
    if params is not None:
        message["params"] = params
    send(process, message)
    return receive(process, request_id)


def main() -> None:
    try:
        process = subprocess.Popen(
            ["uv", "run", "python", "-m", "server.main"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        )
    except OSError as exc:
        raise SystemExit(f"Could not start the MCP server: {exc}. Install uv and run `uv sync`.") from exc

    try:
        print("[1] initialize: exchange protocol version and client/server capabilities")
        initialized = request(
            process,
            1,
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "part-b-raw-client", "version": "0.1.0"},
            },
        )["result"]
        print(
            f"Server {initialized['serverInfo']['name']} agreed on "
            f"protocol {initialized['protocolVersion']}"
        )

        print("\n[2] notifications/initialized: client is ready; notification has no response")
        send(process, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        print("\n[3] tools/list: discover server tool names, descriptions, and input schemas")
        tools = request(process, 2, "tools/list")["result"]["tools"]
        for tool in tools:
            schema = tool.get("inputSchema", {})
            print(
                f"  {tool['name']}: args={list(schema.get('properties', {}))}, "
                f"required={schema.get('required', [])}"
            )

        print("\n[4] tools/call: invoke café retrieval across the process boundary")
        result = request(
            process,
            3,
            "tools/call",
            {
                "name": "search_cafe",
                "arguments": {
                    "query": "Can my dog wait somewhere while I am inside?",
                    "top_k": 1,
                    "improved": True,
                },
            },
        )["result"]
        content = result.get("content", [])
        for item in content:
            print(f"Tool result isError={result.get('isError', False)}: {item.get('text', '')}")
    finally:
        if process.stdin is not None:
            try:
                process.stdin.close()
            except BrokenPipeError:
                # The child may already have exited while reporting a protocol error.
                pass
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
