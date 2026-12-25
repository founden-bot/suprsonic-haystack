"""Search Google with Suprsonic and return the results as Haystack Documents."""

from typing import Any, Literal

import httpx
from haystack import Document, component, logging
from haystack.utils import Secret

logger = logging.getLogger(__name__)

API_URL = "https://suprsonic.ai/v1/search"
USER_AGENT = "suprsonic-haystack/0.1.2"
Mode = Literal["serp", "ai", "deep"]
Vertical = Literal["web", "news", "scholar", "shopping", "maps", "reviews"]


class SuprsonicError(Exception):
    """A Suprsonic request failed; the message says why, without the API key."""


def _error_text(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text[:300]
    error = body.get("error") if isinstance(body.get("error"), dict) else body.get("detail")
    if isinstance(error, dict):
        parts = [str(error[k]) for k in ("title", "detail") if error.get(k)]
        base = ": ".join(parts)
        pay_url = error.get("payment_url")
        alt = error.get("alternative_action")
        if pay_url and str(pay_url) not in base:
            return f"{base} ({pay_url})" if base else str(pay_url)
        if alt and str(alt) not in base:
            return f"{base} {alt}" if base else str(alt)
        return base
    return str(error or "")[:300]


def suprsonic_post(url: str, api_key: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    """POST to the Suprsonic API and return the answer's `data` object, or raise SuprsonicError."""
    body = {k: v for k, v in payload.items() if v is not None and v != ""}
    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": USER_AGENT}
    try:
        response = httpx.post(url, json=body, headers=headers, timeout=timeout)
    except httpx.TimeoutException as exc:
        msg = f"Suprsonic request timed out after {timeout:g} seconds."
        raise SuprsonicError(msg) from exc
    except httpx.RequestError as exc:
        msg = f"Could not reach Suprsonic: {type(exc).__name__}"
        raise SuprsonicError(msg) from exc
    if not response.is_success:
        detail = _error_text(response).replace(api_key, "***")
        msg = f"Suprsonic answered HTTP {response.status_code}" + (f": {detail}" if detail else "")
        raise SuprsonicError(msg)
    answer = response.json()
    if not isinstance(answer, dict) or answer.get("success") is False or not isinstance(answer.get("data"), dict):
        detail = _error_text(response).replace(api_key, "***")
        msg = "Suprsonic could not complete the request" + (f": {detail}" if detail else ".")
        raise SuprsonicError(msg)
    return answer["data"]


@component
class SuprsonicWebSearch:
    """
    Searches Google with Suprsonic and returns the results as Haystack Documents.

    `serp` mode returns Google's results page, `ai` a written answer with the pages it cites, `deep` both.
    The vertical picks Google's web results, News, Scholar papers, Shopping products, Maps places (20 a page)
    or one place's reviews (pass the place's `data_id` or `place_id` as the query). You need a Suprsonic API
    key from [suprsonic.ai](https://suprsonic.ai/get-api-key); a failed call costs nothing.

    ### Usage example

    ```python
    from haystack_integrations.components.websearch.suprsonic import SuprsonicWebSearch

    websearch = SuprsonicWebSearch(top_k=5)  # reads SUPRSONIC_API_KEY
    result = websearch.run(query="What is Haystack by deepset?")
    documents = result["documents"]
    links = result["links"]
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("SUPRSONIC_API_KEY"),
        top_k: int = 10,
        mode: Mode = "serp",
        vertical: Vertical = "web",
        country: str = "us",
        timeout: float = 60.0,
    ) -> None:
        """
        Create a Suprsonic web search component.

        :param api_key: Suprsonic API key. Defaults to the `SUPRSONIC_API_KEY` environment variable.
        :param top_k: Organic results to return, from 1 to 10 (Maps and reviews return their page of 20).
        :param mode: `serp`, `ai` or `deep`.
        :param vertical: `web`, `news`, `scholar`, `shopping`, `maps` or `reviews` (serp and deep modes).
        :param country: Two-letter country code of the Google results.
        :param timeout: Seconds to wait for Suprsonic.
        """
        self.api_key = api_key
        self.top_k = top_k
        self.mode = mode
        self.vertical = vertical
        self.country = country
        self.timeout = timeout

    @component.output_types(documents=list[Document], links=list[str], answer=str)
    def run(self, query: str, mode: Mode | None = None, vertical: Vertical | None = None) -> dict[str, Any]:
        """
        Search Google with Suprsonic.

        :param query: The search query, or a place's `data_id` for the `reviews` vertical.
        :param mode: Optional per-run override of the mode.
        :param vertical: Optional per-run override of the vertical.
        :returns: A dictionary with:
            - `documents`: one Document per result (the snippet as content; title, url and the result's other
              fields in meta), plus the written answer as the first Document in `ai` and `deep` modes.
            - `links`: the result URLs.
            - `answer`: the written answer, empty in `serp` mode.
        """
        run_mode = mode or self.mode
        run_vertical = vertical or self.vertical
        if run_vertical != "web" and run_mode == "ai":
            run_mode = "serp"  # the ai answer reads the web only; Google's other verticals come with serp
        data = suprsonic_post(
            API_URL,
            self.api_key.resolve_value() or "",
            {
                "query": query,
                "mode": run_mode,
                "vertical": run_vertical,
                "num_results": max(1, min(int(self.top_k), 10)),
                "country": self.country,
            },
            self.timeout,
        )
        documents: list[Document] = []
        links: list[str] = []
        answer = str(data.get("answer") or "")
        if answer:
            documents.append(Document(content=answer, meta={"type": "answer", "citations": data.get("citations")}))
        for item in data.get("organic_results") or []:
            if not isinstance(item, dict):
                continue
            meta = {k: v for k, v in item.items() if v is not None and k != "snippet"}
            content = str(item.get("snippet") or item.get("title") or "")
            documents.append(Document(content=content, meta=meta))
            if item.get("url"):
                links.append(str(item["url"]))
        logger.debug("Suprsonic search returned {count} documents", count=len(documents))
        return {"documents": documents, "links": links, "answer": answer}
