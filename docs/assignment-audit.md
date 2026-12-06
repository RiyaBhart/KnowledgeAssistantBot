# Assignment A–D requirement audit

Status key: **Implemented** means the code/documentation is present; it does not imply an end-to-end run. **Evidence missing** means a live observed result is required and is not present in this repository. **Partial** means some part is present but does not fully meet the request.

## Part A — RAG retrieval

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Load supplied café files and explain which files/how text is handled | `src/server/indexer.py:load_text_files`; `docs/part-a.md` | Implemented | Seven source files exist. User-provided run indexed 7 baseline files and 26 chunks; the full comparison is in `docs/evidence/user-run-2026-12-06.md`. |
| Embed with intended project model and explain embeddings/semantic search | `src/server/indexer.py:index_documents`; `src/server/config.py`; `docs/part-a.md` | Implemented in code/docs | Uses `intfloat/multilingual-e5-small`, E5 passage/query prefixes and Chroma embedding function. The user run completed the configured index and comparison, so the embedding pipeline ran on their machine. |
| Store in ChromaDB repeatably; avoid stale/duplicate records | `src/server/indexer.py:_replace_collection`, `index_documents` | Implemented in code | Collections are deleted/recreated on ingestion. User run recreated and counted 7 baseline records and 26 improved chunks. |
| Top-K similarity retrieval with inspectable text/metadata | `src/server/retrieval.py:search`; `tools/query_chromadb.py` | Implemented in code | Source, distance, metadata and text are printed by comparison/query scripts. User run performed top-K search for six questions and printed passages/metadata. |
| Add one improvement and compare it to baseline | Whole-file and chunked collections; `steps/02_compare_retrieval.py`; `docs/part-a.md` | Improvement implemented; one observed comparison recorded | User-provided run shows both versions returned relevant sources in all six top-three sets. Chunks were more focused in several cases but did not improve all top ranks/distances; see the evidence table. |
| Run at least five questions and record retrieved results/relevance | `steps/02_compare_retrieval.py`; `docs/part-a.md` | Observed run recorded | Six questions, source rankings, distances, and relevance assessments are summarized in `docs/evidence/user-run-2026-12-06.md`. |
| Explain load, embedding, Chroma, search, top-K, exact setup | README and `docs/part-a.md` | Implemented | Commands are documented. |

## Part B — MCP and raw JSON-RPC

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Explain initialization exchange and `tools/list` / `tools/call` | `steps/02_mcp_raw.py`; `docs/part-b.md` | Implemented in code/docs | User trace shows successful initialize and `tools/list`; pre-fix `tools/call` returned an MCP tool error. The failure and fix are recorded in the user-run evidence file. |
| Validate methods/arguments and report malformed/unsupported requests | Raw client response checks; SDK server validation in `src/server/main.py` | Partial | Tool arguments have checks and raw client validates response envelopes. Requests are sent as fixed known-good calls; there is no separate raw server-side method/argument validator because raw client uses the SDK server dispatcher. |
| MCP SDK server/client use intended stdio transport and two useful tools | `src/server/main.py`; `steps/03_mcp_sdk.py` | Implemented; partial live verification | User successfully initialized and listed tools using both clients; actual search calls failed before the wrapper argument fix. |
| Actual sanitized SDK request/response trace | `docs/part-b.md` | Partial evidence | A genuine post-fix raw/SDK trace with `isError=false` and `faq.txt` passage is in the follow-up evidence file. |
| Identify server/client and keep retrieval separate from MCP | `src/server/retrieval.py`; `src/server/main.py`; docs | Implemented | MCP wrappers delegate to shared retrieval functions. |

