"""Bocha AI web-search adapter.

API docs: https://open.bochaai.com/
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class BochaPlatform(BaseSearchPlatform):
    name = "bocha"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.bochaai.com/v1/web-search",
                headers={
                    "Authorization": f"Bearer {api_config['api_key']}",
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "count": 5,
                    "freshness": "noLimit",
                    "summary": False,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        web_pages = (
            data.get("data", {}).get("webPages", {}).get("value", [])
        )
        for r in web_pages:
            results.append(
                SearchResult(
                    title=r.get("name", ""),
                    url=r.get("url", ""),
                    snippet=r.get("snippet", ""),
                )
            )
        return results
