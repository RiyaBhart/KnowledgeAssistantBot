"""Small deterministic tests for the loop controller (no Ollama/MCP service)."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from types import SimpleNamespace
from typing import Any

from client.agent import CHALLENGE_REQUEST, _final_answer, run_agent_loop


def tool_call(name: str, arguments: dict[str, Any]) -> Any:
    return SimpleNamespace(
        function=SimpleNamespace(name=name, arguments=arguments)
    )


def search_tool() -> Any:
    schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "top_k": {"type": "integer"},
            "improved": {"type": "boolean"},
        },
        "required": ["query"],
    }
    return SimpleNamespace(name="search_cafe", description="Search café passages", input_schema=schema)


class ScriptedModel:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = responses
        self.histories: list[list[Any]] = []

    def chat(self, **kwargs: Any) -> Any:
        self.histories.append(list(kwargs["messages"]))
        return self.responses.pop(0)


class ScriptedSession:
    def __init__(self, results: list[str]) -> None:
        self.results = results
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, arguments))
        result_text = self.results.pop(0)
        return SimpleNamespace(
            is_error=False,
            content=[SimpleNamespace(type="text", text=result_text)],
        )


def tool_response(query: str) -> Any:
    return SimpleNamespace(
        message=SimpleNamespace(
            content="",
            tool_calls=[tool_call("search_cafe", {"query": query, "top_k": 1})],
        )
    )


def tool_batch_response(*queries: str) -> Any:
    return SimpleNamespace(
        message=SimpleNamespace(
            content="",
            tool_calls=[
                tool_call("search_cafe", {"query": query, "top_k": 1})
                for query in queries
            ],
        )
    )


class AgentLoopTests(unittest.IsolatedAsyncioTestCase):
    def test_partial_answer_is_kept_when_other_details_are_unknown(self) -> None:
        payload = {
            "abstain": True,
            "answer": "The menu lists roasted vegetable and hummus.",
            "not_established": ["The documents do not state whether cats may sit outside."],
            "evidence": [
                {"source": "menu_food.txt", "quote": "Roasted vegetable and hummus - $5.60"}
            ],
        }
        context = "[1] source=menu_food.txt distance=0.1\nRoasted vegetable and hummus - $5.60"
        answer = _final_answer(json.dumps(payload), [context])
        self.assertIn("Confirmed information:", answer)
        self.assertIn("Not established:", answer)
        self.assertIn("Sources: menu_food.txt", answer)

    async def test_batch_tool_calls_are_executed_and_observed_sequentially(self) -> None:
        passages = [
            "[1] source=faq.txt distance=0.2\nDogs are welcome on the small terrace.",
            "[1] source=menu_food.txt distance=0.2\nRoasted vegetable and hummus - $5.60",
            "[1] source=allergens.txt distance=0.2\nWe cannot describe any item as free from traces.",
        ]
        final = {
            "abstain": False,
            "answer": "The documents mention a dog terrace and list food, but do not establish a cat policy.",
            "not_established": ["The documents do not state whether cats may sit outside."],
            "evidence": [
                {"source": "faq.txt", "quote": "Dogs are welcome on the small terrace."},
                {"source": "menu_food.txt", "quote": "Roasted vegetable and hummus - $5.60"},
                {"source": "allergens.txt", "quote": "We cannot describe any item as free from traces."},
            ],
        }
        model = ScriptedModel(
            [
                tool_batch_response("cat and terrace policy", "food menu options", "allergy notes"),
                SimpleNamespace(message=SimpleNamespace(content=json.dumps(final), tool_calls=[])),
            ]
        )
        session = ScriptedSession(passages.copy())
        with contextlib.redirect_stdout(io.StringIO()):
            result = await run_agent_loop(
                session=session,
                ollama_client=model,
                mcp_tools=[search_tool()],
                user_request=CHALLENGE_REQUEST,
                max_iterations=4,
                minimum_distinct_searches=3,
            )

        self.assertFalse(result.stopped_by_limit)
        self.assertEqual(len(session.calls), 3)
        self.assertEqual([item.model_turn for item in result.trace], [1, 1, 1, 2])
        self.assertIn("Sources: allergens.txt, faq.txt, menu_food.txt", result.answer)

    async def test_challenge_gathers_three_distinct_sources_then_answers(self) -> None:
        passages = [
            "[1] source=faq.txt distance=0.2\nDogs are welcome on the small terrace at the top of the stairs, but not inside the room itself.",
            "[1] source=menu_food.txt distance=0.2\nRoasted vegetable and hummus - $5.60\nRice porridge with pickled plum - $5.00",
            "[1] source=allergens.txt distance=0.2\nIf a nut allergy is severe, we cannot promise that any item from the pastry case is free of traces.",
        ]
        final = {
            "abstain": False,
            "answer": "The documents describe a terrace for dogs and list several food options.",
            "not_established": [
                "The documents do not say whether cats may sit on the terrace.",
                "Confirm personal allergy concerns with café staff before ordering.",
            ],
            "evidence": [
                {"source": "faq.txt", "quote": "Dogs are welcome on the small terrace"},
                {"source": "menu_food.txt", "quote": "Roasted vegetable and hummus - $5.60"},
                {"source": "allergens.txt", "quote": "we cannot promise that any item from the pastry case is free of traces."},
            ],
        }
        model = ScriptedModel(
            [
                tool_response("cat policy and outdoor seating"),
                tool_response("food options on the menu"),
                tool_response("allergy and cross-contact notes"),
                SimpleNamespace(message=SimpleNamespace(content=json.dumps(final), tool_calls=[])),
            ]
        )
        session = ScriptedSession(passages.copy())
        with contextlib.redirect_stdout(io.StringIO()):
            result = await run_agent_loop(
                session=session,
                ollama_client=model,
                mcp_tools=[search_tool()],
                user_request=CHALLENGE_REQUEST,
                max_iterations=8,
                minimum_distinct_searches=3,
            )

        self.assertFalse(result.stopped_by_limit)
        self.assertEqual(len(result.trace), 4)
        self.assertEqual(len(session.calls), 3)
        self.assertIn("Not established", result.answer)
        self.assertIn("Sources: allergens.txt, faq.txt, menu_food.txt", result.answer)
        self.assertEqual(len(model.histories[-1]), 8)

    async def test_identical_calls_are_bounded_and_iteration_limit_stops(self) -> None:
        repeated = "[1] source=faq.txt distance=0.2\nDogs are welcome on the terrace."
        model = ScriptedModel([tool_response("dog terrace") for _ in range(4)])
        session = ScriptedSession([repeated, repeated])
        with contextlib.redirect_stdout(io.StringIO()):
            result = await run_agent_loop(
                session=session,
                ollama_client=model,
                mcp_tools=[search_tool()],
                user_request="Can I bring a dog?",
                max_iterations=4,
            )

        self.assertTrue(result.stopped_by_limit)
        self.assertEqual(len(session.calls), 2)
        self.assertIn("iteration limit", result.answer)
        self.assertTrue(any("exact same" in str(message) for message in result.conversation))


if __name__ == "__main__":
    unittest.main()
