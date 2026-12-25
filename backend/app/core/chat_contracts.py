"""Chat turn and stream payloads (master plan C2). Contract only until B7 mounts the routes."""

from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, Field, RootModel, model_validator

from app.core.contracts import (
    Cart,
    Dish,
    ErrorBody,
    Id,
    Order,
    Restaurant,
    Strict,
    Version,
    Window,
)

Step = Literal["review", "high_value"]


class ReviewAction(Strict):
    kind: Literal["review", "refresh_review"]
    cart_id: Id
    order_at: AwareDatetime | None = None  # Chosen on the review: place the order then.


class ApprovalAction(Strict):
    kind: Literal["approve", "decline"]


class ReplacementAction(Strict):
    kind: Literal["confirm_replacement"]
    offer_ref: Id
    cart_id: Id
    expected_cart_version: Version
    restaurant_id: Id


Action = Annotated[ReviewAction | ApprovalAction | ReplacementAction, Field(discriminator="kind")]


class TurnRequest(Strict):
    turn_id: UUID
    conversation_id: UUID | None = None
    text: Annotated[str, Field(min_length=1, max_length=4096)] | None = None
    action: Action | None = None
    display_ref: Id | None = None
    step: Step | None = None

    @model_validator(mode="after")
    def one_input(self) -> Self:
        if (self.text is None) == (self.action is None):
            raise ValueError("exactly one of text or action")
        if (self.display_ref is None) != (self.step is None):
            raise ValueError("display_ref and step travel together")
        if isinstance(self.action, ApprovalAction):
            if self.display_ref is None:
                raise ValueError("approve and decline name the prompt they answer")
        elif self.action is not None and self.display_ref is not None:
            raise ValueError("this action does not answer a prompt")
        return self


class ReviewAddress(Strict):
    label: str
    street: str
    locality: str
    city: str


class Recommendation(Strict):
    restaurant: Restaurant
    dish: Dish
    rank: int
    reason: str


class TextDelta(Strict):
    text: str


class ToolStarted(Strict):
    call_id: str
    label: str


class ToolFinished(Strict):
    call_id: str
    label: str
    outcome: Literal["success", "failed"]


class Recommendations(Strict):
    recommendation_id: str
    cards: list[Recommendation]


class CartUpdated(Strict):
    cart: Cart


class ReviewRequired(Strict):
    display_ref: str
    step: Step
    cart: Cart
    address: ReviewAddress
    destination_label: str
    expires_at: datetime
    delivery_window: Window | None
    order_at: datetime | None = None


class OrderUpdated(Strict):
    order: Order


class ReplacementRequired(Strict):
    offer_ref: str
    cart_id: str
    expected_cart_version: int
    restaurant_id: str
    expires_at: datetime


class StreamError(Strict):
    error: ErrorBody
    recoverable: bool


class Done(Strict):
    state: Literal["completed", "failed"]
    # How the person writes, as Genie last read it. The app greets them the same way.
    language: Literal["en", "hinglish"] | None = None


class _Event(Strict):
    turn_id: UUID
    conversation_id: UUID
    seq: Annotated[int, Field(ge=1)]


class TextDeltaEvent(_Event):
    type: Literal["text_delta"]
    payload: TextDelta


class ToolStartedEvent(_Event):
    type: Literal["tool_started"]
    payload: ToolStarted


class ToolFinishedEvent(_Event):
    type: Literal["tool_finished"]
    payload: ToolFinished


class RecommendationsEvent(_Event):
    type: Literal["recommendations"]
    payload: Recommendations


class CartUpdatedEvent(_Event):
    type: Literal["cart_updated"]
    payload: CartUpdated


class ReviewRequiredEvent(_Event):
    type: Literal["review_required"]
    payload: ReviewRequired


class OrderUpdatedEvent(_Event):
    type: Literal["order_updated"]
    payload: OrderUpdated


class ReplacementRequiredEvent(_Event):
    type: Literal["replacement_required"]
    payload: ReplacementRequired


class StreamErrorEvent(_Event):
    type: Literal["error"]
    payload: StreamError


class DoneEvent(_Event):
    type: Literal["done"]
    payload: Done


EVENT_PAYLOADS: dict[str, type[Strict]] = {
    "text_delta": TextDelta,
    "tool_started": ToolStarted,
    "tool_finished": ToolFinished,
    "recommendations": Recommendations,
    "cart_updated": CartUpdated,
    "review_required": ReviewRequired,
    "order_updated": OrderUpdated,
    "replacement_required": ReplacementRequired,
    "error": StreamError,
    "done": Done,
}


class StreamEvent(
    RootModel[
        Annotated[
            TextDeltaEvent
            | ToolStartedEvent
            | ToolFinishedEvent
            | RecommendationsEvent
            | CartUpdatedEvent
            | ReviewRequiredEvent
            | OrderUpdatedEvent
            | ReplacementRequiredEvent
            | StreamErrorEvent
            | DoneEvent,
            Field(discriminator="type"),
        ]
    ]
):
    """One server-sent event. The type decides the payload."""


class TurnStatus(Strict):
    turn_id: UUID
    conversation_id: UUID
    state: Literal["pending", "completed", "failed"]
    last_seq: int
    cart: Cart | None
    order: Order | None
    review: ReviewRequired | None
    error: ErrorBody | None
    recovery: Literal["pending", "resolved", "fresh_review_required"]
