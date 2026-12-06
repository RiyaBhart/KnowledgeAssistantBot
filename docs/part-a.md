# Part A: café RAG retrieval

## Loading the source documents

`server.indexer.load_text_files()` reads every non-empty `*.txt` file in `data/documents/`, sorted by filename and decoded as UTF-8. The source set is:

| File | Main information |
| --- | --- |
| `allergens.txt` | Dietary options and cross-contact notes |
| `faq.txt` | Wi-Fi, seating, outlets, reservations, animals, payment, takeaway |
| `hours_access.txt` | Hours, address, directions, parking and bicycles |
| `menu_drinks.txt` | Drinks, prices and coffee details |
| `menu_food.txt` | Food, pastries, prices and service details |
| `staff_handbook.txt` | Opening/closing routines and staff procedures |
| `story.txt` | Owner, name, roasting and neighborhood history |

Missing document folders and empty document sets raise actionable errors. Empty files are skipped. The baseline keeps one complete source file per record; the improved index uses overlapping 500-character windows (80-character overlap by default), with `source`, `chunk_index`, and `start_char` metadata for inspection.

## Embeddings and semantic search

`intfloat/multilingual-e5-small` maps each piece of text to a 384-dimensional vector: a list of numbers encoding semantic features learned by the embedding model. Texts with related meanings tend to point in similar directions in that vector space. This lets retrieval match paraphrases even where important words differ. For this E5 model, indexed text uses the `passage: ` prefix and user questions use `query: `.

ChromaDB stores each vector alongside the original text and metadata in a persistent local database. A question is embedded with the same model, then ChromaDB ranks records by cosine distance. Lower distance means closer for that one query. `top_k` sets the maximum number of records returned; a query returns fewer only when fewer records exist.

## Baseline and retrieval improvement

The baseline indexes each whole `.txt` file as one item. This is easy to understand and gives file-level references, but a hit returns the entire file even when only one section matters. The improved collection breaks each file into overlapping text windows. Each shorter piece can rank independently, and overlap reduces the chance that a useful fact is cut at a boundary. Both collections preserve original source names; chunk records also expose their index and starting character offset.

Every indexing run recreates both named collections from the current source directory. Stable IDs and a full rebuild mean changed or deleted files do not remain as stale records, and a repeated run does not append duplicates.

`steps/02_compare_retrieval.py` runs six questions against both collections and prints the full text, metadata, and distance for each returned hit. It does not assume a fixed ranking or score. Review each result against the question: the source should contain evidence that answers the question; a low distance alone is not proof of relevance.

| Question | Evidence to look for |
| --- | --- |
| What time does the café close on Friday? | Friday hours in `hours_access.txt` |
| Can I get a plant-based drink without dairy? | Yuzu soda in `allergens.txt` and the drink menu |
| Where can my dog wait while I am inside? | Terrace rule in `faq.txt` |
| What is the Wi-Fi network called? | Network name in `faq.txt` |
| Which pastries are discounted late in the day? | Half-price-after-four note in `menu_food.txt` |
| I want something warm to drink because it is freezing outside. | The steaming espresso passage in `menu_drinks.txt` |

The final question is a semantic-search example: the source says espresso drinks arrive “steaming”; it does not use “warm” or “freezing.” The upstream starter's Step 1 documentation records its baseline sample as `menu_drinks.txt` at distance `0.165` and confirms that all three query terms (“warm”, “freezing”, “outside”) were absent from that returned file. This is the starter's documented sample output, not a run performed in this workspace. The local baseline/improved comparison remains directly reproducible with the command below; no chunked ranking is claimed here.

## Reproduce

From the repository root, with Python 3.11+ and `uv` installed:

```bash
uv sync
uv run python steps/01_chromadb.py
uv run python -m server.indexer
uv run python steps/02_compare_retrieval.py --top-k 3
```

The first model use downloads the embedding model (roughly 470 MB); there is no API credential. `RAG_DOCUMENTS_PATH` and `RAG_CHROMA_PATH` override the defaults. For example, use `RAG_CHROMA_PATH=/path/to/chroma uv run python -m server.indexer`. Change `--top-k`, `--chunk-size`, and `--chunk-overlap` in the comparison command to observe the effect of those settings.

For an interactive query after indexing:

```bash
uv run python tools/query_chromadb.py --top-k 3
uv run python tools/query_chromadb.py --top-k 3 --improved
```

## Verification status for this workspace

The authoring environment could not execute ChromaDB because its dependencies were unavailable. The user later supplied a terminal run showing indexing of 7 baseline files and 26 chunks and all six baseline/chunk comparisons. Its actual source rankings and per-question relevance assessment are recorded in [`docs/evidence/user-run-2026-12-06.md`](evidence/user-run-2026-12-06.md). In that run both versions returned a relevant source in the top three for the six prompts, while chunking gave more focused passages on several questions; the Friday query still ranked an unrelated drink file first in both versions. This is observed sample evidence, not proof of universal improvement.
