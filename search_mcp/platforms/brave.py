"""Brave Search API adapter.

API docs: https://api.search.brave.com/app/documentation/web-search/get-started
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class BravePlatform(BaseSearchPlatform):
    name = "brave"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={
                    "Accept": "application/json",
                    "Accept-Encoding": "gzip",
                    "X-Subscription-Token": api_config["api_key"],
                },
                params={
                    "q": query,
                    "count": 5,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        for r in data.get("web", {}).get("results", []):
            results.append(
                SearchResult(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("description", ""),
                    extra={"age": r.get("age", "")},
                )
            )
        return results
