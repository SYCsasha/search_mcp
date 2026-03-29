"""Google Programmable Search Engine adapter.

API docs: https://developers.google.com/custom-search/v1/reference/rest/v1/cse/list

Each API key must be paired with a matching CX (Search Engine ID).
Configure them as ``GOOGLE_PSE_API_n`` / ``GOOGLE_PSE_CX_n`` pairs in .env.
"""
from __future__ import annotations

from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class GooglePSEPlatform(BaseSearchPlatform):
    name = "google_pse"

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        cx = api_config.get("cx", "")
        if not cx:
            raise ValueError("Google PSE requires a CX (search engine ID) in addition to the API key.")

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                "https://www.googleapis.com/customsearch/v1",
                params={
                    "key": api_config["api_key"],
                    "cx": cx,
                    "q": query,
                    "num": 5,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: List[SearchResult] = []
        for r in data.get("items", []):
            results.append(
                SearchResult(
                    title=r.get("title", ""),
                    url=r.get("link", ""),
                    snippet=r.get("snippet", ""),
                )
            )
        return results
