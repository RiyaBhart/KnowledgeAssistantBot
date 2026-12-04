# Assignment A–D requirement audit

Status key: **Implemented** means the code/documentation is present; it does not imply an end-to-end run. **Evidence missing** means a live observed result is required and is not present in this repository. **Partial** means some part is present but does not fully meet the request.

## Part A — RAG retrieval

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Load supplied café files and explain which files/how text is handled | `src/server/indexer.py:load_text_files`; `docs/part-a.md` | Implemented | Seven source `.txt` files exist under `data/documents/`; code reads sorted, non-empty UTF-8 `.txt` files. No indexed run observed here. |
| Embed with intended project model and explain embeddings/semantic search | `src/server/indexer.py:index_documents`; `src/server/config.py`; `docs/part-a.md` | Implemented in code/docs | Uses `intfloat/multilingual-e5-small`, E5 passage/query prefixes and Chroma embedding function. Model was not downloaded/run in this environment. |
| Store in ChromaDB repeatably; avoid stale/duplicate records | `src/server/indexer.py:_replace_collection`, `index_documents` | Implemented in code | Collections are deleted/recreated on ingestion. No database run observed. |
| Top-K similarity retrieval with inspectable text/metadata | `src/server/retrieval.py:search`; `tools/query_chromadb.py` | Implemented in code | Source, distance, metadata and text are printed by comparison/query scripts. Search was not run here. |
| Add one improvement and compare it to baseline | Whole-file and chunked collections; `steps/02_compare_retrieval.py`; `docs/part-a.md` | Improvement implemented; measured comparison missing | Script contains six questions over both collections, including a paraphrase. No actual baseline-vs-chunk output or measured relevance assessment exists here. `docs/part-a.md` explicitly labels one historical starter sample, not a local run. |
| Run at least five questions and record retrieved results/relevance | `steps/02_compare_retrieval.py`; `docs/part-a.md` | Evidence missing | Six prompts are configured, but no genuine output file/transcript or per-question observed relevance assessment is included. |
| Explain load, embedding, Chroma, search, top-K, exact setup | README and `docs/part-a.md` | Implemented | Commands are documented. |

## Part B — MCP and raw JSON-RPC

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Explain initialization exchange and `tools/list` / `tools/call` | `steps/02_mcp_raw.py`; `docs/part-b.md` | Implemented in code/docs | The raw client sends initialize, initialized notification, list, and call requests. No captured server responses. |
| Validate methods/arguments and report malformed/unsupported requests | Raw client response checks; SDK server validation in `src/server/main.py` | Partial | Tool arguments have checks and raw client validates response envelopes. Requests are sent as fixed known-good calls; there is no separate raw server-side method/argument validator because raw client uses the SDK server dispatcher. |
| MCP SDK server/client use intended stdio transport and two useful tools | `src/server/main.py`; `steps/03_mcp_sdk.py` | Implemented in code | Three real retrieval/source tools are registered. Neither server/client was executable in the configured environment. |
| Actual sanitized SDK request/response trace | `docs/part-b.md` | Evidence missing | Documentation explains exact reproduction, but intentionally contains no claimed trace. |
| Identify server/client and keep retrieval separate from MCP | `src/server/retrieval.py`; `src/server/main.py`; docs | Implemented | MCP wrappers delegate to shared retrieval functions. |

## Part C — LLM + MCP grounded answers

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Document question → model tool choice → MCP → retrieval → grounded answer | `steps/04_rag.py`; `docs/part-c.md` | Implemented in code/docs | Sequence is documented; no live execution. |
| At least five supported café test questions | `steps/04_rag.py:TEST_QUESTIONS` | Implemented | Seven questions are configured. |
| Include an absent/out-of-scope question and safeguard against guessing | Accessibility question; `GROUNDED_ANSWER_INSTRUCTIONS`; quote validator | Implemented in code | Exact quote validation and abstention exist. Actual out-of-scope model behavior is not observed. |
| Make tool decision and evidence inspectable/citations traceable | `answer_question`; `client.rag_utils` | Implemented in code | Prints tool choice and retrieved passages, validates exact source quotes. No live result transcript. |
| Actually run at least five questions and assess evidence/answers | `--all` mode | Evidence missing | No actual model calls or results in repository. |
| Exact setup/run instructions and verified status | `docs/part-c.md` | Implemented | It explicitly records dependency/service blockers. |

## Part D — iterative agent

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Visible Python loop; LLM decides, application validates/executes, observations return to history | `src/client/agent.py:run_agent_loop` | Implemented in code | Explicit `for` loop, app-side schema validation and MCP invocation, appended tool observations. No live run. |
| Preserve history; multiple calls; max steps; handle malformed/invalid/error/empty results | `src/client/agent.py` | Implemented in code | Branches record errors and safe stop. Deterministic unit tests exist but async test runner did not complete in this environment. |
| Prevent repeated identical calls while allowing different arguments | `MAX_IDENTICAL_CALLS`, call signatures | Implemented in code | A test is present but not executed successfully here. |
| Ground final response and state unknowns; allergy staff guidance; no invented pet policy | `AGENT_INSTRUCTIONS`, `_final_answer`, shared quote validator | Implemented in code | Challenge-mode test fixture is mocked and is not execution evidence. |
| Challenge produces 3+ iteration actual trace with real tool outputs and next decisions | `steps/05_react_agent.py --challenge`; `docs/part-d.md` | Evidence missing | Command is documented, but Dependency sync is blocked on a timeout downloading `pywin32`; required packages and Ollama service are unavailable. No real trace exists. |
| Multi-tool and short final-answer examples | `docs/part-d.md` | Commands/examples documented; execution evidence missing | No observed model decisions. |
| Real limitation, mitigation, video checklist | `docs/part-d.md` | Implemented in documentation | No video recorded. |

## Submission artifacts and environment

| Requirement | Status | Evidence / next step |
|---|---|---|
| 2–4 page report | Present, but live findings remain pending | `docs/assignment-report.md` summarizes each part and explicitly separates implemented behavior from observed evidence. |
| Genuine screenshots/terminal outputs | Partial | `docs/evidence/local-verification.md` records real syntax/helper-check output and the actual missing-`uv` failure. No screenshots or live project traces exist. Capture screenshots/terminal output from real retrieval, MCP, LLM, and agent runs; do not use fixtures/mock tests as those traces. |
| Run relevant checks where feasible | Partial verification | Python syntax/TOML parsing, a Part C module import/question inventory, and a synchronous schema/quote check passed. Genuine command output and limitations are recorded in `docs/evidence/local-verification.md`. `uv` 0.13.12 is installed; sync timed out on the Windows `pywin32` wheel, and `chromadb`, `sentence_transformers`, `mcp`, `ollama`, and `pytest` remain unavailable in the project environment. The async tests hang at Windows asyncio socket-pair initialization before executing the test body. |

## Focused completion plan

1. Add the missing 2–4 page report and make the evidence status explicit.
2. Preserve the implemented code and runnable commands; no measured retrieval output, MCP transcript, LLM answer, ReAct trace, screenshot, or video will be fabricated.
3. After installing `uv`, project dependencies, the embedding model, and a local Ollama model/service, run the Part A comparison, both Part B clients, Part C `--all`, and Part D challenge. Save genuine outputs, assess each question, then update this checklist/report with observed results.
