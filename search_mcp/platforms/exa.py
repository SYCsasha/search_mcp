"""Exa search platform adapter.

API docs: https://docs.exa.ai/reference/search
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class ExaPlatform(BaseSearchPlatform):
    name = "exa"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.exa.ai/search",
                headers={
                    "x-api-key": api_config["api_key"],
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "numResults": 5,
                    "useAutoprompt": True,
                    "type": "auto",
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
                    snippet=r.get("text", r.get("summary", r.get("extract", ""))),
                    score=float(r.get("score", 0.0)),
                )
            )
        return results
