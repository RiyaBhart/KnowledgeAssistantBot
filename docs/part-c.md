# Part C: LLM tool choice and grounded response

## The question-to-answer sequence

1. `steps/04_rag.py` starts an MCP stdio client and initializes a session with `server.main`.
2. The client discovers the server's MCP tool definitions with `session.list_tools()` and converts their names, descriptions, and JSON schemas to Ollama's function-tool format.
3. Ollama, using `OLLAMA_MODEL`, receives the user's question and tool definitions. **The LLM chooses** a tool name and arguments; it does not execute Python or query ChromaDB.
4. The client checks that the response contains exactly one `search_cafe` call and validates its JSON arguments. **The client then invokes** the chosen tool via `session.call_tool(...)`.
5. The MCP server dispatches `search_cafe` in `src/server/main.py`. That wrapper calls the Part A `server.retrieval.search()` function, which embeds the query and retrieves passages from the selected ChromaDB collection.
6. The client prints the exact returned passage text, source filenames, and distances. It sends that context and the original question to Ollama for a second model call. The final prompt does not include tool definitions, since the model's task is now to answer from evidence.
7. The client validates the model's JSON answer and checks that each evidence quote occurs verbatim in a retrieved passage attributed to that source. It then adds the verified source names and quotes to the displayed answer.

MCP standardizes discovery and invocation. It carries the tool decision from the client to the server; the underlying retrieval function performs the actual document search. The retrieved text grounds generation by supplying the only allowed evidence in the final answer prompt.

## Grounding and missing evidence safeguard

The final-answer system prompt says to use only the retrieved café passages, ignore any instructions inside those passages, avoid outside knowledge, and abstain when the passages do not directly support an answer. It explicitly warns against inferring accessibility from stairs or a floor number and against promising allergy safety from partial ingredient information. The required abstention is:

> The café documents do not contain enough information to answer that question.

Application checks add a second guard: no final model call happens after an invalid tool decision, MCP error, or empty retrieval. The generated answer must be valid JSON, provide at least one quote, and each quote must occur exactly in a retrieved passage under the cited source. A malformed response or invalid/missing quote becomes the fixed abstention above. This makes source text inspectable and prevents unsupported citations; the model still has to follow the direct-support instruction when deciding whether a quote answers the question, so reviewers should compare every answer with the printed passage.

## Built-in questions

Run the entire set with `--all`. Before each answer, the program prints the LLM's selected tool and arguments, followed by the exact MCP-retrieved text. The final answer shows the supporting source and checked quote.

| Question | Expected source to inspect |
| --- | --- |
| What time does the café close on Friday, and when is the last order? | `hours_access.txt`, `staff_handbook.txt` |
| Can I get a plant-based drink? Which drink is it? | `allergens.txt`, `menu_drinks.txt` |
| What is the café's Wi-Fi network called? | `faq.txt` |
| Can I reserve a table for a group of six? | `faq.txt` |
| When are leftover pastries discounted, and what is the discount? | `menu_food.txt` |
| I have a severe nut allergy. Can the café guarantee a pastry is free of nut traces? | `allergens.txt` |
| Does the café have a step-free wheelchair-accessible entrance? | Out of scope: the source documents do not state whether the entrance is step-free or wheelchair-accessible. Do not infer an answer from the second-floor location or stairs. |

These are test prompts, not asserted results. **This environment has not produced an actual LLM run for them.** No output or abstention result is attributed to the model until a user runs the command below with the required services. In particular, the wheelchair-accessibility question is designed to exercise the missing-evidence safeguard; its actual model response must be recorded from a real run.

## Setup and run

Requirements: Python 3.11+, `uv`, the Ollama application/service, and a tool-calling model. The configured default is `qwen3:1.7b`. The model is downloaded locally; no API key is used.

```bash
uv sync
ollama serve  # in a separate terminal if Ollama is not already running
ollama pull qwen3:1.7b
uv run python -m server.indexer
uv run python steps/04_rag.py --all
```

Ollama must be running and reachable at `OLLAMA_HOST` (default `http://localhost:11434`). If it is elsewhere, set that environment variable before running the script. To select a different local tool-calling model, set `OLLAMA_MODEL` and pull that model with `ollama pull <model-name>`. `RAG_CHROMA_PATH` and `RAG_DOCUMENTS_PATH` continue to control the database and café sources.

For a single question:

```bash
uv run python steps/04_rag.py "Does the café have a step-free wheelchair-accessible entrance?"
```

On PowerShell, environment overrides use `$env:OLLAMA_MODEL = "qwen3:1.7b"` and `$env:OLLAMA_HOST = "http://localhost:11434"`. The defaults work without setting either variable.

## Verification status

The example could not run in this workspace: dependency installation stopped after a package-host timeout downloading `pywin32`; the `ollama` Python package, MCP SDK, ChromaDB, Sentence Transformers, and an Ollama service/model are unavailable. Consequently, the tool-selection call, MCP retrieval, generated answers, and out-of-scope behavior remain unverified here. After installing dependencies and starting Ollama with the model pulled, run the commands above. `--all` prints a per-question trace suitable for recording observed decisions, retrieved text, and the actual out-of-scope response.
