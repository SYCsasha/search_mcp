"""Tavily search platform adapter.

API docs: https://docs.tavily.com/docs/rest-api/api-reference
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class TavilyPlatform(BaseSearchPlatform):
    name = "tavily"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_config["api_key"],
                    "query": query,
                    "search_depth": "basic",
                    "max_results": 5,
                    "include_raw_content": False,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        for r in data.get("results", []):
            results.append(
                SearchResult(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("content", ""),
                    score=float(r.get("score", 0.0)),
                )
            )
        return results
