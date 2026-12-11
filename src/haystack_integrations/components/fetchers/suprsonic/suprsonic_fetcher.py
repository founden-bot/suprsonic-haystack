"""Fetch web pages with Suprsonic and return their content as Haystack Documents."""

from typing import Any, Literal

from haystack import Document, component, logging
from haystack.utils import Secret

from haystack_integrations.components.websearch.suprsonic.suprsonic_websearch import SuprsonicError, suprsonic_post

logger = logging.getLogger(__name__)

API_URL = "https://suprsonic.ai/v1/scrape"
ScrapeMode = Literal["fast", "standard", "thorough"]


@component
class SuprsonicFetcher:
    """
    Fetches web pages with Suprsonic and returns their content as Markdown Documents.

    `fast` fetches a page directly, `standard` renders it in a browser, `thorough` uses anti-bot proxies for sites
    that block scrapers. Suprsonic reads the page on its own servers, so only the URL is sent. You need a
    Suprsonic API key from [suprsonic.ai](https://suprsonic.ai/get-api-key); a failed call costs nothing.

    ### Usage example

    ```python
    from haystack_integrations.components.fetchers.suprsonic import SuprsonicFetcher

    fetcher = SuprsonicFetcher(mode="standard")  # reads SUPRSONIC_API_KEY
    result = fetcher.run(urls=["https://haystack.deepset.ai"])
    documents = result["documents"]
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("SUPRSONIC_API_KEY"),
        mode: ScrapeMode = "fast",
        main_content_only: bool = True,
        raise_on_failure: bool = False,
        timeout: float = 90.0,
    ) -> None:
        """
        Create a Suprsonic fetcher.

        :param api_key: Suprsonic API key. Defaults to the `SUPRSONIC_API_KEY` environment variable.
        :param mode: `fast`, `standard` or `thorough`.
        :param main_content_only: Leave out navigation, headers and footers.
        :param raise_on_failure: Raise on the first page that fails, instead of skipping it and logging why.
        :param timeout: Seconds to wait for each page.
        """
        self.api_key = api_key
        self.mode = mode
        self.main_content_only = main_content_only
        self.raise_on_failure = raise_on_failure
        self.timeout = timeout

    @component.output_types(documents=list[Document], meta=dict[str, Any])
    def run(self, urls: list[str]) -> dict[str, Any]:
        """
        Fetch each URL with Suprsonic.

        :param urls: The pages to read.
        :returns: A dictionary with:
            - `documents`: one Markdown Document per page read (url, title, description and links in meta).
            - `meta`: `failed`, the URLs that could not be read, with the reason for each.
        """
        key = self.api_key.resolve_value() or ""
        documents: list[Document] = []
        failed: dict[str, str] = {}
        for url in urls:
            try:
                page = suprsonic_post(
                    API_URL,
                    key,
                    {"url": url, "mode": self.mode, "output": "markdown", "main_content_only": self.main_content_only},
                    self.timeout,
                )
            except SuprsonicError as exc:
                if self.raise_on_failure:
                    raise
                logger.warning("Suprsonic could not read {url}: {error}", url=url, error=str(exc))
                failed[url] = str(exc)
                continue
            meta = {"url": url, **{k: v for k, v in page.items() if v is not None and k != "content"}}
            documents.append(Document(content=str(page.get("content") or ""), meta=meta))
        return {"documents": documents, "meta": {"failed": failed}}
