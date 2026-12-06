# Part B: expose retrieval through MCP

## Components

- **MCP server:** `src/server/main.py`. It registers tools with the starter's MCP SDK server API and uses stdio as its transport. It keeps stdout reserved for JSON-RPC; its startup note goes to stderr.
- **Underlying retrieval:** `src/server/retrieval.py`. Its search, list, and document-reading functions work independently of the MCP layer. The MCP server calls these functions rather than reimplementing ChromaDB queries.
- **Raw JSON-RPC client:** `steps/02_mcp_raw.py`. It starts the server as a child process, serializes requests itself, writes one JSON object per line to stdin, and reads the matching response line from stdout.
- **SDK client:** `steps/03_mcp_sdk.py`. It starts the same child process through `stdio_client` and calls `ClientSession` methods.

The raw example is a hand-written protocol client talking to the starter's MCP server. It does not implement a second protocol or a separate raw server. The SDK server provides method routing and calls the same tools whichever client connects.

## Initialization and JSON-RPC flow

The raw client first sends an `initialize` request with JSON-RPC version `2.0`, request ID `1`, the protocol version it supports, empty client capabilities, and its client name/version. The server's response reuses ID `1` and reports its negotiated protocol version, server identity (`wandering-kettle-rag`), and capabilities. The client then sends `notifications/initialized` without an ID; because it is a notification, it does not wait for a response. This completes the handshake before the client requests anything else.

Next, `tools/list` asks the server to describe its available tools. In this implementation the SDK generates each name from the function name, its description from the docstring, and its JSON input schema from type hints and defaults. `tools/call` sends a tool name and argument object. The server dispatches the function and returns its text as tool content. Request IDs let the raw client pair each response with the request that produced it.

The SDK client performs the same sequence with `session.initialize()`, `session.list_tools()`, and `session.call_tool(...)`. The SDK also sends the initialized notification and manages JSON serialization and request IDs.

## Tools exposed

| Tool | Inputs | Backed by |
| --- | --- | --- |
| `search_cafe` | `query` (required string), `top_k` (integer 1-10, default 3), `improved` (boolean, default false) | `server.retrieval.search`; returns actual retrieved text, source filename, and distance from the baseline or chunked ChromaDB collection |
| `list_cafe_documents` | No arguments | `server.retrieval.list_documents`; lists the actual source `.txt` files |
| `read_cafe_document` | `name` (required exact `.txt` filename) | `server.retrieval.get_document`; reads the named source file and rejects path traversal or missing names |

The SDK advertises argument types/defaults in each tool's input schema. The server also validates non-empty query text, `top_k` bounds and types, the `improved` boolean, and exact document names. Invalid function arguments produce a tool error; unsupported MCP methods and malformed JSON-RPC envelopes are handled by the MCP SDK's protocol dispatcher. The raw client independently checks response JSON, JSON-RPC version, matching ID, and result/error shape so a malformed response is reported clearly.

MCP standardizes how the client discovers and invokes a tool. The tool's underlying function performs the café document lookup; MCP does not itself search the documents.

## Run and inspect a call

Install dependencies and build both indexes first:

```bash
uv sync
uv run python -m server.indexer
```

Then run either client; each starts the stdio server as a child process:

```bash
uv run python steps/02_mcp_raw.py
uv run python steps/03_mcp_sdk.py
```

Both clients list the discovered tools and call `search_cafe` with the question “Can my dog wait somewhere while I am inside?”, `top_k=1`, and `improved=true`. The raw client prints the JSON request/response lines; long JSON lines are explicitly marked as truncated. The SDK client prints the server/protocol, tool schemas, and returned tool text. Set `RAG_CHROMA_PATH` or `RAG_DOCUMENTS_PATH` before `uv sync`/run if using non-default locations. No API key or LLM service is required for these MCP calls.

### Trace status

The user supplied both a pre-fix failure trace and a post-fix successful trace. After changing the wrapper to pass `question=query`, raw JSON-RPC `tools/call` and SDK `session.call_tool` both returned `isError=false` with `faq.txt` text. The observed outputs are summarized in [`docs/evidence/user-run-2026-12-06-followup.md`](evidence/user-run-2026-12-06-followup.md). Run the clients again if you need a fresh trace for the video:

```bash
uv sync
uv run python -m server.indexer
uv run python steps/02_mcp_raw.py
```

The first command needs network access to install the Python packages; indexing also downloads the configured embedding model from Hugging Face (no credential is normally needed). After those steps succeed, the raw client prints the actual `initialize`, `notifications/initialized`, `tools/list`, and `tools/call` traffic. The response contains café retrieval text and no credentials. No example request/response is presented here as if it had been captured locally.
