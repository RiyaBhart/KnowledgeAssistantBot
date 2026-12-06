"""MCP stdio server exposing the café retrieval functions as tools."""

import sys

from mcp.server.mcpserver import MCPServer

from server.config import BASELINE_COLLECTION, CHUNKED_COLLECTION
from server.retrieval import get_document, list_documents, search

mcp = MCPServer("wandering-kettle-rag")


@mcp.tool()
def search_cafe(query: str, top_k: int = 3, improved: bool = False) -> str:
    """Search café documents by meaning and return source text with distances.

    Use for questions about menus, prices, hours, directions, dietary options,
    amenities, staff procedures, or the café's history. Set improved=true to
    search smaller overlapping passages instead of whole files.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 10:
        raise ValueError("top_k must be an integer between 1 and 10")
    if not isinstance(improved, bool):
        raise ValueError("improved must be true or false")

    collection_name = CHUNKED_COLLECTION if improved else BASELINE_COLLECTION
    # `retrieval.search` names its question argument `question`; keep the MCP
    # tool's public argument named `query` while adapting it at this boundary.
    hits = search(question=query, top_k=top_k, collection_name=collection_name)
    if not hits:
        return "No matching café passages were found."
    return "\n\n".join(
        f"[{rank}] source={hit.source} distance={hit.distance:.4f}\n{hit.text}"
        for rank, hit in enumerate(hits, start=1)
    )


@mcp.tool()
def list_cafe_documents() -> str:
    """List the names of café source documents available to the retriever."""
    return "\n".join(list_documents())


@mcp.tool()
def read_cafe_document(name: str) -> str:
    """Read one café source file by its exact name, such as 'faq.txt'."""
    return get_document(name)


if __name__ == "__main__":
    # stdout belongs to stdio JSON-RPC. Diagnostics must stay on stderr.
    print("Starting The Wandering Kettle MCP server (stdio)", file=sys.stderr)
    mcp.run()
