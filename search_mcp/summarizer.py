"""AI summarisation via a LiteLLM-compatible endpoint (OpenAI API format).

Design:
- A brand-new ``AsyncOpenAI`` client is created per request → no shared context.
- Models are tried in order; the first successful response wins.
- All intermediate data (prompt, messages, raw response) is discarded once
  the summary string is returned → no persistent state.
- Wolfram results (``skip_ai=True``) are formatted separately and appended
  verbatim without going through the model.
"""
from __future__ import annotations

import logging
from typing import List

from openai import AsyncOpenAI

from .config import LITELLM_API_KEY, LITELLM_BASE_URL, LITELLM_MODELS
from .platforms import SearchResult

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are a precise, helpful research assistant that summarises web search results.

Rules:
1. Answer every question based ONLY on the provided search results.
2. After each factual statement include the source URL in parentheses, e.g. (https://example.com).
3. If multiple results discuss the same fact, cite the most authoritative source.
4. If the search results do not contain enough information to answer a question, say so clearly.
5. Reply in the same language as the questions.
6. Be concise; avoid padding or repetition.
"""


def _format_results_for_prompt(items: List[dict]) -> str:
    """Serialise AI-eligible search results into a compact prompt block."""
    parts: List[str] = []
    for item in items:
        query: str = item["query"]
        platform: str = item["platform"]
        results: List[SearchResult] = item["results"]

        parts.append(f"=== Q: {query} (via {platform}) ===")
        if not results:
            parts.append("  [No results returned by this platform]")
        else:
            for i, r in enumerate(results, 1):
                parts.append(f"  [{i}] {r.title}")
                parts.append(f"      URL: {r.url}")
                if r.snippet:
                    parts.append(f"      Excerpt: {r.snippet}")
        parts.append("")

    return "\n".join(parts)


def _format_wolfram_result(item: dict) -> str:
    """Format a single Wolfram result block for direct inclusion."""
    query: str = item["query"]
    results: List[SearchResult] = item["results"]

    lines = [f"**Wolfram Alpha — {query}**"]
    if not results:
        lines.append("*(No result returned)*")
    else:
        r = results[0]  # Wolfram always returns one answer.
        lines.append(r.snippet or "*(empty answer)*")
        lines.append(f"Source: {r.url}")
    return "\n".join(lines)


async def summarise(search_items: List[dict]) -> str:
    """Summarise *search_items* and return the final response string.

    *search_items* is the list produced by :func:`router.route_and_search`.

    The function:
    1. Splits items into AI-eligible vs. Wolfram (skip_ai) groups.
    2. Calls the LiteLLM API (with model fallback) for the AI-eligible group.
    3. Appends verbatim Wolfram blocks.
    4. Returns the combined string.
    All intermediate objects are discarded once the function returns.
    """
    ai_items = [it for it in search_items if not it["skip_ai"]]
    wolfram_items = [it for it in search_items if it["skip_ai"]]

    parts: List[str] = []

    # ------------------------------------------------------------------
    # AI-summarised results
    # ------------------------------------------------------------------
    if ai_items:
        prompt_text = _format_results_for_prompt(ai_items)
        user_message = (
            "Please summarise the following search results and answer the questions. "
            "Include source URLs.\n\n"
            + prompt_text
        )

        ai_summary: str | None = None
        for model in LITELLM_MODELS:
            if not model:
                continue
            try:
                # Fresh client per attempt – no shared context.
                client = AsyncOpenAI(
                    api_key=LITELLM_API_KEY,
                    base_url=LITELLM_BASE_URL,
                )
                response = await client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    max_tokens=2048,
                    temperature=0,
                )
                ai_summary = response.choices[0].message.content or ""
                logger.debug("Summarised with model %s", model)
                break
            except Exception as exc:  # noqa: BLE001
                logger.warning("Model %s failed: %s", model, exc)

        if ai_summary is not None:
            parts.append(ai_summary)
        else:
            # All models failed – fall back to a plain text summary.
            logger.error("All LiteLLM models failed; returning raw results.")
            parts.append(_fallback_plain_text(ai_items))

    # ------------------------------------------------------------------
    # Wolfram results (verbatim, no AI)
    # ------------------------------------------------------------------
    for item in wolfram_items:
        parts.append(_format_wolfram_result(item))

    return "\n\n---\n\n".join(parts) if parts else "No results found."


def _fallback_plain_text(items: List[dict]) -> str:
    """Plain-text fallback when the AI is unavailable."""
    lines: List[str] = ["**Search Results** (AI summarisation unavailable)\n"]
    for item in items:
        lines.append(f"**Q: {item['query']}** (via {item['platform']})")
        for r in item.get("results", []):
            lines.append(f"- {r.title}: {r.url}")
            if r.snippet:
                lines.append(f"  {r.snippet[:200]}")
        lines.append("")
    return "\n".join(lines)
