"""What one keyed commerce write asks for, in the form retries and chat plans compare."""

import json

from app.core.contracts import (
    AddToCartInput,
    CancelOrderInput,
    PlaceOrderInput,
    PreviewOrderInput,
    UpdateCartInput,
)
from app.core.crypto import Secrets, digest

Write = AddToCartInput | UpdateCartInput | PreviewOrderInput | PlaceOrderInput | CancelOrderInput

OPERATIONS: dict[type[Write], str] = {
    AddToCartInput: "add_to_cart",
    UpdateCartInput: "update_cart",
    PreviewOrderInput: "preview_order",
    PlaceOrderInput: "place_order",
    CancelOrderInput: "cancel_order",
}


def intent(write: Write) -> tuple[str, str | None, dict[str, object]]:
    """(operation, retry key, request). Only the browser adds an expected version to an add."""
    request: dict[str, object] = write.model_dump(mode="json", exclude={"idempotency_key"})
    if isinstance(write, AddToCartInput):
        request["expected_cart_version"] = None
    return OPERATIONS[type(write)], write.idempotency_key, request


def fingerprint(secrets: Secrets, key: str, request: dict[str, object]) -> tuple[str, str]:
    """(key digest, request digest). Canonical, so the same request always matches."""
    canonical = json.dumps(request, sort_keys=True, default=str)
    return digest(secrets.token, key), digest(secrets.token, canonical)
