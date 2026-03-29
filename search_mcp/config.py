"""Configuration – all values read from environment variables.

Copy .env.example to .env and fill in your values, or export the
variables directly in your shell / container environment.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the current working directory (or any parent) if present.
load_dotenv(override=False)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _str(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def _int(key: str, default: int = 0) -> int:
    raw = os.getenv(key, "").strip()
    try:
        return int(raw)
    except (ValueError, TypeError):
        return default


def _get_platform_configs(prefix: str, *extra_fields: str) -> list[dict]:
    """Return up to 3 API configs for *prefix*.

    Each config dict always contains ``api_key``.  Additional fields listed
    in *extra_fields* are also read from ``{PREFIX}_{FIELD}_{n}`` env vars.
    Entries whose ``api_key`` is empty are omitted.
    """
    configs: list[dict] = []
    for i in range(1, 4):
        key = _str(f"{prefix}_API_{i}")
        if not key:
            continue
        cfg: dict = {"api_key": key}
        for field in extra_fields:
            cfg[field] = _str(f"{prefix}_{field.upper()}_{i}")
        configs.append(cfg)
    return configs


# ---------------------------------------------------------------------------
# Platform API configs
# ---------------------------------------------------------------------------

PLATFORM_API_CONFIGS: dict[str, list[dict]] = {
    "tavily":     _get_platform_configs("TAVILY"),
    "exa":        _get_platform_configs("EXA"),
    "google_pse": _get_platform_configs("GOOGLE_PSE", "cx"),
    "brave":      _get_platform_configs("BRAVE"),
    "linkup":     _get_platform_configs("LINKUP"),
    "wolfram":    _get_platform_configs("WOLFRAM"),
    "serper":     _get_platform_configs("SERPER"),
    "bocha":      _get_platform_configs("BOCHA"),
}

# ---------------------------------------------------------------------------
# Routing weights  (higher = preferred)
# ---------------------------------------------------------------------------

PLATFORM_WEIGHTS: dict[str, int] = {
    "tavily":     _int("TAVILY_WEIGHT",     100),
    "exa":        _int("EXA_WEIGHT",         90),
    "serper":     _int("SERPER_WEIGHT",      85),
    "brave":      _int("BRAVE_WEIGHT",       80),
    "google_pse": _int("GOOGLE_PSE_WEIGHT",  75),
    "bocha":      _int("BOCHA_WEIGHT",       70),
    "linkup":     _int("LINKUP_WEIGHT",      65),
    "wolfram":    _int("WOLFRAM_WEIGHT",     60),
}

# ---------------------------------------------------------------------------
# Monthly usage limits  (0 = unlimited)
# ---------------------------------------------------------------------------

PLATFORM_LIMITS: dict[str, int] = {
    "tavily":     _int("TAVILY_MONTHLY_LIMIT",     1000),
    "exa":        _int("EXA_MONTHLY_LIMIT",         1000),
    "google_pse": _int("GOOGLE_PSE_MONTHLY_LIMIT",  1000),
    "brave":      _int("BRAVE_MONTHLY_LIMIT",       2000),
    "linkup":     _int("LINKUP_MONTHLY_LIMIT",      1000),
    "wolfram":    _int("WOLFRAM_MONTHLY_LIMIT",     2000),
    "serper":     _int("SERPER_MONTHLY_LIMIT",      1000),
    "bocha":      _int("BOCHA_MONTHLY_LIMIT",       1000),
}

# ---------------------------------------------------------------------------
# LiteLLM / AI summarizer
# ---------------------------------------------------------------------------

LITELLM_BASE_URL: str = _str("LITELLM_BASE_URL", "https://api.openai.com/v1")
LITELLM_API_KEY:  str = _str("LITELLM_API_KEY")

# Up to 4 models; empty slots are filtered out.
LITELLM_MODELS: list[str] = [
    m for m in [
        _str("LITELLM_MODEL_1", "gpt-4o-mini"),
        _str("LITELLM_MODEL_2"),
        _str("LITELLM_MODEL_3"),
        _str("LITELLM_MODEL_4"),
    ] if m
]

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------

USAGE_DATA_PATH: Path = Path(_str("USAGE_DATA_PATH", "~/.search_mcp/usage.json")).expanduser()
