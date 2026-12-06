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

`src/client/agent.py` contains the visible Python decision/action/observation loop. Each model turn gives Ollama the request, accumulated conversation and tool history, and the discovered MCP tool schemas. Python validates and executes requested calls sequentially, appends each result to history, and asks the model what to do next. The loop supports multiple calls, bounds repeated identical calls, and stops safely at its configured model-turn limit. The trace labels each tool action separately, including calls returned together in one model response.

Run the challenge about visiting with a cat, food options, and allergy considerations:

```powershell
uv run python steps/05_react_agent.py --challenge --max-iterations 8
```

The challenge mode requires three distinct successful searches before a final answer. The model may request several searches in a batch; Python still validates and executes each search itself, records the outputs, then asks the model for its next decision. The final response must distinguish document-supported facts from unknown details, avoid inferring cat access from the dog policy, and recommend confirming personal allergy concerns with café staff. Review the actual evidence and trace emitted by your run.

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

The observed runs and the limits of what they demonstrate are recorded in [`docs/evidence/user-run-2026-12-06.md`](docs/evidence/user-run-2026-12-06.md) and [`docs/evidence/user-run-2026-12-06-followup.md`](docs/evidence/user-run-2026-12-06-followup.md). The user-provided Part A comparison showed source passages returned for baseline and chunked retrieval. Raw JSON-RPC and MCP SDK runs showed successful initialization, tool discovery, and retrieval calls. In an earlier Part C run, the Friday-hours question received a cited answer. In the latest `steps/04_rag.py --all` run, all seven final answers abstained even though some retrieved passages contained relevant facts. This shows retrieval worked, but does not demonstrate successful final answer generation for those questions. The recorded Part D trace made three real retrieval calls for the challenge request, then abstained despite receiving source text. A dietary citation safeguard was added after that run and has not yet been confirmed by a new live run. Scripted test fixtures are not live retrieval evidence. The requirement audit, report, and detailed part documentation are in `docs/`.

To reproduce the latest Part C run:

```powershell
uv run python steps/04_rag.py --all
```

For Parts C and D, Ollama must be installed, running, and have the configured model available. See [Setup and configuration](#setup-and-configuration). Do not describe the latest Part C output as seven successful answers; it ended in abstentions.

**Demo video:**[ _recording._](https://drive.google.com/file/d/1b0jTiIQB-Bguj1H1C7ODlCSMaECTdtus/view?usp=sharing)
