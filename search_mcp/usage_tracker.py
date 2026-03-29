"""Per-platform monthly usage tracking with automatic calendar-month reset.

Usage data is persisted in a JSON file so counts survive server restarts.
The file is keyed by ``YYYY-MM``; old months are pruned on every save to keep
the file small.
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path


class UsageTracker:
    """Thread-safe (asyncio) per-platform monthly usage tracker."""

    def __init__(self, data_path: Path) -> None:
        self._path = data_path
        self._lock = asyncio.Lock()
        # { "YYYY-MM": { "platform": count } }
        self._data: dict[str, dict[str, int]] = {}
        self._loaded = False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _current_month() -> str:
        return datetime.now().strftime("%Y-%m")

    async def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        if self._path.exists():
            try:
                with open(self._path, encoding="utf-8") as fh:
                    self._data = json.load(fh)
            except (json.JSONDecodeError, OSError):
                self._data = {}
        self._loaded = True

    def _persist(self) -> None:
        """Write current data to disk, keeping only the last 3 months."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        current = self._current_month()
        # Keep current month + up to 2 previous ones to avoid unbounded growth.
        months_sorted = sorted(self._data.keys(), reverse=True)
        pruned = {m: self._data[m] for m in months_sorted[:3]}
        # Always keep current month even if empty.
        if current not in pruned:
            pruned[current] = self._data.get(current, {})
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(pruned, fh, indent=2)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def get_usage(self, platform: str) -> int:
        """Return the number of calls made to *platform* this month."""
        async with self._lock:
            await self._ensure_loaded()
            return self._data.get(self._current_month(), {}).get(platform, 0)

    async def increment(self, platform: str) -> int:
        """Increment the usage counter for *platform* and return the new value."""
        async with self._lock:
            await self._ensure_loaded()
            month = self._current_month()
            self._data.setdefault(month, {})
            self._data[month][platform] = self._data[month].get(platform, 0) + 1
            new_val: int = self._data[month][platform]
            self._persist()
            return new_val

    async def is_exhausted(self, platform: str, limit: int) -> bool:
        """Return ``True`` when *platform* has reached its monthly *limit*.

        A *limit* of 0 means unlimited → always returns ``False``.
        """
        if limit <= 0:
            return False
        usage = await self.get_usage(platform)
        return usage >= limit

    async def get_all_usage(self) -> dict[str, int]:
        """Return usage for all platforms for the current month."""
        async with self._lock:
            await self._ensure_loaded()
            return dict(self._data.get(self._current_month(), {}))
