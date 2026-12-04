# AI Engineering Assignment Report: Café RAG, MCP, and Tool-Using Agent

## Project overview

This repository extends the supplied café starter project through four stages. Part A indexes the provided café text files and searches them with embeddings. Part B makes retrieval and source-reading functions discoverable through MCP. Part C asks a local language model to choose a retrieval tool and form a cited answer. Part D keeps making explicit tool decisions in a Python loop until the model answers or a step bound is reached.

The code and the observed evidence have different completion levels. The implementation, runnable commands, and walkthrough documentation are present. This workspace did not have the packages or services needed for end-to-end runs, so this report does not claim observed ChromaDB results, MCP responses, language-model answers, or an agent challenge trace. The full requirement checklist is in `docs/assignment-audit.md`.

## Part A: document retrieval

`src/server/indexer.py` reads sorted, non-empty `.txt` files from `data/documents/` as UTF-8. The supplied set contains `allergens.txt`, `faq.txt`, `hours_access.txt`, `menu_drinks.txt`, `menu_food.txt`, `staff_handbook.txt`, and `story.txt`. It prepares two ChromaDB collections. The baseline stores one complete file per record. The improved collection stores overlapping 500-character chunks, with source filename, chunk index, and character offset metadata. Before inserting records, the indexer deletes and recreates the two named collections, avoiding duplicate appends and stale source entries on a subsequent run.

The project uses `intfloat/multilingual-e5-small`. It maps passages and queries into vectors, with the `passage: ` and `query: ` prefixes expected by this E5 model. The vector represents learned semantic features; ChromaDB compares a query vector with stored vectors by cosine distance and returns the closest records. `top_k` bounds the number of results. The returned objects retain source text, source metadata, and distance so a person can judge whether the match is useful.

Chunking is the selected retrieval improvement. It can let a short relevant section rank without competing with unrelated sections from an entire file; overlap carries text across chunk boundaries. `steps/02_compare_retrieval.py` is set up to compare the baseline and chunked collection for six prompts, including the paraphrase “I want something warm to drink because it is freezing outside.” The source describes espresso as “steaming” without using “warm” or “freezing,” making this a concrete semantic-search example to inspect.

**Observed result:** the comparison has not been run in this environment. Therefore no measured improvement, ranking, retrieved passage, or per-question relevance result is reported. `docs/part-a.md` records a previously documented starter sample separately and explicitly does not present it as a local execution. To complete the empirical part, run the comparison, retain the emitted baseline and chunked passages for at least five questions, and assess each passage against the question. The output should determine whether chunking helped; the implementation alone does not establish that it improved relevance.

## Part B: MCP boundary

`src/server/main.py` is the MCP server. Its `search_cafe` tool delegates to `server.retrieval.search`; `list_cafe_documents` and `read_cafe_document` expose the actual configured `.txt` files. Thus MCP describes how a client discovers and invokes functions, while the retrieval module carries out the search. The server uses stdio, matching the starter walkthrough.

`steps/02_mcp_raw.py` is a small hand-written JSON-RPC client to the SDK server. It sends an `initialize` request containing protocol version, empty client capabilities, and client identity. The response provides the negotiated version, server identity, and server capabilities. The client follows with the `notifications/initialized` notification, then calls `tools/list` to discover names and schemas and `tools/call` to invoke `search_cafe`. The request IDs are matched with server responses. `steps/03_mcp_sdk.py` runs the same initialize/list/call flow through `ClientSession` and `stdio_client`.

**Observed result:** neither client ran here. There is no sanitized response trace to quote. `docs/part-b.md` gives commands to generate one, but a real trace still needs to be captured after dependencies and indexing are available. The code contains three useful tools, but their operation against a running MCP server remains unverified in this environment.

## Part C: grounded language-model answers

`steps/04_rag.py` starts the MCP client, obtains tool schemas, and asks Ollama to select a `search_cafe` call. Python validates the returned arguments and invokes the MCP server; the server delegates to Part A retrieval. The client prints retrieved source passages, sends those passages and the question to Ollama, then checks the model's JSON and exact source quotes before showing the answer. A malformed decision, failed/empty retrieval, malformed answer, or quote absent from its cited source leads to abstention.

Seven questions are configured, covering hours, plant-based drinks, Wi-Fi, reservations, pastry discounts, nut-allergy information, and an out-of-scope step-free accessibility question. The prompt warns against inferring accessibility or allergy guarantees from partial evidence. The quote validator checks that a quotation occurs in a source passage; it cannot prove that the model's interpretation is entailed by the quote, so a reviewer must still compare the answer with the passage.

**Observed result:** no question was actually submitted to Ollama here. The configured prompts and safeguards are implementation evidence, not test results. The out-of-scope response, tool decisions, retrieved evidence, and answer quality need to be checked in a real `--all` run.

## Part D: iterative agent

`src/client/agent.py:run_agent_loop` contains the visible bounded Python loop. On each pass, Ollama sees the original request, conversation/tool history, and tool schemas discovered from MCP. The model can request one tool or return a final response. Python checks the tool name and validates arguments against the discovered JSON schema before invocation. It appends the assistant tool request and tool observation to history and sends that history on the next pass. Identical name/argument calls are limited, changed arguments remain possible, and the configured iteration limit ends with a safe stop. Tool failures, malformed decisions, invalid names/arguments, and empty responses are represented as observations instead of successes.

The challenge mode uses the requested cat, food, and allergy question and requires three distinct successful searches before allowing a final response. The final response must separate confirmed information from not-established details and cite exact quotes from retrieved evidence. Instructions prohibit inferring cat access from the dog rule and advise a visitor to confirm personal allergy concerns with café staff. A practical limitation remains: nearest-vector retrieval may return text that does not answer the question, and exact-quote validation does not prove the model's surrounding claim follows from the quote. Focused searches, visible evidence, human review, and staff confirmation mitigate this risk.

**Observed result:** no real multi-iteration trace exists. The deterministic unit tests use scripted model responses and fake MCP results; they are controller tests, not live retrieval evidence. They could not complete here because the Windows asyncio event loop blocked while creating an internal socket pair. Although `uv` is installed, `uv sync` timed out downloading the Windows `pywin32` wheel; `mcp`, `ollama`, `chromadb`, `sentence_transformers`, and `pytest` remain absent in the project virtual environment; no Ollama service or local model is available. No screenshot or video has been recorded.

## Reproduction and remaining submission work

Install Python 3.11+, `uv`, and Ollama. From the project root, install the Python dependencies, start Ollama in its own terminal, pull the configured model, and build the index:

```bash
uv sync
ollama serve
ollama pull qwen3:1.7b
uv run python -m server.indexer
```

Then run and save the genuine outputs required for the submission:

```bash
uv run python steps/02_compare_retrieval.py --top-k 3
uv run python steps/02_mcp_raw.py
uv run python steps/03_mcp_sdk.py
uv run python steps/04_rag.py --all
uv run python steps/05_react_agent.py --challenge --max-iterations 8
uv run pytest
```

For each Part A prompt, record retrieved baseline and chunked text and a relevance judgment. Save sanitized raw and SDK traces, the seven LLM question/evidence/answer outcomes, and the Part D challenge's actual decisions, arguments, outputs, and next decisions. Capture screenshots or terminal recordings only from these genuine runs. Follow the manual recording checklist in `docs/part-d.md`; video and screenshots remain manual submission tasks.
