"""Haystack Pipeline: live Google web search -> clean Markdown page fetch with Suprsonic.

Run:
    export SUPRSONIC_API_KEY="omk_..."
    python examples/search_and_fetch_pipeline.py "open-source LLM frameworks"
"""

from __future__ import annotations

import sys

from haystack import Pipeline
from haystack_integrations.components.fetchers.suprsonic import SuprsonicFetcher
from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch


def main() -> None:
    query = sys.argv[1] if len(sys.argv) > 1 else "open-source LLM frameworks"

    pipeline = Pipeline()
    pipeline.add_component("search", SuprsonicWebSearch(top_k=3, mode="serp"))
    pipeline.add_component("fetch", SuprsonicFetcher(mode="fast"))
    pipeline.connect("search.links", "fetch.urls")

    result = pipeline.run({"search": {"query": query}})
    docs = result["fetch"]["documents"]
    print(f"Query: {query!r} -> fetched {len(docs)} Markdown documents")
    for doc in docs:
        title = doc.meta.get("title") or "(no title)"
        url = doc.meta.get("url") or ""
        print(f"  - {title} ({url}) [{len(doc.content or '')} chars]")


if __name__ == "__main__":
    main()
