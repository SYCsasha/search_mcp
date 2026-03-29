"""Weighted routing: assign each query to the best available search platform.

Routing rules:
1. Platforms with no configured API keys are skipped.
2. Platforms that have reached their monthly usage limit are skipped.
3. Remaining platforms are sorted by weight (descending).
4. Queries are assigned round-robin across the sorted list so that each
   question lands on a *different* platform when possible.
5. If all platforms are exhausted, queries fall back to the highest-weight
   platform regardless of its limit so the server never hard-fails.
"""
from __future__ import annotations

import asyncio
import logging
from typing import List, Optional, Tuple

from .config import PLATFORM_API_CONFIGS, PLATFORM_LIMITS, PLATFORM_WEIGHTS
from .platforms import BaseSearchPlatform, SearchResult, get_platform
from .usage_tracker import UsageTracker

logger = logging.getLogger(__name__)


async def _get_available_platforms(tracker: UsageTracker) -> List[str]:
    """Return platform names that have API keys and have not hit their limit.

    The list is ordered by weight (highest first).
    """
    checks = [
        (name, PLATFORM_WEIGHTS.get(name, 0))
        for name, configs in PLATFORM_API_CONFIGS.items()
        if configs  # has at least one API key configured
    ]
    # Filter out exhausted platforms asynchronously.
    exhausted_flags = await asyncio.gather(
        *[
            tracker.is_exhausted(name, PLATFORM_LIMITS.get(name, 0))
            for name, _ in checks
        ]
    )
    available = [
        (name, weight)
        for (name, weight), exhausted in zip(checks, exhausted_flags)
        if not exhausted
    ]
    # Sort by weight descending.
    available.sort(key=lambda t: t[1], reverse=True)
    return [name for name, _ in available]


async def _search_with_api_fallback(
    platform_name: str,
    query: str,
) -> Tuple[List[SearchResult], str]:
    """Try each API key for *platform_name* in order.

    Returns ``(results, platform_name)`` on first success.
    Raises the last exception if every key fails.
    """
    platform: BaseSearchPlatform = get_platform(platform_name)
    api_configs = PLATFORM_API_CONFIGS.get(platform_name, [])

    last_exc: Optional[Exception] = None
    for api_config in api_configs:
        try:
            results = await platform.search(query, api_config)
            return results, platform_name
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Platform %s API key …%s failed: %s",
                platform_name,
                api_config["api_key"][-4:],
                exc,
            )
            last_exc = exc

    raise RuntimeError(
        f"All API keys for platform '{platform_name}' failed."
    ) from last_exc


async def route_and_search(
    queries: List[str],
    tracker: UsageTracker,
) -> List[dict]:
    """Route *queries* to different platforms and execute the searches.

    Returns a list of result dicts::

        {
            "query":    str,
            "platform": str,
            "results":  List[SearchResult],
            "skip_ai":  bool,
        }

    If a platform search fails entirely (all API keys exhausted), the
    corresponding entry has ``"results": []``.
    """
    available = await _get_available_platforms(tracker)

    if not available:
        logger.error("No search platforms are available.")
        return [
            {"query": q, "platform": "none", "results": [], "skip_ai": False}
            for q in queries
        ]

    # Assign each query to a distinct platform (cycling if necessary).
    assignments: List[Tuple[str, str]] = []
    for idx, query in enumerate(queries):
        platform_name = available[idx % len(available)]
        assignments.append((query, platform_name))

    # Execute all searches concurrently.
    search_tasks = [
        _search_with_api_fallback(platform_name, query)
        for query, platform_name in assignments
    ]
    raw_results = await asyncio.gather(*search_tasks, return_exceptions=True)

    output: List[dict] = []
    for (query, platform_name), result in zip(assignments, raw_results):
        if isinstance(result, Exception):
            logger.error("Search on %s failed: %s", platform_name, result)
            output.append(
                {
                    "query": query,
                    "platform": platform_name,
                    "results": [],
                    "skip_ai": False,
                }
            )
        else:
            results_list, pname = result
            platform_obj = get_platform(pname)
            output.append(
                {
                    "query": query,
                    "platform": pname,
                    "results": results_list,
                    "skip_ai": platform_obj.skip_ai,
                }
            )
            # Increment usage counter only on success.
            await tracker.increment(pname)

    return output
