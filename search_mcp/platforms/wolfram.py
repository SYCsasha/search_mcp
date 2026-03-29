"""Wolfram Alpha Short Answers API adapter.

API docs: https://products.wolframalpha.com/short-answers-api/documentation

Wolfram results are authoritative computational answers and are returned
**directly** to the caller without being processed by the AI summarizer
(``skip_ai = True``).
"""
from __future__ import annotations

import urllib.parse
from typing import List

import httpx

from .base import BaseSearchPlatform, SearchResult


class WolframPlatform(BaseSearchPlatform):
    name = "wolfram"
    skip_ai = True  # Bypass AI summarisation; return raw answer verbatim.

    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                "https://api.wolframalpha.com/v1/result",
                params={
                    "appid": api_config["api_key"],
                    "i": query,
                    "output": "plaintext",
                },
            )
            if resp.status_code != 200:
                resp.raise_for_status()

        encoded_query = urllib.parse.quote_plus(query)
        return [
            SearchResult(
                title="Wolfram Alpha",
                url=f"https://www.wolframalpha.com/input?i={encoded_query}",
                snippet=resp.text.strip(),
                score=1.0,
            )
        ]
