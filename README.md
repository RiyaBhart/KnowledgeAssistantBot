# Knowledge Assistant Bot — AI Engineering Assignment (Parts A–D)

This project builds a café question-answering system in four stages: semantic retrieval (RAG), MCP tool exposure, LLM-grounded answers, and an explicit iterative tool-using agent. The café source documents are in `data/documents/`; implementation is organized in `src/` and `steps/`.

## Part A — RAG retrieval

`src/server/indexer.py` loads the seven UTF-8 café `.txt` files and creates two persistent ChromaDB collections. The baseline stores each file as one record. The improved collection stores overlapping chunks with source and offset metadata. Both use the `intfloat/multilingual-e5-small` embedding model. `src/server/retrieval.py` embeds a question and performs cosine-distance similarity search, returning the nearest `top_k` passages with source metadata.

Run the six-question baseline-versus-chunk comparison with:

```powershell
uv run python -m server.indexer
uv run python steps/02_compare_retrieval.py --top-k 3
```

The comparison prints retrieved text, source, distance, and metadata for both collections. Inspect the returned passages and record whether they actually answer each question; distance alone is not a relevance judgment.

## Part B — MCP tools

`src/server/main.py` is the MCP stdio server. It exposes `search_cafe`, `list_cafe_documents`, and `read_cafe_document`, delegating retrieval and document access to `src/server/retrieval.py`. The raw JSON-RPC walkthrough sends initialization, `tools/list`, and `tools/call` messages directly. The SDK client performs the same flow with MCP's `ClientSession`.

```powershell
uv run python steps/02_mcp_raw.py
uv run python steps/03_mcp_sdk.py
```

## Part C — LLM-grounded RAG

`steps/04_rag.py` asks the configured Ollama model to choose a retrieval tool, validates the arguments, calls the MCP server, displays retrieved evidence, and requests a final answer grounded in that evidence. The application checks that answer citations contain exact quotes from the cited retrieved sources and abstains when it cannot validate them. Seven questions cover café topics, including an out-of-scope accessibility question.

```powershell
uv run python steps/04_rag.py --all
```

## Part D — iterative agent

`src/client/agent.py` contains the visible Python decision/action/observation loop. Each iteration gives Ollama the request, accumulated conversation and tool history, and the discovered MCP tool schemas. Python validates and executes one tool request, appends its result to history, and asks the model what to do next. The loop supports multiple calls, bounds repeated identical calls, and stops safely at its iteration limit.

Run the challenge about visiting with a cat, food options, and allergy considerations:

```powershell
uv run python steps/05_react_agent.py --challenge --max-iterations 8
```

The challenge mode requires three distinct successful searches before a final answer. The model must distinguish document-supported facts from unknown details, avoid inferring cat access from the dog policy, and recommend confirming personal allergy concerns with café staff. Review the actual evidence and trace emitted by your run.

## Setup and configuration

Requirements: Python 3.11+, `uv`, and Ollama for Parts C and D. Install Ollama for Windows from [ollama.com/download/windows](https://ollama.com/download/windows). Open a new PowerShell window after installation and verify `ollama --version`.

From the project root (the directory containing `pyproject.toml`):

```powershell
uv sync
ollama pull qwen3:1.7b
uv run python -m server.indexer
```

The Windows Ollama app may start the local service automatically. If it is not running, start `ollama serve` in a separate terminal. The first indexing run downloads the embedding model. Configuration can be supplied through `RAG_DOCUMENTS_PATH`, `RAG_CHROMA_PATH`, `OLLAMA_HOST`, `OLLAMA_MODEL`, and `RAG_MAX_AGENT_ITERATIONS`.

A notebook walkthrough of these same repository components is in [`assignment.ipynb`](assignment.ipynb). Run its cells in order with this directory as the working directory.

## Verification and evidence

The implementation and commands are present, but live ChromaDB retrieval, MCP exchanges, Ollama answers, and the multi-iteration challenge must be run in an environment with the dependencies and services available. Do not treat scripted test fixtures as live retrieval evidence. See [`docs/assignment-audit.md`](docs/assignment-audit.md) for requirement status, [`docs/assignment-report.md`](docs/assignment-report.md) for the report, and [`docs/evidence/local-verification.md`](docs/evidence/local-verification.md) for checks and setup limitations observed during development. Detailed explanations for each part are in `docs/part-a.md` through `docs/part-d.md`.

**Demo video:** 

