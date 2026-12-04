"""Load the café text files and build repeatable ChromaDB indexes."""

import os

# Keep model-download progress bars from obscuring the retrieval output.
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
    CHUNKED_COLLECTION,
    DOCUMENT_PREFIX,
    DOCUMENTS_PATH,
    CHROMA_PATH,
    EMBEDDING_MODEL,
)


@dataclass(frozen=True)
class TextDocument:
    """A source file and its UTF-8 text."""

    filename: str
    content: str


def load_text_files(documents_path: Path = DOCUMENTS_PATH) -> list[TextDocument]:
    """Read all non-empty .txt files in stable filename order."""
    if not documents_path.is_dir():
        raise FileNotFoundError(f"Café document directory not found: {documents_path}")

    files = [
        TextDocument(path.name, path.read_text(encoding="utf-8").strip())
        for path in sorted(documents_path.glob("*.txt"))
    ]
    files = [document for document in files if document.content]
    if not files:
        raise ValueError(f"No non-empty .txt documents found in {documents_path}")
    return files


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[tuple[int, str]]:
    """Split text at nearby word boundaries and retain overlap between chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size")

    chunks: list[tuple[int, str]] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append((start, chunk))
        if end >= len(text):
            break
        # Carry a little preceding context so facts at a boundary survive.
        start = max(start + 1, end - overlap)
    return chunks


def _replace_collection(client, name: str, embedding_function):
    """Drop and recreate an index so changed/deleted source records cannot linger."""
    existing_names = {
        item if isinstance(item, str) else item.name
        for item in client.list_collections()
    }
    if name in existing_names:
        client.delete_collection(name)
    return client.create_collection(
        name=name,
        embedding_function=embedding_function,
        metadata={"hnsw:space": "cosine"},
    )


def index_documents(
    documents_path: Path = DOCUMENTS_PATH,
    chroma_path: Path = CHROMA_PATH,
    chunk_size: int = 500,
    chunk_overlap: int = 80,
) -> dict[str, int]:
    """Rebuild the whole-file baseline and overlapping-chunk indexes."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size")

    documents = load_text_files(documents_path)
    try:
        client = chromadb.PersistentClient(path=str(chroma_path))
        embedding_function = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
        baseline = _replace_collection(client, BASELINE_COLLECTION, embedding_function)
        chunked = _replace_collection(client, CHUNKED_COLLECTION, embedding_function)

        baseline.add(
            ids=[document.filename for document in documents],
            documents=[DOCUMENT_PREFIX + document.content for document in documents],
            metadatas=[{"source": document.filename} for document in documents],
        )

        chunk_ids: list[str] = []
        chunk_texts: list[str] = []
        chunk_metadata: list[dict[str, str | int]] = []
        for document in documents:
            for chunk_index, (start, content) in enumerate(
                chunk_text(document.content, chunk_size, chunk_overlap)
            ):
                chunk_ids.append(f"{document.filename}::chunk-{chunk_index:04d}")
                chunk_texts.append(DOCUMENT_PREFIX + content)
                chunk_metadata.append(
                    {"source": document.filename, "chunk_index": chunk_index, "start_char": start}
                )

        chunked.add(ids=chunk_ids, documents=chunk_texts, metadatas=chunk_metadata)
    except Exception as exc:
        raise RuntimeError(
            f"Could not create the ChromaDB indexes at {chroma_path}: {exc}. "
            "Check the database path, installed dependencies, and embedding-model download."
        ) from exc

    return {BASELINE_COLLECTION: baseline.count(), CHUNKED_COLLECTION: chunked.count()}


def main() -> None:
    try:
        counts = index_documents()
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"Indexing failed: {exc}") from exc
    print(f"Indexed {counts[BASELINE_COLLECTION]} complete source files.")
    print(f"Created {counts[CHUNKED_COLLECTION]} overlapping text chunks.")
    print(f"ChromaDB path: {CHROMA_PATH}")


if __name__ == "__main__":
    main()
