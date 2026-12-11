"""Tests for the Suprsonic Haystack components: mocked HTTP, pipeline serialization, and live calls with a key.

    pip install -e . pytest && pytest tests            # SUPRSONIC_API_KEY set also runs the live tests
"""

import os
from unittest.mock import patch

import httpx
import pytest
from haystack import Pipeline
from haystack.utils import Secret

from haystack_integrations.components.fetchers.suprsonic import SuprsonicFetcher
from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch
from haystack_integrations.components.websearch.suprsonic.suprsonic_websearch import SuprsonicError

KEY = "omk_test_placeholder_key"  # pragma: allowlist secret
LIVE_KEY = os.environ.get("SUPRSONIC_API_KEY", "")
live = pytest.mark.skipif(not LIVE_KEY, reason="SUPRSONIC_API_KEY not set")

SEARCH = {
    "answer": None,
    "citations": [],
    "organic_results": [
        {"title": "Haystack", "url": "https://haystack.deepset.ai", "snippet": "Open-source AI orchestration.", "position": 1},
        {"title": "No snippet", "url": "https://example.com", "snippet": None, "position": 2},
    ],
}


def ok(data):
    return httpx.Response(200, json={"success": True, "data": data}, request=httpx.Request("POST", "https://suprsonic.ai"))


def refused(status, body):
    return httpx.Response(status, json=body, request=httpx.Request("POST", "https://suprsonic.ai"))


def test_search_documents_and_links():
    search = SuprsonicWebSearch(api_key=Secret.from_token(KEY), top_k=5)
    with patch("httpx.post", return_value=ok(SEARCH)) as post:
        result = search.run(query="haystack")
    assert post.call_args.args[0] == "https://suprsonic.ai/v1/search"
    assert post.call_args.kwargs["json"] == {"query": "haystack", "mode": "serp", "vertical": "web", "num_results": 5, "country": "us"}
    assert post.call_args.kwargs["headers"]["Authorization"] == f"Bearer {KEY}"
    assert [d.content for d in result["documents"]] == ["Open-source AI orchestration.", "No snippet"]
    assert result["documents"][0].meta["url"] == "https://haystack.deepset.ai"
    assert result["links"] == ["https://haystack.deepset.ai", "https://example.com"]
    assert result["answer"] == ""


def test_ai_answer_is_first_document_and_maps_uses_serp():
    search = SuprsonicWebSearch(api_key=Secret.from_token(KEY), mode="ai")
    data = {**SEARCH, "answer": "Haystack is a framework.", "citations": [{"url": "https://x.dev"}]}
    with patch("httpx.post", return_value=ok(data)):
        result = search.run(query="what is haystack")
    assert result["answer"] == "Haystack is a framework."
    assert result["documents"][0].meta["type"] == "answer"
    with patch("httpx.post", return_value=ok(SEARCH)) as post:
        search.run(query="coffee in Austin", vertical="maps")
    assert post.call_args.kwargs["json"]["mode"] == "serp"


def test_refusal_is_worded_and_key_redacted():
    search = SuprsonicWebSearch(api_key=Secret.from_token(KEY))
    with patch("httpx.post", return_value=refused(402, {"detail": {"title": "Insufficient credits", "detail": f"key {KEY}"}})):
        with pytest.raises(SuprsonicError) as err:
            search.run(query="x")
    assert "HTTP 402" in str(err.value) and "Insufficient credits" in str(err.value) and KEY not in str(err.value)


def test_fetcher_skips_failures_unless_asked():
    fetcher = SuprsonicFetcher(api_key=Secret.from_token(KEY))
    page = {"content": "# Example", "title": "Example", "links": []}
    with patch("httpx.post", side_effect=[ok(page), httpx.ReadTimeout("slow")]):
        result = fetcher.run(urls=["https://example.com", "https://slow.example"])
    assert [d.content for d in result["documents"]] == ["# Example"]
    assert "timed out" in result["meta"]["failed"]["https://slow.example"]
    with patch("httpx.post", side_effect=httpx.ReadTimeout("slow")):
        with pytest.raises(SuprsonicError):
            SuprsonicFetcher(api_key=Secret.from_token(KEY), raise_on_failure=True).run(urls=["https://slow.example"])


def test_pipeline_round_trip_keeps_env_secret():
    pipeline = Pipeline()
    pipeline.add_component("search", SuprsonicWebSearch(top_k=3, vertical="news"))
    pipeline.add_component("fetch", SuprsonicFetcher(mode="standard"))
    pipeline.connect("search.links", "fetch.urls")
    restored = Pipeline.loads(pipeline.dumps())
    assert restored.get_component("search").vertical == "news"
    assert restored.get_component("fetch").mode == "standard"
    assert "SUPRSONIC_API_KEY" in pipeline.dumps()


@live
def test_live_search_and_fetch():
    result = SuprsonicWebSearch(top_k=3).run(query="Haystack deepset")
    assert result["documents"] and result["links"]
    maps = SuprsonicWebSearch(vertical="maps").run(query="ramen in Amsterdam")
    assert len(maps["documents"]) >= 5 and maps["documents"][0].meta.get("data_id")
    pages = SuprsonicFetcher().run(urls=["https://example.com"])
    assert "documentation examples" in pages["documents"][0].content
