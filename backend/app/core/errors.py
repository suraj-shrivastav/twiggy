"""Typed domain failures shared by HTTP and MCP adapters."""

from typing import Any

from app.core.contracts import ErrorCode

MESSAGES: dict[ErrorCode, str] = {
    ErrorCode.INVALID_ARGUMENT: "The request is not valid.",
    ErrorCode.NOT_FOUND: "Not found.",
    ErrorCode.UNKNOWN_ALLERGEN: "That allergen is not recognised.",
    ErrorCode.UNAUTHENTICATED: "Sign in to continue.",
    ErrorCode.CSRF_FAILED: "The request could not be verified.",
    ErrorCode.RATE_LIMITED: "Too many requests. Retry later.",
    ErrorCode.TEMPORARILY_UNAVAILABLE: "Temporarily unavailable. Retry shortly.",
    ErrorCode.ALLERGEN_BLOCKED: "This dish is blocked by an allergen exclusion.",
    ErrorCode.DIET_BLOCKED: "This dish does not fit the diet.",
    ErrorCode.CONSTRAINT_WEAKENING: "An existing restriction cannot be relaxed here.",
    ErrorCode.BUDGET_EXCEEDED: "This would exceed the order budget.",
    ErrorCode.ETA_EXCEEDED: "This cannot arrive within the time limit.",
    ErrorCode.RESTAURANT_CLOSED: "The restaurant is closed.",
    ErrorCode.DISH_UNAVAILABLE: "A dish is no longer available.",
    ErrorCode.CART_CONFLICT: "The cart changed. Refresh and retry.",
    ErrorCode.CART_RESTAURANT_CONFLICT: "The cart has dishes from another restaurant.",
    ErrorCode.EMPTY_CART: "The cart is empty.",
    ErrorCode.STALE_PREVIEW: "The preview is out of date. Review the order again.",
    ErrorCode.EXPIRED_CONFIRMATION: "The confirmation expired. Review the order again.",
    ErrorCode.CONFIRMATION_CONSUMED: "This confirmation already placed an order.",
    ErrorCode.INVALID_HIGH_VALUE_CHALLENGE: "The second approval is not valid.",
    ErrorCode.CANCELLATION_NOT_ALLOWED: "This order can no longer be cancelled.",
    ErrorCode.IDEMPOTENCY_CONFLICT: "This request key was used with different input.",
    ErrorCode.IDEMPOTENCY_EXPIRED: "This request key has expired.",
    ErrorCode.SHARED_ITEM_BLOCKED: "A shared cart item is blocked.",
}

# A refusal whose reason tells the person what to do says so, in place of the general line.
REASONS: dict[str, str] = {
    "order_time_out_of_range": "Choose an order time from 1 minute to 7 days from now.",
    "scheduling_unavailable": "Ordering for a later time is not available.",
}

HTTP_STATUS: dict[ErrorCode, int] = {
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.CSRF_FAILED: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.UNKNOWN_ALLERGEN: 422,
    ErrorCode.INVALID_ARGUMENT: 422,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.TEMPORARILY_UNAVAILABLE: 503,
}


class DomainError(Exception):
    def __init__(self, code: ErrorCode, **details: Any) -> None:
        super().__init__(code.value)
        self.code = code
        self.details = details
        self.status = HTTP_STATUS.get(code, 409)

    def envelope(self) -> dict[str, Any]:
        message = REASONS.get(str(self.details.get("reason")), MESSAGES[self.code])
        error: dict[str, Any] = {"code": self.code.value, "message": message}
        if self.details:
            error["details"] = self.details
        return {"error": error}
