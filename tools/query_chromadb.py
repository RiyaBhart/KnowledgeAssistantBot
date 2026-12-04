"""Search an already indexed collection and inspect actual returned text."""

import argparse

from server.config import BASELINE_COLLECTION, CHUNKED_COLLECTION
from server.retrieval import search


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--improved", action="store_true", help="search chunked records")
    args = parser.parse_args()
    collection = CHUNKED_COLLECTION if args.improved else BASELINE_COLLECTION
    print(f"Searching {collection}; enter a question or 'quit'.")
    while True:
        try:
            question = input("query> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"quit", "exit"}:
            break
        if not question:
            print("Enter a non-empty question.")
            continue
        try:
            for rank, hit in enumerate(search(question, args.top_k, collection), start=1):
                print(f"\n[{rank}] {hit.source} distance={hit.distance:.4f} {hit.metadata}")
                print(hit.text)
        except (ValueError, RuntimeError) as exc:
            print(f"Search failed: {exc}")


if __name__ == "__main__":
    main()
