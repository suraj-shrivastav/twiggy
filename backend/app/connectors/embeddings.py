"""An OpenAI-compatible POST /embeddings client."""

import httpx


class EmbeddingError(Exception):
    """The provider did not give one vector of the expected length per text."""


class Embedder:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        dimensions: int,
        send_dimensions: bool = False,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self.url = f"{base_url.rstrip('/')}/embeddings"
        self.key = api_key
        self.model = model
        self.dimensions = dimensions
        self.send_dimensions = send_dimensions
        self.http = http or httpx.AsyncClient(timeout=60)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        body: dict[str, object] = {"model": self.model, "input": texts}
        if self.send_dimensions:
            body["dimensions"] = self.dimensions
        try:
            response = await self.http.post(
                self.url, json=body, headers={"Authorization": f"Bearer {self.key}"}
            )
            response.raise_for_status()
            data = sorted(response.json()["data"], key=lambda item: item["index"])
            vectors = [item["embedding"] for item in data]
        except (httpx.HTTPError, ValueError, LookupError, TypeError) as error:
            raise EmbeddingError from error
        if len(vectors) != len(texts) or any(len(v) != self.dimensions for v in vectors):
            raise EmbeddingError
        return vectors

    async def close(self) -> None:
        await self.http.aclose()
