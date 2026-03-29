"""Main MCP server – exposes a single ``search`` tool to the external AI.

Tool: ``search``
  question  (str, required)  – first question
  question2 (str, optional)  – second question
  question3 (str, optional)  – third question

The three questions are routed to different search platforms according to
their configured weights, searched concurrently, and the results are
summarised by the built-in AI (LiteLLM proxy) before being returned.

Wolfram Alpha results bypass the AI and are returned verbatim.

All intermediate state (prompts, raw results, AI client) is ephemeral and
discarded after each call – the built-in AI has no long-term context.
"""
from __future__ import annotations

import logging
from typing import Annotated, Optional

from mcp.server.fastmcp import FastMCP

from .config import USAGE_DATA_PATH
from .router import route_and_search
from .summarizer import summarise
from .usage_tracker import UsageTracker

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# FastMCP application
# ---------------------------------------------------------------------------

app = FastMCP(
    name="Search MCP",
    instructions=(
        "Multi-platform web search with AI summarisation. "
        "Aggregates Tavily, Exa, Google PSE, Brave, Linkup, "
        "Wolfram Alpha, Serper, and Bocha. "
        "Supports up to 3 simultaneous questions routed to different platforms."
    ),
)

# Shared usage tracker (loaded lazily on first call).
_tracker = UsageTracker(USAGE_DATA_PATH)


# ---------------------------------------------------------------------------
# Tool definition
# ---------------------------------------------------------------------------


@app.tool(
    description=(
        "Search the web for up to 3 questions simultaneously. "
        "Each question is routed to a different search platform based on "
        "configured weights. Results are summarised by a built-in AI and "
        "returned with source URLs. "
        "Wolfram Alpha answers (if routed there) are returned verbatim. "
        "Prefix each question naturally – no special syntax required."
    )
)
async def search(
    question: Annotated[str, "The primary question or search query."],
    question2: Annotated[
        Optional[str],
        "A second, independent question (optional). "
        "Will be routed to a different platform than question.",
    ] = None,
    question3: Annotated[
        Optional[str],
        "A third, independent question (optional). "
        "Will be routed to a different platform than question and question2.",
    ] = None,
) -> str:
    """Execute the search pipeline and return an AI-summarised response."""
    # Collect non-empty queries.
    queries = [q.strip() for q in [question, question2, question3] if q and q.strip()]

    if not queries:
        return "No question provided."

    logger.info("Received %d question(s): %s", len(queries), queries)

    # 1. Route queries to platforms and fetch results concurrently.
    search_items = await route_and_search(queries, _tracker)

    # 2. Summarise with the built-in AI (Wolfram results bypass the AI).
    # The built-in AI is single-use: a fresh client is created per call and no
    # conversation history is retained after this function returns.
    return await summarise(search_items)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Start the MCP server using stdio transport (standard for MCP)."""
    app.run(transport="stdio")


if __name__ == "__main__":
    main()
