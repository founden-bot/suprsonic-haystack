"""Fetch YouTube, TikTok, Instagram, Facebook, X, and Vimeo transcripts as Haystack Documents from cloud servers."""

import time
from typing import Any

from haystack import Document, component, logging
from haystack.utils import Secret

from haystack_integrations.components.websearch.suprsonic.suprsonic_websearch import SuprsonicError, suprsonic_post

logger = logging.getLogger(__name__)

INFO_URL = "https://suprsonic.ai/v1/video/info"
TRANSCRIBE_URL = "https://suprsonic.ai/v1/audio/transcribe"


@component
class SuprsonicVideoTranscriptFetcher:
    """
    Fetches video transcripts from YouTube, TikTok, Instagram, Facebook, X, and Vimeo as Haystack Documents.

    Designed for cloud servers where direct YouTube caption/video scraping is blocked: reads platform captions first
    via `/v1/video/info` (1 credit, or $2 per 1,000 from a prepaid balance; 0 credits if no captions exist), and
    optionally falls back to audio transcription via `/v1/audio/transcribe` (3 credits up to 10 minutes) when a video
    has no captions or sits on Instagram, Facebook, X, or Vimeo.

    ### Usage example

    ```python
    from haystack_integrations.components.fetchers.suprsonic import SuprsonicVideoTranscriptFetcher

    fetcher = SuprsonicVideoTranscriptFetcher()  # reads SUPRSONIC_API_KEY
    result = fetcher.run(urls=["https://www.youtube.com/watch?v=jNQXAC9IVRw"])
    documents = result["documents"]
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("SUPRSONIC_API_KEY"),
        language: str = "original",
        fallback_to_transcribe: bool = True,
        speaker_labels: bool = False,
        raise_on_failure: bool = False,
        timeout: float = 120.0,
        max_wait: float = 300.0,
    ) -> None:
        """
        Create a cloud-safe video transcript fetcher.

        :param api_key: Suprsonic API key. Defaults to the `SUPRSONIC_API_KEY` environment variable.
        :param language: Caption language (`"original"` or ISO code such as `"en"`).
        :param fallback_to_transcribe: Transcribe audio via `/v1/audio/transcribe` when captions are unavailable.
        :param speaker_labels: Include speaker labels when falling back to audio transcription.
        :param raise_on_failure: Raise on the first URL that fails instead of skipping it and recording `meta["failed"]`.
        :param timeout: Per-request HTTP timeout in seconds.
        :param max_wait: Maximum seconds to wait if audio transcription returns `status="processing"`.
        """
        self.api_key = api_key
        self.language = language
        self.fallback_to_transcribe = fallback_to_transcribe
        self.speaker_labels = speaker_labels
        self.raise_on_failure = raise_on_failure
        self.timeout = timeout
        self.max_wait = max_wait

    def _transcribe(self, key: str, url: str) -> dict[str, Any]:
        payload: dict[str, Any] = {"audio_url": url, "speaker_labels": self.speaker_labels}
        if self.language and self.language != "original":
            payload["language"] = self.language
        deadline = time.monotonic() + self.max_wait
        data = suprsonic_post(TRANSCRIBE_URL, key, payload, self.timeout)
        while data.get("status") == "processing":
            if time.monotonic() >= deadline:
                raise SuprsonicError("Suprsonic transcription timed out while processing.")
            pause = float(data.get("retry_after_seconds") or 5)
            time.sleep(max(0.0, min(pause, deadline - time.monotonic())))
            data = suprsonic_post(TRANSCRIBE_URL, key, payload, self.timeout)
        return data

    @component.output_types(documents=list[Document], meta=dict[str, Any])
    def run(self, urls: list[str]) -> dict[str, Any]:
        """
        Fetch transcripts for each video URL and return them as Haystack Documents.

        :param urls: Public video URLs (YouTube, TikTok, Instagram, Facebook, X, or Vimeo).
        :returns: A dictionary with `documents` and `meta` (`{"failed": {url: reason}}`).
        """
        key = self.api_key.resolve_value() or ""
        documents: list[Document] = []
        failed: dict[str, str] = {}
        for url in urls:
            try:
                info = suprsonic_post(INFO_URL, key, {"url": url, "captions": self.language}, self.timeout)
                captions = info.get("captions") if isinstance(info.get("captions"), dict) else None
                transcript = str((captions or {}).get("transcript") or "").strip()
                if transcript:
                    meta = {
                        "url": url,
                        "source": "captions",
                        "title": info.get("title"),
                        "uploader": info.get("uploader"),
                        "duration_seconds": info.get("duration_seconds"),
                        "language": (captions or {}).get("language"),
                    }
                    documents.append(Document(content=transcript, meta={k: v for k, v in meta.items() if v is not None}))
                    continue
                if not self.fallback_to_transcribe:
                    reason = str(info.get("captions_note") or "No captions available for this video.")
                    if self.raise_on_failure:
                        raise SuprsonicError(reason)
                    failed[url] = reason
                    continue
                tr = self._transcribe(key, url)
                text = str(tr.get("text") or tr.get("transcript") or "").strip()
                if not text:
                    raise SuprsonicError("Empty transcript returned for video.")
                meta = {
                    "url": url,
                    "source": "transcribe",
                    "title": tr.get("title") or info.get("title"),
                    "uploader": info.get("uploader"),
                    "duration_seconds": tr.get("duration_seconds") or info.get("duration_seconds"),
                    "language": tr.get("language"),
                }
                documents.append(Document(content=text, meta={k: v for k, v in meta.items() if v is not None}))
            except SuprsonicError as exc:
                if self.raise_on_failure:
                    raise
                logger.warning("Suprsonic could not transcribe {url}: {error}", url=url, error=str(exc))
                failed[url] = str(exc)
        return {"documents": documents, "meta": {"failed": failed}}
