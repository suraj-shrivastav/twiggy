"""The exported web app, served from the same origin as the API."""

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

# An unknown path under these prefixes belongs to a client program, never to a page.
RESERVED = ("api", "mcp")


class WebApp(StaticFiles):
    def __init__(self, directory: str) -> None:
        super().__init__(directory=directory, html=True)

    async def get_response(self, path: str, scope: Scope) -> Response:
        if path.split("/", 1)[0] in RESERVED:
            raise HTTPException(404)
        response = await super().get_response(path, scope)
        # Next.js names these files by content hash. Pages must be revalidated after a deploy.
        response.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable"
            if path.startswith("_next/static/") and response.status_code == 200
            else "no-cache"
        )
        return response
