"""Run the starter-style whole-file baseline and a small sample search."""

from server.config import BASELINE_COLLECTION
from server.indexer import index_documents
from server.retrieval import search


def main() -> None:
    counts = index_documents()
    print(f"Loaded {counts[BASELINE_COLLECTION]} café source files.")
    question = "I want something warm to drink because it is freezing outside"
    print(f"\nQuestion: {question}")
    for hit in search(question, top_k=1, collection_name=BASELINE_COLLECTION):
        print(f"source={hit.source} distance={hit.distance:.4f}")
        print(hit.text)


if __name__ == "__main__":
    main()
