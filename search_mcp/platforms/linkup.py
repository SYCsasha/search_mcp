"""Linkup search platform adapter.

API docs: https://docs.linkup.so/pages/documentation/api-reference/endpoint/post-search
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class LinkupPlatform(BaseSearchPlatform):
    name = "linkup"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.linkup.so/v1/search",
                headers={
                    "Authorization": f"Bearer {api_config['api_key']}",
                    "Content-Type": "application/json",
                },
                json={
                    "q": query,
                    "depth": "standard",
                    "outputType": "searchResults",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        for r in data.get("results", []):
            results.append(
                SearchResult(
                    title=r.get("name", r.get("title", "")),
                    url=r.get("url", ""),
                    snippet=r.get("content", r.get("snippet", "")),
                )
            )
        return results
