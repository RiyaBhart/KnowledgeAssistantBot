"""Small environment-based configuration shared by Part A scripts."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCUMENTS_PATH = Path(
    os.environ.get("RAG_DOCUMENTS_PATH", PROJECT_ROOT / "data" / "documents")
)
CHROMA_PATH = Path(os.environ.get("RAG_CHROMA_PATH", PROJECT_ROOT / "chroma_db"))
EMBEDDING_MODEL = os.environ.get(
    "RAG_EMBEDDING_MODEL", "intfloat/multilingual-e5-small"
)
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:1.7b")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
try:
    AGENT_MAX_ITERATIONS = int(os.environ.get("RAG_MAX_AGENT_ITERATIONS", "8"))
except ValueError as exc:
    raise ValueError("RAG_MAX_AGENT_ITERATIONS must be a positive integer") from exc
if AGENT_MAX_ITERATIONS < 1:
    raise ValueError("RAG_MAX_AGENT_ITERATIONS must be a positive integer")
BASELINE_COLLECTION = "documents"
CHUNKED_COLLECTION = "documents_chunked"
DOCUMENT_PREFIX = "passage: "
QUERY_PREFIX = "query: "
