# suprsonic-haystack

[Suprsonic](https://suprsonic.ai/integrations?utm_source=pypi&utm_medium=haystack&utm_campaign=readme) components for [Haystack](https://haystack.deepset.ai): unified web search (SERP, News, Scholar, Shopping, Maps places/reviews, and synthesized AI answers with citations) and JavaScript-capable page fetching to Markdown on a single API key.

```bash
pip install suprsonic-haystack
```

## How Suprsonic differs from single-purpose web tools

Instead of wiring separate API keys, SDKs, and monthly minimums for search (Tavily), JavaScript scraping (Firecrawl), and Markdown reading (Jina), `suprsonic-haystack` pairs `SuprsonicWebSearch` and `SuprsonicFetcher` on one unified API key and non-expiring credit balance:

- **Search + Fetch in one vendor & pipeline**: combine raw SERP results (`mode="serp"`), synthesized cited answers (`mode="ai"`), or both (`mode="deep"`) with 3-tier Markdown fetching (`fast`, `standard` JS rendering, `thorough` anti-bot) under one key.
- **26 capabilities share the same key**: the same `SUPRSONIC_API_KEY` also covers full-page screenshots, video/audio downloading, SRT/VTT subtitles, speech TTS/STT, and structured PDF/invoice parsing when a Haystack pipeline grows beyond web RAG.
- **Zero wasted spend**: failed or blocked requests charge 0 credits, and prepaid credit packs never expire.

## SuprsonicWebSearch

```python
from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch

websearch = SuprsonicWebSearch(top_k=5)  # reads SUPRSONIC_API_KEY
result = websearch.run(query="What is Haystack by deepset?")
documents = result["documents"]  # one Document per result, snippet as content, url/title/position in meta
links = result["links"]
```

- `mode`: `serp` (web results, default), `ai` (written answer with citations, returned as `answer` and as the first Document), or `deep` (both).
- `vertical`: `web`, `news`, `scholar`, `shopping`, `maps` (public place details such as address, rating, and hours), or `reviews` (pass a place's `data_id` as the query).
- `country`, `top_k` (1 to 10), and `timeout`.

## SuprsonicFetcher

```python
from haystack_integrations.components.fetchers.suprsonic import SuprsonicFetcher

fetcher = SuprsonicFetcher(mode="standard")  # fast, standard (JavaScript), or thorough (anti-bot)
result = fetcher.run(urls=["https://haystack.deepset.ai"])
documents = result["documents"]  # Markdown content, url/title/description/links in meta
```

A page that cannot be read is skipped and listed in `meta["failed"]` with the reason, unless `raise_on_failure=True`.

## In a pipeline

```python
from haystack import Pipeline

pipeline = Pipeline()
pipeline.add_component("search", SuprsonicWebSearch(top_k=3, vertical="news"))
pipeline.add_component("fetch", SuprsonicFetcher())
pipeline.connect("search.links", "fetch.urls")
pages = pipeline.run({"search": {"query": "open-source LLM frameworks"}})
```

A complete runnable script lives in [`examples/search_and_fetch_pipeline.py`](https://github.com/founden-bot/suprsonic-haystack/blob/main/examples/search_and_fetch_pipeline.py).

## Key and free credits

Get an API key with **25 free credits** at [suprsonic.ai/get-api-key](https://suprsonic.ai/get-api-key?utm_source=pypi&utm_medium=haystack&utm_campaign=readme) and set `SUPRSONIC_API_KEY`. The 25 free signup credits are more than enough to run every example and live integration test in this repository (a search in `serp` mode costs 1 credit, a fast fetch costs 1 credit, so the full search-and-3-page-fetch pipeline takes 4 credits total; failed calls cost 0).

When you move to production, credits can be bought once with no monthly subscription and never expire: [$9 for 500 credits](https://suprsonic.ai/get-api-key?buy_pack=starter_500&utm_source=pypi&utm_medium=haystack&utm_campaign=readme), [$29 for 2,500 credits](https://suprsonic.ai/get-api-key?buy_pack=dev_29&utm_source=pypi&utm_medium=haystack&utm_campaign=readme), or a [$25 volume balance](https://suprsonic.ai/get-api-key?buy_pack=balance_25&utm_source=pypi&utm_medium=haystack&utm_campaign=readme).

Need keyless pay-per-call for autonomous agents? All 26 capabilities are also live at [suprsonic.ai/pay-per-call](https://suprsonic.ai/pay-per-call) ($0.01 to $0.09/call via x402 Base USDC or Stripe MPP).

API reference: https://suprsonic.ai/docs/api. Issues: https://github.com/founden-bot/suprsonic-haystack/issues. Contact: support@suprsonic.ai.

### Official Integrations & Agent Protocols
- **Official n8n Verified Community Node**: `n8n-nodes-suprsonic` verified for n8n Cloud and self-hosted ([workflow blueprints](https://suprsonic.ai/integrations/n8n)).
- **Official Make.com App** (approved and live across all Make zones): search **Suprsonic** in Make's scenario builder ([setup guide](https://suprsonic.ai/integrations/make)).
- **Remote MCP Server**: `https://suprsonic.ai/v1/mcp` (OAuth 2.1 / API key; Official MCP Registry: `ai.suprsonic/mcp`).
- **Keyless x402 / MPP MCP Server**: `POST https://suprsonic.ai/api/pay/mcp` (no signup or API key; `initialize` & `tools/list` free, unpaid `tools/call` returns HTTP 402 Base USDC / Tempo USDC.e).
- **A2A v0.3 Agent Endpoint**: `https://suprsonic.ai/a2a` (`/.well-known/agent-card.json`).
- **26 Keyless HTTP 402 Endpoints**: `$0.01-$0.09/call` via x402 (Base USDC) and Stripe MPP ([catalog](https://suprsonic.ai/pay-per-call) | [x402 v2 Bazaar](https://suprsonic.ai/discovery/resources)).

## December 2026 Developer Guides & Benchmarks

- [Best Unified APIs for AI Agents in 2026 (One Key)](https://suprsonic.ai/articles/best-unified-apis-for-ai-agents-in-2026-one-key)
- [How to Download YouTube, TikTok, Instagram & Facebook Videos with an API (2026)](https://suprsonic.ai/articles/how-to-download-youtube-tiktok-facebook-videos-api-2026)
- [How to Scrape JavaScript & Anti-Bot Websites to Markdown with an API (2026)](https://suprsonic.ai/articles/how-to-scrape-javascript-websites-to-markdown-api-2026)
- [How to Verify Emails in Real Time & Bulk with a Pay-As-You-Go API (2026)](https://suprsonic.ai/articles/how-to-verify-emails-with-pay-as-you-go-api-2026)
- [How to Screenshot Anti-Bot Protected Websites with an API (2026)](https://suprsonic.ai/articles/how-to-screenshot-anti-bot-protected-websites-api-2026)
- [How to Search Google SERPs, News & Maps Places with a Pay-As-You-Go API (2026)](https://suprsonic.ai/articles/how-to-search-google-serps-and-maps-with-api-2026)
