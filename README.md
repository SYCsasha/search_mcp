# Search MCP

> **Multi-platform networked search MCP server with built-in AI summarisation.**

A single [Model Context Protocol](https://modelcontextprotocol.io/) server that aggregates **8 mainstream search platforms**, routes queries intelligently, enforces configurable monthly usage limits, and summarises results through a LiteLLM-backed AI before returning them to the external AI agent — along with every source URL.

---

## Features

| Feature | Details |
|---|---|
| **8 search platforms** | Tavily · Exa · Google PSE · Brave · Linkup · Wolfram Alpha · Serper · Bocha |
| **3 API keys per platform** | Automatic key-rotation on failure so one bad key doesn't take down the platform |
| **Weighted auto-routing** | Configurable per-platform weights; the best available platform handles each query |
| **Up to 3 simultaneous questions** | Each question is routed to a *different* platform in one tool call |
| **Monthly usage limits** | Per-platform limits; auto-reset at the start of each calendar month |
| **Built-in AI summarisation** | LiteLLM proxy with up to 4 model fallbacks; results include source URLs |
| **Wolfram Alpha bypass** | Wolfram answers are authoritative — returned verbatim, never fed to the AI |
| **Single exposed tool** | External agents see exactly one tool: `search` |
| **Ephemeral AI context** | A fresh client is created per request; no conversation history is retained |
| **Self-cleaning state** | All intermediate search data is explicitly discarded after summarisation |

---

## Quick Start

### 1 – Install

```bash
pip install -e .
# or
pip install -r requirements.txt
```

### 2 – Configure

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

### 3 – Run

```bash
# stdio transport (standard for MCP)
python -m search_mcp
# or, after pip install:
search-mcp
```

### 4 – Register with your MCP client

Add the following to your MCP client configuration (e.g. Claude Desktop `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "search": {
      "command": "search-mcp"
    }
  }
}
```

Or if you are running from source:

```json
{
  "mcpServers": {
    "search": {
      "command": "python",
      "args": ["-m", "search_mcp"],
      "cwd": "/path/to/search_mcp"
    }
  }
}
```

---

## Configuration Reference

All configuration is done through environment variables.  Copy `.env.example` to `.env`.

### API Keys

Each platform supports **up to 3 API keys** (e.g. `TAVILY_API_1`, `TAVILY_API_2`, `TAVILY_API_3`).
Keys are tried in order; on failure the next key is used.

| Platform | Key variable(s) | Notes |
|---|---|---|
| Tavily | `TAVILY_API_1..3` | |
| Exa | `EXA_API_1..3` | |
| Google PSE | `GOOGLE_PSE_API_1..3` + `GOOGLE_PSE_CX_1..3` | Each key needs a matching CX (Search Engine ID) |
| Brave | `BRAVE_API_1..3` | |
| Linkup | `LINKUP_API_1..3` | |
| Wolfram Alpha | `WOLFRAM_API_1..3` | Results bypass AI; returned verbatim |
| Serper | `SERPER_API_1..3` | |
| Bocha | `BOCHA_API_1..3` | |

### Routing Weights

```
TAVILY_WEIGHT=100       # default weights (higher = preferred)
EXA_WEIGHT=90
SERPER_WEIGHT=85
BRAVE_WEIGHT=80
GOOGLE_PSE_WEIGHT=75
BOCHA_WEIGHT=70
LINKUP_WEIGHT=65
WOLFRAM_WEIGHT=60
```

### Monthly Usage Limits

```
TAVILY_MONTHLY_LIMIT=1000    # 0 = unlimited
EXA_MONTHLY_LIMIT=1000
GOOGLE_PSE_MONTHLY_LIMIT=1000
BRAVE_MONTHLY_LIMIT=2000
LINKUP_MONTHLY_LIMIT=1000
WOLFRAM_MONTHLY_LIMIT=2000
SERPER_MONTHLY_LIMIT=1000
BOCHA_MONTHLY_LIMIT=1000
```

Usage is tracked in `~/.search_mcp/usage.json` (override with `USAGE_DATA_PATH`).
Counts reset automatically at the start of each calendar month.

### LiteLLM / AI Summariser

```
LITELLM_BASE_URL=https://api.openai.com/v1   # your LiteLLM proxy URL
LITELLM_API_KEY=sk-...

# Up to 4 model names; the first successful response wins.
# Put a lightweight fast model last as a safety fallback.
LITELLM_MODEL_1=gpt-4o
LITELLM_MODEL_2=claude-3-5-sonnet-20241022
LITELLM_MODEL_3=gemini-1.5-pro
LITELLM_MODEL_4=gpt-4o-mini
```

---

## Tool: `search`

The server exposes exactly **one** tool to the external AI.

### Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `question` | `string` | yes | Primary question / search query |
| `question2` | `string` | no | Second independent question (routed to a different platform) |
| `question3` | `string` | no | Third independent question (routed to a different platform) |

### How routing works

1. Platforms without valid API keys are excluded.
2. Platforms that have hit their monthly limit are excluded.
3. Remaining platforms are sorted by weight (highest first).
4. Questions are assigned round-robin so each lands on a *different* platform.
5. All searches run concurrently.
6. Results are merged and summarised by the AI (Wolfram results are appended verbatim).

### Example call

```json
{
  "name": "search",
  "arguments": {
    "question": "What is the latest version of Python?",
    "question2": "Who created the Python programming language?",
    "question3": "What is 2 + 2 * 10?"
  }
}
```

The three questions might be routed to Tavily, Exa, and Wolfram Alpha respectively (depending on your weights and key availability). The AI summarises the first two; the Wolfram answer is returned directly.

---

## Architecture

```
External AI
    |
    |  MCP (stdio)
    v
+--------------------------------------------------+
|  server.py  -- FastMCP + search tool             |
|                                                  |
|  router.py  -- weighted routing + API-key        |
|               fallback + concurrent execution    |
|                                                  |
|  usage_tracker.py -- monthly counters (JSON)     |
|                                                  |
|  summarizer.py -- LiteLLM call (ephemeral ctx)   |
|                                                  |
|  platforms/                                      |
|    tavily . exa . google_pse . brave             |
|    linkup . wolfram . serper . bocha             |
+--------------------------------------------------+
    |                              |
    | HTTP (per-request)           | HTTP (per-request)
    v                              v
Search APIs               LiteLLM proxy
```

---

## Development

```bash
# Install in editable mode
pip install -e .

# Run directly
python -m search_mcp
```

---

## License

MIT
