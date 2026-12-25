# suprsonic-haystack

[Suprsonic](https://suprsonic.ai/integrations?utm_source=pypi&utm_medium=haystack&utm_campaign=readme) components for [Haystack](https://haystack.deepset.ai): Google search (web, News, Scholar, Shopping, Maps places and their reviews, or a written answer with citations) and page fetching to Markdown, with one API key.

```bash
pip install suprsonic-haystack
```

## SuprsonicWebSearch

```python
from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch

websearch = SuprsonicWebSearch(top_k=5)  # reads SUPRSONIC_API_KEY
result = websearch.run(query="What is Haystack by deepset?")
documents = result["documents"]  # one Document per result, snippet as content, url/title/position in meta
links = result["links"]
```

- `mode`: `serp` (Google's results page, default), `ai` (a written answer with citations, returned as `answer` and as the first Document) or `deep` (both).
- `vertical`: `web`, `news`, `scholar`, `shopping`, `maps` (20 places a page with address, rating, phone, hours and `data_id`) or `reviews` (pass a place's `data_id` as the query).
- `country`, `top_k` (1 to 10) and `timeout`.

## SuprsonicFetcher

```python
from haystack_integrations.components.fetchers.suprsonic import SuprsonicFetcher

fetcher = SuprsonicFetcher(mode="standard")  # fast, standard (JavaScript) or thorough (anti-bot)
result = fetcher.run(urls=["https://haystack.deepset.ai"])
documents = result["documents"]  # Markdown content, url/title/description/links in meta
```

A page that cannot be read is skipped and listed in `meta["failed"]` with the reason, unless `raise_on_failure=True`.

## SuprsonicVideoTranscriptFetcher (cloud-safe YouTube, TikTok & Instagram transcripts)

Direct YouTube transcript scraping breaks on AWS/GCP/Render IPs. `SuprsonicVideoTranscriptFetcher` fetches captions first via `/v1/video/info` (1 credit, or $2/1k from a prepaid balance) and automatically falls back to `/v1/audio/transcribe` (3 credits up to 10 minutes) for uncaptioned videos or Instagram Reels, returning Haystack `Document` objects:

```python
from haystack_integrations.components.fetchers.suprsonic import SuprsonicVideoTranscriptFetcher

videos = SuprsonicVideoTranscriptFetcher()  # reads SUPRSONIC_API_KEY
result = videos.run(urls=["https://www.youtube.com/watch?v=jNQXAC9IVRw"])
documents = result["documents"]  # transcript text as content; url, title, language, source in meta
```

## In a pipeline

```python
from haystack import Pipeline

pipeline = Pipeline()
pipeline.add_component("search", SuprsonicWebSearch(top_k=3, vertical="news"))
pipeline.add_component("fetch", SuprsonicFetcher())
pipeline.connect("search.links", "fetch.urls")
pages = pipeline.run({"search": {"query": "open-source LLM frameworks"}})
```

Runnable scripts live in [`examples/`](https://github.com/founden-bot/suprsonic-haystack/tree/main/examples): [`search_and_fetch_pipeline.py`](https://github.com/founden-bot/suprsonic-haystack/blob/main/examples/search_and_fetch_pipeline.py) and [`google_maps_leads.py`](https://github.com/founden-bot/suprsonic-haystack/blob/main/examples/google_maps_leads.py).

## Key and credits

Get a key with 25 free credits at [suprsonic.ai/get-api-key](https://suprsonic.ai/get-api-key?utm_source=pypi&utm_medium=haystack&utm_campaign=readme) and set `SUPRSONIC_API_KEY`. A search in `serp` mode costs 1 credit, a Maps page 2, a fast fetch 1; failed calls cost nothing. Credits are bought once, with no subscription, and never expire: [$9 for 500](https://suprsonic.ai/get-api-key?buy_pack=starter_500&utm_source=pypi&utm_medium=haystack&utm_campaign=readme), [$25 for 2,000](https://suprsonic.ai/get-api-key?buy_pack=builder_2000&utm_source=pypi&utm_medium=haystack&utm_campaign=readme), or a [$25 balance priced per 1,000 calls](https://suprsonic.ai/get-api-key?buy_pack=balance_25&utm_source=pypi&utm_medium=haystack&utm_campaign=readme) ($3 per 1,000 searches).

Need keyless pay-per-call for autonomous agents? All 26 capabilities (including search, scraping, video download, SRT/VTT subtitles, and Google Maps) are also live at [suprsonic.ai/pay-per-call](https://suprsonic.ai/pay-per-call) ($0.01 to $0.09/call via x402 Base USDC or Stripe MPP).

API reference: https://suprsonic.ai/docs/api. Issues: https://github.com/founden-bot/suprsonic-haystack/issues. Contact: support@suprsonic.ai.

## Live Browser Tools, Agent Skills & Hugging Face Spaces

Try Suprsonic capabilities directly in your browser (25 free credits on signup, no card; failed calls cost $0; keyless x402 & Stripe MPP available from `$0.01-$0.18/call`):

- **Video & Audio:** [TikTok Downloader](https://suprsonic.ai/tiktok-video-downloader), [Facebook Downloader](https://suprsonic.ai/facebook-video-downloader), [Video Clipper](https://suprsonic.ai/video-clipper), [SRT/VTT Subtitle Generator](https://suprsonic.ai/subtitle-generator), [Video to Frames](https://suprsonic.ai/video-to-frames), [Audio Transcriber](https://suprsonic.ai/audio-transcriber), [Ad Breakdown](https://suprsonic.ai/ad-breakdown)
- **Web Data & Enrichment:** [Email Verifier](https://suprsonic.ai/email-verifier), [Work Email Finder](https://suprsonic.ai/email-finder), [Phone Validator](https://suprsonic.ai/phone-validator), [Google Maps Scraper](https://suprsonic.ai/google-maps-scraper), [Company Enrichment](https://suprsonic.ai/company-enrichment), [Website Screenshot](https://suprsonic.ai/website-screenshot)
- **Document AI & Media:** [Invoice OCR Parser](https://suprsonic.ai/invoice-parser), [Background Remover](https://suprsonic.ai/background-remover), [File Converter](https://suprsonic.ai/file-converter), [JSON Extractor](https://suprsonic.ai/json-extractor)
- **Ecosystem:** [14 Agent Skills](https://github.com/founden-bot/suprsonic-skills) | [20 Live Hugging Face Spaces](https://huggingface.co/suprsonic) | [n8n Verified Node & 9 Blueprints](https://github.com/founden-bot/n8n-suprsonic-workflows)
