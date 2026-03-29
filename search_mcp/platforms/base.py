"""Abstract base class for all search platform adapters."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


@dataclass
class SearchResult:
    """A single search result returned by any platform."""

    title: str
    url: str
    snippet: str
    score: float = 0.0
    # Platform-specific extra metadata (e.g. published date, author).
    extra: dict = field(default_factory=dict)


class BaseSearchPlatform(ABC):
    """Base class that every search platform adapter must implement."""

    #: Short identifier that matches the key in PLATFORM_API_CONFIGS.
    name: str = ""

    #: When ``True`` the results from this platform bypass the AI summarizer
    #: and are returned verbatim to the caller (e.g. Wolfram Alpha).
    skip_ai: bool = False

    @abstractmethod
    async def search(self, query: str, api_config: dict) -> List[SearchResult]:
        """Execute a search and return a list of :class:`SearchResult` objects.

        Parameters
        ----------
        query:
            The search query string.
        api_config:
            A dict containing at minimum ``api_key`` plus any extra fields
            required by the platform (e.g. ``cx`` for Google PSE).
        """
