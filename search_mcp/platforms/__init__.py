"""Platform registry – import all adapters and expose a unified registry."""
from __future__ import annotations

from .base import BaseSearchPlatform, SearchResult
from .tavily import TavilyPlatform
from .exa import ExaPlatform
from .google_pse import GooglePSEPlatform
from .brave import BravePlatform
from .linkup import LinkupPlatform
from .wolfram import WolframPlatform
from .serper import SerperPlatform
from .bocha import BochaPlatform

# Singleton instances – one per platform.
_REGISTRY: dict[str, BaseSearchPlatform] = {
    "tavily":     TavilyPlatform(),
    "exa":        ExaPlatform(),
    "google_pse": GooglePSEPlatform(),
    "brave":      BravePlatform(),
    "linkup":     LinkupPlatform(),
    "wolfram":    WolframPlatform(),
    "serper":     SerperPlatform(),
    "bocha":      BochaPlatform(),
}


def get_platform(name: str) -> BaseSearchPlatform:
    """Return the platform adapter for *name*.

    Raises :class:`KeyError` if *name* is not recognised.
    """
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(f"Unknown search platform: {name!r}") from None


def all_platform_names() -> list[str]:
    """Return all registered platform names that can be used with ``get_platform()``.

    The list is ordered to match the keys in ``_REGISTRY`` (insertion order).
    """
    return list(_REGISTRY.keys())


__all__ = [
    "BaseSearchPlatform",
    "SearchResult",
    "get_platform",
    "all_platform_names",
]