"""Speech to text. Deepgram is not OpenAI-compatible, so it has its own small adapter."""

import httpx


class SpeechError(Exception):
    """The provider did not give a transcript. Its own words are not kept."""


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

    async def transcribe(self, audio: bytes, content_type: str) -> str:
        try:
            response = await self.http.post(
                self.url,
                params=self.params,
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
