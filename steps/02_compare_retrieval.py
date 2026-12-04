"""Print actual whole-file and chunked retrieval results for six café questions."""

import argparse

from server.config import BASELINE_COLLECTION, CHUNKED_COLLECTION
from server.indexer import index_documents
from server.retrieval import SearchHit, search

QUESTIONS = [
    "What time does the café close on Friday?",
    "Can I get a plant-based drink without dairy?",
    "Where can my dog wait while I am inside?",
    "What is the Wi-Fi network called?",
    "Which pastries are discounted late in the day?",
    # Semantic paraphrase: neither “warm” nor “freezing” occurs in the source passage.
    "I want something warm to drink because it is freezing outside",
]


def print_hits(label: str, question: str, hits: list[SearchHit]) -> None:
    print(f"\n{label} | {question}")
    if not hits:
        print("  No results.")
        return
    for rank, hit in enumerate(hits, start=1):
        print(
            f"  [{rank}] source={hit.source} distance={hit.distance:.4f} "
            f"metadata={hit.metadata}"
        )
        print(f"      {hit.text}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, default=3, help="results per question (default: 3)")
    parser.add_argument("--chunk-size", type=int, default=500, help="chunk size in characters")
    parser.add_argument("--chunk-overlap", type=int, default=80, help="overlap in characters")
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    try:
        counts = index_documents(chunk_size=args.chunk_size, chunk_overlap=args.chunk_overlap)
        print(f"Indexed {counts[BASELINE_COLLECTION]} baseline files and "
              f"{counts[CHUNKED_COLLECTION]} improved chunks.")
        for question in QUESTIONS:
            for name, collection_name in (
                ("BASELINE (whole file)", BASELINE_COLLECTION),
                ("IMPROVED (overlapping chunks)", CHUNKED_COLLECTION),
            ):
                print_hits(name, question, search(question, args.top_k, collection_name))
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"Retrieval comparison failed: {exc}") from exc


if __name__ == "__main__":
    main()
