# Part D: iterative MCP tool-use agent

## How the loop works

The Part C example makes one model tool decision, performs one retrieval, then asks the model for an answer. Part D is an explicit, visible loop in `src/client/agent.py` (`run_agent_loop`). Each pass through `for iteration_number in range(...)` performs these steps:

1. **Decision:** `ollama_client.chat(...)` receives the original request, the full `history` accumulated so far, and schemas discovered from the MCP server. The model returns one or more tool calls, or a final answer.
2. **Action:** Python checks each requested name against the discovered tools, decodes arguments, validates them against the tool's actual input schema, and only then calls `session.call_tool(...)`. If one model response contains a batch, the application validates and executes those calls sequentially.
3. **Observation:** Python appends Ollama's assistant tool-request message and a `role=tool` result message for each call to `history`. The next model turn receives all observations. The trace shows each action, arguments, actual tool response, and either the next action in the same batch or the next model decision.

The MCP server in `src/server/main.py` owns discovery and dispatch. The MCP client is `steps/05_react_agent.py`, which starts that server over the project's stdio transport. `search_cafe` delegates to Part A's `server.retrieval.search`; `list_cafe_documents` and `read_cafe_document` expose the actual source files. MCP standardizes how the client discovers and invokes a tool. The underlying retrieval function, rather than MCP itself, searches café documents.

Available MCP tools are sent to Ollama with their discovered names, descriptions, and JSON input schemas. Invalid JSON arguments, unknown tool names, invalid arguments, MCP exceptions, and empty results become explicit observations and are not represented as successful retrieval. An identical name-and-arguments call may execute twice; a third identical request is rejected. This still permits a repeated tool with a meaningfully different query. The configured maximum counts model decision turns; the trace separately labels each tool action as an agent step. If the model returns three useful searches together, the application records three sequential action/observation steps before asking again.

## Grounding and the challenge request

The required challenge is:

> I’m planning to visit the café with my cat. Can I sit outside, what food options are available, and are there any allergy considerations I should know about?

Run it with at least four model turns. The challenge mode requires three distinct successful `search_cafe` calls before it can finish, so the printed trace contains at least three tool action/observation steps and then the final model decision. The model may request those searches in one batch or across separate turns; every tool call is still validated and executed by Python. The controller gathers source-tagged results as evidence. A final response must be valid structured JSON, state what is not established, and include exact quotes that occur in the accumulated retrieved source passages. The shared Part C validator (`client.rag_utils.validate_grounded_answer`) verifies those quotes and retains source identifiers. Invalid or unsupported evidence results in the fixed abstention.

The instructions explicitly prevent inferring a cat policy from text about dogs on the terrace. They also constrain food and allergy statements to retrieved passages and tell the model to recommend confirming individual allergy concerns with café staff. The café sources mention dogs on a small terrace, but that alone does not establish whether cats may sit outside. Allergy text is not a personal safety guarantee. The exact answer and passages must be judged from the output of a real run; this workspace has not produced an Ollama/MCP execution trace.

## Setup and commands

Requirements are Python 3.11+, `uv`, the project dependencies, and a reachable Ollama service with a tool-calling model. From the repository root:

```bash
uv sync
ollama serve  # separate terminal, only if Ollama is not already running
ollama pull qwen3:1.7b
uv run python -m server.indexer
uv run python steps/05_react_agent.py --challenge --max-iterations 8
```

The challenge command prints discovered tool schemas, each iteration, tool arguments, actual observation, next decision, and final response. To ask an ordinary question (which can finish after one useful tool call):

```bash
uv run python steps/05_react_agent.py "What time does the café close on Friday?"
```

The interactive form is `uv run python steps/05_react_agent.py`. `OLLAMA_MODEL` and `OLLAMA_HOST` configure the local model and endpoint (defaults `qwen3:1.7b` and `http://localhost:11434`). `RAG_CHROMA_PATH` and `RAG_DOCUMENTS_PATH` follow Parts A-C. `RAG_MAX_AGENT_ITERATIONS` sets the positive default iteration bound; `--max-iterations` overrides it for a run. No API key is needed for this local Ollama setup. Do not put secrets in source or trace output.

For PowerShell environment overrides:

```powershell
$env:OLLAMA_MODEL = "qwen3:1.7b"
$env:OLLAMA_HOST = "http://localhost:11434"
$env:RAG_MAX_AGENT_ITERATIONS = "8"
```

## Examples to inspect

- **Multi-tool then final answer:** the challenge above requests three focused searches (pet/outdoor policy, food, allergy), records each returned passage, and then lets the model produce a final answer. Inspect the final source list and exact quotations.
- **One-shot-like finish:** `uv run python steps/05_react_agent.py "What time does the café close on Friday?"` lets the model search once and then decide to finish. It still uses the loop; it simply ends after the next decision.
- **Safe stopping:** a request that repeatedly asks for the same query is bounded by the identical-call gate and the maximum-iteration setting. Once the bound is reached, the agent says it could not complete a checked answer and asks for review or a more focused question.

These examples describe how to run and inspect behavior, not observed model outcomes. Model decisions and retrieved passages are variable; record the actual output from your run rather than treating an example query as a guaranteed trace.

## Limitation and mitigation

Semantic retrieval can return the nearest passages even when they do not actually answer the question, and a small local model can choose broad or repetitive queries. A useful mitigation is to inspect the printed source text, make separate focused searches, check every final quote against its cited passage, and ask café staff about individual allergy concerns. Exact quote validation proves that the quote exists in the retrieved source; it cannot prove that the model's surrounding interpretation follows from that quote. A human still needs to review the answer.

## Manual video recording checklist

No video has been recorded as part of this implementation. To record the requested demonstration manually:

1. Start Ollama and run the setup/index commands above; keep credentials and private environment values out of view.
2. Run the challenge command and show the MCP tool schemas and the three distinct search calls. They may arrive from one model turn; the application must still log and execute each call separately.
3. For each agent step, show the exact tool name and arguments, returned source passage, and next action or model decision.
4. Show the final response's confirmed facts, not-established cat policy, allergy confirmation advice, citations, and evidence quotes.
5. Run the Friday-hours example to demonstrate a shorter run ending in a final answer after a tool observation.
6. In the recording/report, distinguish the source text from the model's interpretation and note any actual failure or empty result. Do not present scripted or mocked test data as a live trace.

## Verification status in this workspace

The user supplied a follow-up challenge run after batch handling was added. The agent executed three real searches for cat/outdoor policy, menu options, and allergy notes, and printed their source text. The final answer still abstained instead of giving supported food/allergy details while marking cat access unknown. The prompt and validator have since been updated to retain quote-validated partial answers. The observed run is summarized in [`docs/evidence/user-run-2026-12-06-followup.md`](evidence/user-run-2026-12-06-followup.md). Re-run the challenge to verify the latest final-answer behavior.
