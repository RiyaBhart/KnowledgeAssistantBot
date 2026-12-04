# Café RAG Assignment — Submission Guide

This folder contains the runnable project for Parts A–D, the notebook walkthrough, the supplied café documents, setup files, and report/audit documentation. Run commands from this folder (the one containing `pyproject.toml`).

## Demo video

**Demo video URL:** TODO — paste your shareable recording link here after you record the demo.

No demo link is included yet because the video has not been recorded.

## Setup

Requirements: Python 3.11+, `uv`, and Ollama for Parts C and D. Install Ollama from the [official Windows download page](https://ollama.com/download/windows). Open a new PowerShell after installation and verify `ollama --version`.

From the project folder:

```powershell
uv sync
ollama pull qwen3:1.7b
uv run python -m server.indexer
```

The Windows Ollama app may start the service automatically. If it is not available, run `ollama serve` in a separate terminal and leave it open. The first index run downloads the `intfloat/multilingual-e5-small` embedding model. It may take several minutes.

## Run each assignment part

Run after setup, from this folder:

```powershell
# Part A: compare whole-file baseline with improved chunk retrieval
uv run python steps/02_compare_retrieval.py --top-k 3

# Part B: raw JSON-RPC client and MCP SDK client
uv run python steps/02_mcp_raw.py
uv run python steps/03_mcp_sdk.py

# Part C: seven LLM questions, including an out-of-scope question
uv run python steps/04_rag.py --all

# Part D: required multi-iteration cat / food / allergy challenge
uv run python steps/05_react_agent.py --challenge --max-iterations 8

# Available automated tests
uv run pytest
```

The same sequence is available as cells in [`assignment.ipynb`](assignment.ipynb). Open the notebook with this folder as the working directory and run the cells in order. The notebook calls the existing project modules; it does not contain mock result outputs.

## What to capture for submission

Save genuine terminal output from the Part A comparison, both Part B clients, all Part C questions, and the Part D challenge. For Part A, add your relevance assessment of the returned baseline and chunked passages. Record the Part D iterations showing each selected tool, arguments, actual result, and next decision. Capture screenshots/video only from your actual runs. Then replace the demo URL placeholder above with the shareable link.

## Project documentation

- [`docs/assignment-report.md`](docs/assignment-report.md): report and known evidence gaps.
- [`docs/assignment-audit.md`](docs/assignment-audit.md): requirement-by-requirement checklist.
- [`docs/part-a.md`](docs/part-a.md) through [`docs/part-d.md`](docs/part-d.md): implementation details, safety notes, and run guidance.
- [`docs/evidence/local-verification.md`](docs/evidence/local-verification.md): checks actually run in the authoring environment and setup blocker. It is not a replacement for your live traces.

Configure paths and model with `RAG_DOCUMENTS_PATH`, `RAG_CHROMA_PATH`, `OLLAMA_HOST`, and `OLLAMA_MODEL`. The default local model is `qwen3:1.7b`; no API key is required.