## Part C — LLM + MCP grounded answers

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Document question → model tool choice → MCP → retrieval → grounded answer | `steps/04_rag.py`; `docs/part-c.md` | Implemented in code/docs | User ran `--all`; model decisions and MCP calls were observed, but retrieval failed before the code fix. |
| At least five supported café test questions | `steps/04_rag.py:TEST_QUESTIONS` | Implemented | Seven questions are configured. |
| Include an absent/out-of-scope question and safeguard against guessing | Accessibility question; `GROUNDED_ANSWER_INSTRUCTIONS`; quote validator | Implemented in code | Out-of-scope prompt was run, but MCP retrieval failed; the displayed abstentions are not valid evidence of document absence. |
| Make tool decision and evidence inspectable/citations traceable | `answer_question`; `client.rag_utils` | Implemented in code | User output records tool choices and the MCP error; successful source evidence and answer remain to be captured after the fix. |
| Actually run at least five questions and assess evidence/answers | `--all` mode | Partial observed run | A post-fix run answered the Friday-hours question correctly. Its plant-based answer cited a menu listing without dietary classification evidence, then the run was stopped at Wi-Fi. Dietary retrieval defaults and a direct-evidence safeguard have since been added; complete `--all` run pending. |
| Exact setup/run instructions and verified status | `docs/part-c.md` | Implemented | It explicitly records dependency/service blockers. |

## Part D — iterative agent

| Requirement | Code/documentation | Status | Actual evidence in this repository |
|---|---|---|---|
| Visible Python loop; LLM decides, application validates/executes, observations return to history | `src/client/agent.py:run_agent_loop` | Implemented; user tested pre-fix | Actual challenge run showed the loop, multi-call rejection, and safe stop. It did not execute a tool. |
| Preserve history; multiple calls; max steps; handle malformed/invalid/error/empty results | `src/client/agent.py` | Implemented in code | Branches record errors and safe stop. Deterministic unit tests exist but async test runner did not complete in this environment. |
| Prevent repeated identical calls while allowing different arguments | `MAX_IDENTICAL_CALLS`, call signatures | Implemented in code | A test is present but not executed successfully here. |
| Ground final response and state unknowns; allergy staff guidance; no invented pet policy | `AGENT_INSTRUCTIONS`, `_final_answer`, shared quote validator | Implemented in code | Challenge-mode test fixture is mocked and is not execution evidence. |
| Challenge produces 3+ iteration actual trace with real tool outputs and next decisions | `steps/05_react_agent.py --challenge`; `docs/part-d.md` | Partial; post-fix run pending | User run produced three sequential real retrievals for the challenge but the final response abstained. Partial-answer prompting and validation have since been fixed; capture a further run to verify grounded food/allergy claims and the not-established cat policy. |
| Multi-tool and short final-answer examples | `docs/part-d.md` | Commands/examples documented; execution evidence missing | No observed model decisions. |
| Real limitation, mitigation, video checklist | `docs/part-d.md` | Implemented in documentation | No video recorded. |

## Submission artifacts and environment

| Requirement | Status | Evidence / next step |
|---|---|---|
| 2–4 page report | Present, but live findings remain pending | `docs/assignment-report.md` summarizes each part and explicitly separates implemented behavior from observed evidence. |
| Genuine screenshots/terminal outputs | Partial | User-provided live terminal output is summarized in `docs/evidence/user-run-2026-12-06.md`; it contains retrieval comparison plus pre-fix MCP/LLM/agent failures. No screenshots/video or successful post-fix traces exist yet. |
| Run relevant checks where feasible | Partial verification | Python syntax/TOML parsing, a Part C module import/question inventory, and a synchronous schema/quote check passed. Genuine command output and limitations are recorded in `docs/evidence/local-verification.md`. `uv` 0.13.12 is installed; sync timed out on the Windows `pywin32` wheel, and `chromadb`, `sentence_transformers`, `mcp`, `ollama`, and `pytest` remain unavailable in the project environment. The async tests hang at Windows asyncio socket-pair initialization before executing the test body. |

## Focused completion plan

1. Re-run Part B, Part C, and Part D after updating the project files; retain the successful outputs and assess the actual answers.
2. Capture genuine screenshots/video and replace the demo link placeholder after recording. No post-fix success is claimed yet.
