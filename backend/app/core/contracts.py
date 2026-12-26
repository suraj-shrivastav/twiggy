"""Canonical value types and tool schemas (PRD section 4). Money is integer paise."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

MAX_PAISE = 10**12
MAX_QUANTITY = 1000


class Strict(BaseModel):
    """Reject unknown fields and silent type coercion at every boundary."""

    model_config = ConfigDict(extra="forbid")


class City(StrEnum):
    BENGALURU = "Bengaluru"
    MUMBAI = "Mumbai"
    DELHI = "Delhi"
    HYDERABAD = "Hyderabad"
    CHENNAI = "Chennai"
    PUNE = "Pune"


class Diet(StrEnum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"


class VegType(StrEnum):
    VEG = "veg"
    EGG = "egg"
    NONVEG = "nonveg"


class Allergen(StrEnum):
    DAIRY = "dairy"
    EGG = "egg"
    GLUTEN = "gluten"
    PEANUT = "peanut"
    SHELLFISH = "shellfish"
    SOY = "soy"
    TREE_NUT = "tree_nut"


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    SCHEDULED = "SCHEDULED"
    ACTION_REQUIRED = "ACTION_REQUIRED"


class Availability(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    RESTRICTED = "RESTRICTED"


class ErrorCode(StrEnum):
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    NOT_FOUND = "NOT_FOUND"
    UNKNOWN_ALLERGEN = "UNKNOWN_ALLERGEN"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    CSRF_FAILED = "CSRF_FAILED"
    RATE_LIMITED = "RATE_LIMITED"
    TEMPORARILY_UNAVAILABLE = "TEMPORARILY_UNAVAILABLE"
    ALLERGEN_BLOCKED = "ALLERGEN_BLOCKED"
    DIET_BLOCKED = "DIET_BLOCKED"
    CONSTRAINT_WEAKENING = "CONSTRAINT_WEAKENING"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    ETA_EXCEEDED = "ETA_EXCEEDED"
    RESTAURANT_CLOSED = "RESTAURANT_CLOSED"
    DISH_UNAVAILABLE = "DISH_UNAVAILABLE"
    CART_CONFLICT = "CART_CONFLICT"
    CART_RESTAURANT_CONFLICT = "CART_RESTAURANT_CONFLICT"
    EMPTY_CART = "EMPTY_CART"
    STALE_PREVIEW = "STALE_PREVIEW"
    EXPIRED_CONFIRMATION = "EXPIRED_CONFIRMATION"
    CONFIRMATION_CONSUMED = "CONFIRMATION_CONSUMED"
    INVALID_HIGH_VALUE_CHALLENGE = "INVALID_HIGH_VALUE_CHALLENGE"
    CANCELLATION_NOT_ALLOWED = "CANCELLATION_NOT_ALLOWED"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    IDEMPOTENCY_EXPIRED = "IDEMPOTENCY_EXPIRED"
    SHARED_ITEM_BLOCKED = "SHARED_ITEM_BLOCKED"


class ErrorBody(Strict):
    code: str  # An ErrorCode value.
    message: str
    details: dict[str, Any] | None = None


class ErrorEnvelope(Strict):
    """Every failure the HTTP API sends."""

    error: ErrorBody


Id = Annotated[str, Field(min_length=1, max_length=128)]
Key = Annotated[str, Field(min_length=1, max_length=128)]
Paise = Annotated[int, Field(strict=True, ge=0, le=MAX_PAISE)]
Minutes = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]  # A database integer.
# Replacing the cart discards dishes, so only a real JSON boolean may ask for it.
Consent = Annotated[bool, Field(strict=True)]
Quantity = Annotated[int, Field(strict=True, ge=1, le=MAX_QUANTITY)]
Version = Annotated[int, Field(strict=True, ge=1)]
SPICE_LEAST, SPICE_MOST = 0, 5  # 0 is no heat. Nothing is milder than 0.
Spice = Annotated[int, Field(strict=True, ge=SPICE_LEAST, le=SPICE_MOST)]
Rating = Annotated[float, Field(ge=0, le=5)]
Limit = Annotated[int, Field(strict=True, ge=1, le=50)]
Aliases = Annotated[list[Annotated[str, Field(max_length=64)]], Field(max_length=32)]


class DishFilters(Strict):
    diet: Diet | None = None
    excluded_allergens: Aliases | None = None
    max_price_paise: Paise | None = None
    max_eta_minutes: Minutes | None = None
    min_spice_level: Spice | None = None
    max_spice_level: Spice | None = None


class Constraints(Strict):
    diet: Diet | None = None
    excluded_allergens: Aliases | None = None
    max_eta_minutes: Minutes | None = None
    max_total_paise: Paise | None = None


class Restaurant(Strict):
    restaurant_id: str
    name: str
    city: City
    cuisine: str
    rating: float
    is_open: bool


class Dish(Strict):
    dish_id: str
    name: str
    veg_type: VegType | None
    jain_friendly: bool | None
    spice_level: int | None
    allergens: list[Allergen] | None
    price_paise: int
    prep_minutes: int | None
    eta_minutes: int | None
    availability: Availability


class RestaurantMatch(Strict):
    restaurant: Restaurant
    eta_minutes: int | None
    matching_dishes: list[Dish] = Field(max_length=3)


class CartLine(Strict):
    dish_id: str
    name: str
    quantity: int
    unit_price_paise: int
    line_total_paise: int
    diner_membership_id: str | None = None


class Cart(Strict):
    cart_id: str
    cart_version: int
    restaurant_id: str | None
    items: list[CartLine]
    subtotal_paise: int
    fees_paise: int
    total_paise: int
    eta_minutes: int | None
    constraints: Constraints
    max_total_paise: int
    blockers: list[ErrorCode]


class Window(Strict):
    start: datetime
    end: datetime


class OrderEvent(Strict):
    status: OrderStatus
    at: datetime
    reason: str | None = None  # Why a booking was not placed.


class Order(Strict):
    order_id: str
    restaurant_id: str
    items: list[CartLine]
    total_paise: int
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    placed_at: datetime | None
    delivery_window: Window | None
    can_cancel: bool
    scheduled_for: datetime | None = None  # A booking not yet placed: when it will be.


class OrderSnapshot(Strict):
    """One order as the server last read it, sent to the page as it changes."""

    order: Order
    verified_at: datetime


# One text for every agent that reads the tool list: Genie and external MCP clients.
SEARCH_DESCRIPTION = (
    "Find open restaurants in the person's city, each with up to three matching dishes, "
    "cheapest first. For a dish the person named, set dish_name to its words, for example "
    "'chicken biryani'. For a restaurant they named, set restaurant_name. cuisine is one of: "
    "South Indian, North Indian, Chinese, Street Food, Healthy, Seafood, Biryani, Desserts. "
    "Leave out every argument you do not need. Price, time, diet, allergen and spice "
    "limits go inside filters. If similar_dish_names comes back, no dish has that name: ask "
    "the person which they meant before searching again."
)


class SearchRestaurantsInput(Strict):
    city: City | None = None
    cuisine: Annotated[str, Field(max_length=64)] | None = None
    restaurant_name: Annotated[str, Field(max_length=64)] | None = None
    dish_name: Annotated[str, Field(max_length=64)] | None = None
    min_rating: Rating | None = None
    filters: DishFilters | None = None
    cursor: Annotated[str, Field(max_length=512)] | None = None
    limit: Limit = 20


class SearchRestaurantsResult(Strict):
    restaurants: list[RestaurantMatch]
    next_cursor: str | None
    # Only when no dish has the asked name: spellings the person may have meant.
    similar_dish_names: list[str] = Field(default_factory=list)


class GetMenuInput(Strict):
    restaurant_id: Id
    filters: DishFilters | None = None
    cursor: Annotated[str, Field(max_length=512)] | None = None
    limit: Limit = 20


class GetMenuResult(Strict):
    restaurant: Restaurant
    dishes: list[Dish]
    next_cursor: str | None


class AddToCartInput(Strict):
    dish_id: Id
    quantity: Quantity
    constraints: Constraints | None = None
    replace_cart: Consent = False
    cart_id: Id | None = None
    idempotency_key: Key | None = None


class ItemInput(Strict):
    dish_id: Id
    quantity: Quantity


class UpdateCartInput(Strict):
    items: Annotated[list[ItemInput], Field(max_length=100)]
    expected_cart_version: Version
    constraints: Constraints | None = None
    cart_id: Id | None = None
    replace_cart: Consent = False
    idempotency_key: Key | None = None


class ViewCartInput(Strict):
    cart_id: Id | None = None


class PreviewOrderInput(Strict):
    cart_id: Id | None = None
    order_at: datetime | None = None  # Place the order then, not now.
    idempotency_key: Key | None = None


class PreviewOrderResult(Strict):
    cart: Cart
    destination_label: str
    delivery_window: Window | None
    order_at: datetime | None = None
    confirmation_id: str
    expires_at: datetime
    requires_second_approval: bool


class PlaceOrderInput(Strict):
    confirmation_id: Id
    high_value_challenge: Id | None = None
    idempotency_key: Key | None = None


class PlaceOrderResult(Strict):
    """One object schema for both outcomes."""

    outcome: Literal["PLACED", "HIGH_VALUE_CONFIRMATION_REQUIRED"]
    order: Order | None = None
    high_value_challenge: str | None = None
    total_paise: int | None = None
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def outcome_fields(self) -> Self:
        challenge = (self.high_value_challenge, self.total_paise, self.expires_at)
        if self.outcome == "PLACED":
            if self.order is None or any(v is not None for v in challenge):
                raise ValueError("PLACED carries only the order")
        elif self.order is not None or any(v is None for v in challenge):
            raise ValueError("challenge outcome needs challenge, total and expiry")
        return self


class TrackOrderInput(Strict):
    order_id: Id


class TrackOrderResult(Strict):
    order: Order
    events: list[OrderEvent]


class CancelOrderInput(Strict):
    order_id: Id
    idempotency_key: Key | None = None


class CancelOrderResult(Strict):
    order: Order


class GetProfileInput(Strict):
    pass


class ProfileSummary(Strict):
    city: City
    diet: Diet
    allergens: list[Allergen]
    default_budget_paise: int
    has_delivery_address: bool


class Meal(StrEnum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    SNACK = "snack"
    DINNER = "dinner"


class PreferenceKind(StrEnum):
    LIKE = "like"
    DISLIKE = "dislike"


Term = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=40)
]


class Preference(Strict):
    term: Term
    kind: PreferenceKind


class DishHabit(Strict):
    dish_id: str
    name: str
    restaurant_name: str
    quantity: int
    times: int  # Orders that held the dish, at any time of day.


class MealHabit(Strict):
    meal: Meal
    orders: int
    usual: list[DishHabit]  # One restaurant's dishes. Empty when nothing repeats.
    last: list[DishHabit]  # The dishes of the latest order.
    usual_spend_paise: int | None


class Habits(Strict):
    orders_counted: int
    meals: list[MealHabit]


class Memory(Strict):
    meal_now: Meal  # So that every reader agrees on which meal time it is.
    habits: Habits
    preferences: list[Preference]


class ListOrdersInput(Strict):
    cursor: Annotated[str, Field(max_length=512)] | None = None
    limit: Limit = 10
    scheduled: bool = False  # Only bookings that are not placed yet.


class OrderedDish(Strict):
    dish_id: str
    quantity: int


class OrderSummary(Strict):
    order_id: str
    status: OrderStatus
    placed_at: datetime | None
    scheduled_for: datetime | None
    restaurant_id: str
    restaurant_name: str
    items: list[OrderedDish]
    total_paise: int


class ListOrdersResult(Strict):
    orders: list[OrderSummary]
    next_cursor: str | None


TOOL_SCHEMAS: dict[str, tuple[type[BaseModel], type[BaseModel]]] = {
    "search_restaurants": (SearchRestaurantsInput, SearchRestaurantsResult),
    "get_menu": (GetMenuInput, GetMenuResult),
    "add_to_cart": (AddToCartInput, Cart),
    "view_cart": (ViewCartInput, Cart),
    "preview_order": (PreviewOrderInput, PreviewOrderResult),
    "place_order": (PlaceOrderInput, PlaceOrderResult),
    "track_order": (TrackOrderInput, TrackOrderResult),
    "cancel_order": (CancelOrderInput, CancelOrderResult),
    "get_profile": (GetProfileInput, ProfileSummary),
    "list_orders": (ListOrdersInput, ListOrdersResult),
    "update_cart": (UpdateCartInput, Cart),
}
