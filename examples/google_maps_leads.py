"""Pull structured local business leads from Google Maps into Haystack Documents.

Run:
    export SUPRSONIC_API_KEY="omk_..."
    python examples/google_maps_leads.py "coffee shops in Austin, Texas"
"""

from __future__ import annotations

import sys

from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch


def main() -> None:
    query = sys.argv[1] if len(sys.argv) > 1 else "coffee shops in Austin, Texas"
    maps = SuprsonicWebSearch(mode="serp", vertical="maps", top_k=5)
    result = maps.run(query=query)
    docs = result["documents"]
    print(f"Found {len(docs)} Google Maps places for {query!r}:")
    for doc in docs:
        name = doc.meta.get("title") or doc.meta.get("name") or "(unnamed)"
        rating = doc.meta.get("rating")
        website = doc.meta.get("website") or doc.meta.get("link") or ""
        print(f"  - {name} | rating={rating} | {website}")


if __name__ == "__main__":
    main()
