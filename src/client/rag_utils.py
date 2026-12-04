"""Shared conversion and source-evidence validation for Ollama clients."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

ABSTENTION = "The café documents do not contain enough information to answer that question."


@dataclass(frozen=True)
class EvidenceBlock:
    source: str
    text: str


def mcp_tools_for_ollama(mcp_tools: list[Any]) -> list[dict[str, Any]]:
    """Translate MCP Tool objects to Ollama's function-tool shape."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.input_schema,
            },
        }
        for tool in mcp_tools
    ]


def get_field(value: Any, name: str, default: Any = None) -> Any:
    """Read a response field from an SDK object or a plain mapping."""
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def parse_evidence_blocks(context: str) -> list[EvidenceBlock]:
    """Split source-tagged search/read results for citation checking."""
    header_pattern = re.compile(
        r"(?m)^\[\d+\] source=([^\s]+)(?: distance=[^\n]*)?\n"
    )
    matches = list(header_pattern.finditer(context))
    blocks: list[EvidenceBlock] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(context)
        text = context[match.end():end].strip()
        if text:
            blocks.append(EvidenceBlock(source=match.group(1), text=text))
    return blocks


def validate_grounded_answer(
    raw_answer: str, evidence_blocks: list[EvidenceBlock]
) -> str:
    """Accept abstentions or answers containing exact quotes from cited sources."""
    if not evidence_blocks:
        return ABSTENTION
    try:
        payload = json.loads(raw_answer)
    except (TypeError, json.JSONDecodeError):
        return ABSTENTION
    if not isinstance(payload, dict) or not isinstance(payload.get("abstain"), bool):
        return ABSTENTION
    if payload["abstain"]:
        return ABSTENTION

    answer = payload.get("answer")
    evidence = payload.get("evidence")
    if (
        not isinstance(answer, str)
        or not answer.strip()
        or not isinstance(evidence, list)
        or not evidence
    ):
        return ABSTENTION

    validated: list[tuple[str, str]] = []
    for item in evidence:
        if not isinstance(item, dict):
            return ABSTENTION
        source = item.get("source")
        quote = item.get("quote")
        if not isinstance(source, str) or not isinstance(quote, str) or not quote.strip():
            return ABSTENTION
        source_texts = [block.text for block in evidence_blocks if block.source == source]
        if not any(quote.strip() in source_text for source_text in source_texts):
            return ABSTENTION
        validated.append((source, quote.strip()))

    citations = sorted({source for source, _ in validated})
    evidence_lines = [f'- "{quote}" [{source}]' for source, quote in validated]
    return (
        f"{answer.strip()}\n\nSources: {', '.join(citations)}\n"
        "Evidence:\n" + "\n".join(evidence_lines)
    )
