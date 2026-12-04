"""Similarity search helpers for the baseline and chunked collections."""

import os

os.environ.setdefault("TQDM_DISABLE", "1")

from dataclasses import dataclass
from pathlib import Path

try:
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
except ImportError as exc:
    raise RuntimeError("Retrieval dependencies are missing; install them with `uv sync`.") from exc

from server.config import (
    BASELINE_COLLECTION,
    CHROMA_PATH,
    DOCUMENTS_PATH,
    EMBEDDING_MODEL,
    QUERY_PREFIX,
)


@dataclass(frozen=True)
class SearchHit:
    source: str
    text: str
    distance: float
    metadata: dict


def list_documents(documents_path: Path = DOCUMENTS_PATH) -> list[str]:
    """Return the names of available café text files in stable order."""
    if not documents_path.is_dir():
        raise FileNotFoundError(f"Café document directory not found: {documents_path}")
    names = sorted(path.name for path in documents_path.glob("*.txt") if path.is_file())
    if not names:
        raise ValueError(f"No .txt documents found in {documents_path}")
    return names


def get_document(name: str, documents_path: Path = DOCUMENTS_PATH) -> str:
    """Read one named source document, rejecting paths and non-text files."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Document name cannot be empty")
    if (
        Path(name).name != name
        or "/" in name
        or "\\" in name
        or not name.endswith(".txt")
    ):
        raise ValueError("Provide the exact name of a .txt document, without a path")
    source_path = documents_path / name
    if not source_path.is_file():
        raise FileNotFoundError(f"No café document named '{name}' was found")
    try:
        return source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise RuntimeError(f"Could not read café document '{name}': {exc}") from exc


def search(
    question: str,
    top_k: int = 3,
    collection_name: str = BASELINE_COLLECTION,
    chroma_path: Path = CHROMA_PATH,
) -> list[SearchHit]:
    """Return the nearest source text and metadata for a non-empty question."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")

    try:
        client = chromadb.PersistentClient(path=str(chroma_path))
        embedding_function = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
        collection = client.get_collection(
            name=collection_name, embedding_function=embedding_function
        )
        if collection.count() == 0:
            return []
        results = collection.query(
            query_texts=[QUERY_PREFIX + question],
            n_results=min(top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Could not search ChromaDB collection '{collection_name}': {exc}. "
            "Run `uv run python -m server.indexer` first."
        ) from exc

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]
    distances = results.get("distances") or [[]]
    ids = results.get("ids") or [[]]
    hits: list[SearchHit] = []
    for index, text in enumerate(documents[0]):
        metadata = metadatas[0][index] or {}
        hits.append(
            SearchHit(
                source=str(metadata.get("source", ids[0][index])),
                text=text.removeprefix("passage: "),
                distance=float(distances[0][index]),
                metadata=metadata,
            )
        )
    return hits
