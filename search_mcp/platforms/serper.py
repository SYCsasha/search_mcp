"""Serper search platform adapter.

API docs: https://serper.dev
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class SerperPlatform(BaseSearchPlatform):
    name = "serper"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://google.serper.dev/search",
                headers={
                    "X-API-KEY": api_config["api_key"],
                    "Content-Type": "application/json",
                },
                json={"q": query, "num": 5},
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        for r in data.get("organic", []):
            results.append(
                SearchResult(
                    title=r.get("title", ""),
                    url=r.get("link", ""),
                    snippet=r.get("snippet", ""),
                    score=float(r.get("position", 99)) * -1 + 100,  # invert rank
                )
            )
        # Include "answerBox" if present as a top result.
        answer_box = data.get("answerBox")
        if answer_box:
            results.insert(
                0,
                SearchResult(
                    title=answer_box.get("title", "Answer"),
                    url=answer_box.get("link", ""),
                    snippet=answer_box.get("answer", answer_box.get("snippet", "")),
                    score=100.0,
                ),
            )
        return results
