"""Speech to text and text to speech. The speech API is not OpenAI-compatible, so it has its own
small adapter."""

from collections.abc import AsyncIterator, Sequence

import httpx


class SpeechError(Exception):
    """The provider gave no transcript or no sound. Its own words are not kept."""


class Transcriber:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        language: str,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self.url = f"{base_url.rstrip('/')}/listen"
        self.key = api_key
        self.params = {"model": model, "language": language, "smart_format": "true"}
        self.http = http or httpx.AsyncClient(timeout=30)

    async def transcribe(
        self, audio: bytes, content_type: str, keyterms: Sequence[str] = ()
    ) -> str:
        """`keyterms` are words the recording may hold, such as dish names. The provider
        takes each as its own `keyterm` parameter and hears them better."""
        try:
            response = await self.http.post(
                self.url,
                params=[*self.params.items(), *(("keyterm", term) for term in keyterms)],
                content=audio,
                headers={"Authorization": f"Token {self.key}", "Content-Type": content_type},
            )
            response.raise_for_status()
            text = response.json()["results"]["channels"][0]["alternatives"][0]["transcript"]
        except (httpx.HTTPError, ValueError, LookupError, TypeError) as error:
            raise SpeechError from error
        if not isinstance(text, str):
            raise SpeechError
        return text.strip()

    async def close(self) -> None:
        await self.http.aclose()


class Speaker:
    """Reads a reply aloud. The model names the voice, for example provider-voice."""

    def __init__(
        self, base_url: str, api_key: str, model: str, http: httpx.AsyncClient | None = None
    ) -> None:
        self.url = f"{base_url.rstrip('/')}/speak"
        self.key = api_key
        self.params = {"model": model, "encoding": "mp3"}
        # The person is waiting to hear it. Past this the reply stays unread.
        self.http = http or httpx.AsyncClient(timeout=10)

    async def stream(self, text: str) -> AsyncIterator[bytes]:
        """The sound as the provider makes it, so the reply starts after the first part."""
        try:
            async with self.http.stream(
                "POST",
                self.url,
                params=self.params,
                json={"text": text},
                headers={"Authorization": f"Token {self.key}"},
            ) as response:
                kind = response.headers.get("content-type", "")
                if response.status_code != 200 or not kind.startswith("audio/"):
                    raise SpeechError
                async for chunk in response.aiter_bytes():
                    yield chunk
        except httpx.HTTPError as error:
            raise SpeechError from error

    async def close(self) -> None:
        await self.http.aclose()
