# AI Engineering Assignment Report: Café RAG, MCP, and Tool-Using Agent

## Project overview

This repository extends the supplied café starter project through four stages. Part A indexes the provided café text files and searches them with embeddings. Part B makes retrieval and source-reading functions discoverable through MCP. Part C asks a local language model to choose a retrieval tool and form a cited answer. Part D keeps making explicit tool decisions in a Python loop until the model answers or a step bound is reached.

The code and the observed evidence have different completion levels. The implementation, runnable commands, and walkthrough documentation are present. The authoring environment lacked dependencies, but the user later supplied genuine terminal output from their own run. It completed Part A and exercised Parts B–D; several later stages failed because of a bug now fixed. Those observations and limitations are recorded separately. The full requirement checklist is in `docs/assignment-audit.md`.

## Part A: document retrieval

`src/server/indexer.py` reads sorted, non-empty `.txt` files from `data/documents/` as UTF-8. The supplied set contains `allergens.txt`, `faq.txt`, `hours_access.txt`, `menu_drinks.txt`, `menu_food.txt`, `staff_handbook.txt`, and `story.txt`. It prepares two ChromaDB collections. The baseline stores one complete file per record. The improved collection stores overlapping 500-character chunks, with source filename, chunk index, and character offset metadata. Before inserting records, the indexer deletes and recreates the two named collections, avoiding duplicate appends and stale source entries on a subsequent run.

The project uses `intfloat/multilingual-e5-small`. It maps passages and queries into vectors, with the `passage: ` and `query: ` prefixes expected by this E5 model. The vector represents learned semantic features; ChromaDB compares a query vector with stored vectors by cosine distance and returns the closest records. `top_k` bounds the number of results. The returned objects retain source text, source metadata, and distance so a person can judge whether the match is useful.

Chunking is the selected retrieval improvement. It can let a short relevant section rank without competing with unrelated sections from an entire file; overlap carries text across chunk boundaries. `steps/02_compare_retrieval.py` is set up to compare the baseline and chunked collection for six prompts, including the paraphrase “I want something warm to drink because it is freezing outside.” The source describes espresso as “steaming” without using “warm” or “freezing,” making this a concrete semantic-search example to inspect.

**Observed result:** the user-provided run indexed 7 baseline files and 26 chunks, then searched six questions against both collections. Both returned a useful source in all six top-three sets, but both ranked an unrelated drink file first for Friday closing. Chunking returned more focused passages for dog policy, Wi-Fi, and pastry discount; the semantic warm-drink paraphrase retrieved `menu_drinks.txt` in both versions. Exact rankings, distances, and assessments are in `docs/evidence/user-run-2026-12-06.md`. This sample shows focusedness benefits, not a uniform ranking improvement.

## Part B: MCP boundary

`src/server/main.py` is the MCP server. Its `search_cafe` tool delegates to `server.retrieval.search`; `list_cafe_documents` and `read_cafe_document` expose the actual configured `.txt` files. Thus MCP describes how a client discovers and invokes functions, while the retrieval module carries out the search. The server uses stdio, matching the starter walkthrough.

`steps/02_mcp_raw.py` is a small hand-written JSON-RPC client to the SDK server. It sends an `initialize` request containing protocol version, empty client capabilities, and client identity. The response provides the negotiated version, server identity, and server capabilities. The client follows with the `notifications/initialized` notification, then calls `tools/list` to discover names and schemas and `tools/call` to invoke `search_cafe`. The request IDs are matched with server responses. `steps/03_mcp_sdk.py` runs the same initialize/list/call flow through `ClientSession` and `stdio_client`.

**Observed result:** the user ran both clients. Initialization and tool discovery succeeded, exposing three tools. The raw and SDK search calls returned `isError=true` because the wrapper passed `query=` to a function expecting `question=`. That bug is fixed in the updated project. The post-fix successful result is recorded in `docs/evidence/user-run-2026-12-06-followup.md`.

## Part C: grounded language-model answers

`steps/04_rag.py` starts the MCP client, obtains tool schemas, and asks Ollama to select a `search_cafe` call. Python validates the returned arguments and invokes the MCP server; the server delegates to Part A retrieval. The client prints retrieved source passages, sends those passages and the question to Ollama, then checks the model's JSON and exact source quotes before showing the answer. A malformed decision, failed/empty retrieval, malformed answer, or quote absent from its cited source leads to abstention.

Seven questions are configured, covering hours, plant-based drinks, Wi-Fi, reservations, pastry discounts, nut-allergy information, and an out-of-scope step-free accessibility question. The prompt warns against inferring accessibility or allergy guarantees from partial evidence. The quote validator checks that a quotation occurs in a source passage; it cannot prove that the model's interpretation is entailed by the quote, so a reviewer must still compare the answer with the passage.

**Observed result:** the user ran all seven questions using `qwen3:1.7b`. The model selected tools, including multiple calls for some questions, but MCP returned the same retrieval error. The script abstained after failed retrieval. Those abstentions do not show that answers were absent from the café documents. The client now handles multiple valid search calls; successful post-fix answers and out-of-scope behavior remain to be checked.

## Part D: iterative agent

`src/client/agent.py:run_agent_loop` contains the visible bounded Python loop. On each pass, Ollama sees the original request, conversation/tool history, and tool schemas discovered from MCP. The model can request one or more tools or return a final response. Python validates and executes any returned batch sequentially, records each result, then requests its next model decision. Python checks the tool name and validates arguments against the discovered JSON schema before invocation. It appends the assistant tool request and tool observation to history and sends that history on the next pass. Identical name/argument calls are limited, changed arguments remain possible, and the configured iteration limit ends with a safe stop. Tool failures, malformed decisions, invalid names/arguments, and empty responses are represented as observations instead of successes.

The challenge mode uses the requested cat, food, and allergy question and requires three distinct successful searches before allowing a final response. The final response must separate confirmed information from not-established details and cite exact quotes from retrieved evidence. Instructions prohibit inferring cat access from the dog rule and advise a visitor to confirm personal allergy concerns with café staff. A practical limitation remains: nearest-vector retrieval may return text that does not answer the question, and exact-quote validation does not prove the model's surrounding claim follows from the quote. Focused searches, visible evidence, human review, and staff confirmation mitigate this risk.

**Observed result:** the user’s real challenge run showed Ollama returning three calls together. The previous agent rejected them and reached its step limit without retrieving evidence. The updated loop processes tool-call batches sequentially; a post-fix live trace is still required to verify successful retrieval and a grounded answer. No screenshot or video has been recorded.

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
