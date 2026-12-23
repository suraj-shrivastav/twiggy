import httpx
import pytest

from app.core.settings import Settings
from app.main import create_app


def client_for(**settings):
    app = create_app(Settings(_env_file=None, **settings))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture
def web_dir(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Twiggy</h1>")
    (tmp_path / "404.html").write_text("<h1>Missing</h1>")
    (tmp_path / "_next" / "static").mkdir(parents=True)
    (tmp_path / "_next" / "static" / "app.js").write_text("1")
    return str(tmp_path)


async def test_root_serves_the_web_app_and_is_revalidated(web_dir):
    async with client_for(web_dir=web_dir) as client:
        response = await client.get("/?auth=verified")
    assert response.status_code == 200
    assert "Twiggy" in response.text
    assert response.headers["cache-control"] == "no-cache"


async def test_hashed_assets_are_cached_for_good(web_dir):
    async with client_for(web_dir=web_dir) as client:
        response = await client.get("/_next/static/app.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"


async def test_api_routes_win_and_unknown_ones_never_return_a_page(web_dir):
    async with client_for(web_dir=web_dir) as client:
        live = await client.get("/api/health/live")
        missing = [await client.get(path) for path in ("/api/nope", "/api", "/mcp")]
    assert live.json() == {"status": "ok"}
    for response in missing:
        assert response.status_code == 404
        assert response.headers["content-type"] == "application/json"


async def test_missing_page_uses_the_exported_404(web_dir):
    async with client_for(web_dir=web_dir) as client:
        response = await client.get("/nope")
    assert response.status_code == 404
    assert "Missing" in response.text


async def test_without_a_web_build_only_the_api_is_served():
    async with client_for() as client:
        response = await client.get("/")
    assert response.status_code == 404
