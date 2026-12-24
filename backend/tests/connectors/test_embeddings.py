"""The embeddings adapter, against a fake transport. No live call."""

import json

import httpx
import pytest

from app.connectors.embeddings import Embedder, EmbeddingError


def embedder(handler, send_dimensions: bool = True) -> Embedder:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return Embedder("https://embed.test/v1", "test-key", "model-x", 2, send_dimensions, client)


async def test_vectors_come_back_in_the_order_of_the_texts():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        data = [{"index": 1, "embedding": [0.0, 1.0]}, {"index": 0, "embedding": [1.0, 0.0]}]
        return httpx.Response(200, json={"data": data})

    assert await embedder(handler).embed(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]
    [request] = seen
    assert request.url.path == "/v1/embeddings"
    assert request.headers["authorization"] == "Bearer test-key"
    assert json.loads(request.content) == {"model": "model-x", "input": ["a", "b"], "dimensions": 2}


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"error": "secret words"}),
        httpx.Response(200, content=b"not json"),
        httpx.Response(200, json={"data": []}),
        httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0]}]}),
    ],
)
async def test_a_bad_answer_raises_without_provider_words(response):
    with pytest.raises(EmbeddingError) as raised:
        await embedder(lambda _: response).embed(["a"])
    assert "secret" not in str(raised.value)
