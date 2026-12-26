"""One chat turn: read the person's words, let the model use the tools, and gate every write.

The model only proposes. Code decides whether the words asked for a change, stamps the retry
key, plans the write, and is the only caller of placement.
"""

import asyncio
import json
import secrets as random
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from time import monotonic
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from app.commerce import data
from app.commerce.eligibility import stricter_diet
from app.commerce.habits import meal_at
from app.commerce.profile import read_street
from app.commerce.service import Commerce
from app.commerce.similar import DishQuery
from app.connectors.embeddings import EmbeddingError
from app.connectors.llm import Completion, LlmClient, LlmError, Message, ToolCall
from app.connectors.pricing import cost_usd
from app.connectors.weather import Weather, WeatherService
from app.core.chat_contracts import (
    ApprovalAction,
    CartUpdated,
    Done,
    OrderUpdated,
    Recommendation,
    Recommendations,
    ReplacementAction,
    ReplacementRequired,
    ReviewAction,
    ReviewAddress,
    ReviewRequired,
    StreamError,
    TextDelta,
    ToolFinished,
    ToolStarted,
    TurnRequest,
)
from app.core.contracts import (
    SPICE_LEAST,
    SPICE_MOST,
    CancelOrderInput,
    Cart,
    City,
    Constraints,
    Diet,
    Dish,
    DishFilters,
    ErrorBody,
    ErrorCode,
    Meal,
    Memory,
    Order,
    PlaceOrderInput,
    PreviewOrderInput,
    Restaurant,
    Term,
    TrackOrderInput,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.errors import DomainError
from app.core.intents import Write
from app.core.settings import Settings
from app.core.telemetry import event
from app.core.tokens import Principal, issue_delegated
from app.core.turns import Turn, TurnStore
from app.db.session import Role
from app.genie import taste
from app.genie.approval import is_affirmative
from app.genie.prompts import PROMPT_REVISION, REPLY_IN, SYSTEM, TOOL_DEFINITIONS, Why
from app.genie.reading import Reading, read
from app.genie.replies import (
    Language,
    celsius,
    noted_line,
    review_line,
    rupees,
    said_time,
    say,
)
from app.genie.tool_client import Connect, ToolError, Tools

Emit = Callable[[str, BaseModel], Awaitable[None]]

TURN_SECONDS = 45
MODEL_ROUNDS = 6
MODEL_DISPATCHES = 8
OUTPUT_TOKENS = 2000
READING_TOKENS = 1000
# Charged for a call whose cost cannot be known, so the spend cap still holds then. It is
# far above a real call: set the list prices (LLM_*_USD_PER_MTOK) to count the real cost.
UNKNOWN_COST_USD = 0.01
CONVERSATIONS = 500
HISTORY_MESSAGES = 12

LABELS = {
    "search_restaurants": "Searching restaurants",
    "get_menu": "Searching menus",
    "view_cart": "Checking the cart",
    "list_orders": "Checking past orders",
    "track_order": "Checking the order",
    "change_cart": "Updating the cart",
    "request_review": "Preparing the review",
    "cancel_order": "Cancelling the order",
    "show_recommendations": "Choosing suggestions",
    "forget_preference": "Updating what Genie remembers",
}
_UNAVAILABLE = ErrorBody(
    code=ErrorCode.TEMPORARILY_UNAVAILABLE, message="Genie is temporarily unavailable."
)


def approves(request: TurnRequest) -> bool:
    """The person confirms what is on screen. Anything else ends that prompt's authority."""
    action = request.action
    if isinstance(action, ApprovalAction):
        return action.kind == "approve"
    return request.display_ref is not None and is_affirmative(request.text or "")


ALTERNATIVES = 5
SEARCH_RESULTS = 5  # Restaurants one search brings the model: the best few, not the city.
_NARROWING = ("dish_name", "restaurant_name", "cuisine")
# The typed limits that may be why a search is empty. Diet and allergens are never one.
_LIMITS = {
    "price": ("max_price_paise",),
    "delivery time": ("max_eta_minutes",),
    "spice": ("min_spice_level", "max_spice_level"),
}
_CLOSEST_BY = {"price": "price_paise", "delivery time": "eta_minutes"}
_NO_FIT = "Nothing open now fits these limits. Tell the person it is not available."
_NONE_OPEN = (
    "No {asked} is open now that fits the person's diet and allergies, at any price or "
    "delivery time. Say that first. A higher budget or a longer wait would not bring it: "
    "never say or suggest that. Do not say that it does not exist."
)
_OUTSIDE = "{asked} is open now, but not within the person's limits."
_BLOCKED = (
    " 'blocked_by' names each limit that alone keeps it out, and the closest dish found "
    "without that limit. Tell the person that limit and that dish with its real price or "
    "time, as 'the closest I found'. Say it in words only: it is not offered and cannot be "
    "added. Ask before changing a limit."
)
_OTHERS_BLOCKED = (
    " Other dishes: none that is open fits the limits either. 'blocked_by' is only about "
    "those other dishes: each limit that alone keeps them out, and the closest other dish "
    "found without that limit. As a second, separate point, tell the person that other "
    "dishes are outside that limit and name that dish with its real price or time, as 'the "
    "closest other dish I found'. Say it in words only: it is not offered and cannot be "
    "added. Ask whether they want other dishes with that limit changed."
)
_NOTHING_ELSE = " Nothing else that is open fits the limits either."
_NO_ONE_LIMIT = " No single limit is the reason: name none."
_OFFER = (
    " Do not search again for it. Tell the person it is not available. 'alternatives' are "
    "other dishes within the same limits: offer them with show_recommendations."
)
_STOP = " Do not search again."
_DID_YOU_MEAN = (
    "Nothing is named '{asked}'. 'alternatives' are the closest dishes in this city. Ask "
    "the person if they meant one of them. Do not add it before they say so."
)
KNOWN_DISHES = 500  # Per conversation.
_ABSENT = (None, "", "None", "none", "null")
_WHOLE = ("limit", "max_price_paise", "max_eta_minutes", "min_spice_level", "max_spice_level")


def _tidy(arguments: dict[str, Any]) -> dict[str, Any]:
    """Put a model's loosely shaped search arguments into the tool's shape.

    Models send limits beside `filters`, numbers as text and "None" for nothing. Meaning is
    not changed: a value that still does not fit is refused by the tool as before.
    """
    given = {k: v for k, v in arguments.items() if v not in _ABSENT}
    nested = given.pop("filters", None)
    filters = dict(nested) if isinstance(nested, dict) else {}
    for key in DishFilters.model_fields:
        if key in given:
            filters.setdefault(key, given.pop(key))
    filters = {k: v for k, v in filters.items() if v not in _ABSENT}
    for values in (given, filters):
        for key in _WHOLE:
            if isinstance(values.get(key), str) and values[key].strip().isdigit():
                values[key] = int(values[key])
    listed = filters.get("excluded_allergens")
    if isinstance(listed, str) and listed.startswith("["):
        try:
            filters["excluded_allergens"] = json.loads(listed)
        except ValueError:
            pass
    rating = given.get("min_rating")
    if isinstance(rating, str):
        try:
            given["min_rating"] = float(rating)
        except ValueError:
            pass
    return given | ({"filters": filters} if filters else {})


def _without(arguments: dict[str, Any], *limits: str) -> dict[str, Any]:
    """The same search with these typed limits dropped. Diet and allergens always stay."""
    dropped = {key for limit in limits for key in _LIMITS[limit]}
    filters = {k: v for k, v in (arguments.get("filters") or {}).items() if k not in dropped}
    rest = {k: v for k, v in arguments.items() if k not in ("filters", "cursor")}
    return rest | ({"filters": filters} if filters else {}) | {"limit": ALTERNATIVES}


def _closest(found: list[dict[str, Any]], limit: str) -> dict[str, Any]:
    """The dish of a search result nearest to the limit it broke, without its ID: it is
    named to the person and never offered. Search is by rating, so it is not the lowest."""
    dishes = [(dish, match) for match in found for dish in match["matching_dishes"]]
    by = _CLOSEST_BY.get(limit)
    dish, match = min(dishes, key=lambda pair: pair[0][by] or 0) if by else dishes[0]
    return {
        "dish_name": dish["name"],
        "restaurant_name": match["restaurant"]["name"],
        "price_paise": dish["price_paise"],
        "eta_minutes": dish["eta_minutes"],
        "spice_level": dish["spice_level"],
    }


_SIGNS = {"set": 0, "add": 1, "subtract": -1}
MENU_DISHES = 50  # One call reads a whole menu: a restaurant has 25 dishes.
# For a swap by spice: the level that nothing goes beyond.
_SPICE_END = {"milder": SPICE_LEAST, "spicier": SPICE_MOST}


async def _quiet(text: str) -> None:
    pass


async def side_by_side(
    call: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]], queries: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Searches that do not need each other's answers, sent together.

    The answers are in the order of the queries, so what is shown does not depend on
    which search came back first. When one fails the others are stopped, and its error
    is the one raised.
    """
    searches = [asyncio.ensure_future(call(query)) for query in queries]
    try:
        return list(await asyncio.gather(*searches))
    except BaseException:
        for search in searches:
            search.cancel()
        await asyncio.gather(*searches, return_exceptions=True)
        raise


def _refusal(code: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message}}


# What the model sends to a tool of ours, read into a type before use.


class Liked(BaseModel):
    dish_id: str
    term: str


class Because(BaseModel):
    dish_id: str
    why: Why


class Shown(BaseModel):
    dish_ids: list[str]
    liked: list[Liked] = []
    because: list[Because] = []


class Forgotten(BaseModel):
    term: Term


class Genie:
    """What outlives a turn. Tests replace `llm` and `connect`."""

    def __init__(
        self, app: FastAPI, settings: Settings, llm: LlmClient | None, connect: Connect
    ) -> None:
        self.app = app
        self.settings = settings
        self.llm = llm
        self.connect = connect
        # In-process guard for the shared provider credit, until a durable reservation exists.
        self.spent_usd = 0.0
        self.cap_reported = False
        # One worker. A restart forgets the wording of earlier turns, never cart or orders.
        self.running: set[asyncio.Task[None]] = set()
        self.history: OrderedDict[tuple[str, str], list[Message]] = OrderedDict()
        # What was said with the newest review of each conversation. A review read again
        # takes its place in the history, so repeated readings do not push the talk out.
        self.review_said: dict[tuple[str, str], str] = {}
        # Dish IDs the database returned in each conversation. Only these may be added.
        self.known: OrderedDict[tuple[str, str], dict[str, None]] = OrderedDict()
        # The later time asked for in each conversation. The dish often comes a message later.
        # How the person last wrote, for the turns the reader does not see (a tapped button).
        self.language: OrderedDict[tuple[str, str], Language] = OrderedDict()

    @property
    def commerce(self) -> Commerce:
        service: Commerce = self.app.state.commerce
        return service

    def store(self) -> TurnStore:
        return TurnStore(self.app.state.db, self.app.state.secrets, self.commerce.clock)

    def at_spend_cap(self) -> bool:
        """Whether this process has used up its model budget. Reported once."""
        cap = self.settings.llm_spend_cap_usd
        if self.spent_usd < cap:
            return False
        if not self.cap_reported:
            self.cap_reported = True
            event("spend_cap_reached", cap_usd=cap)
        return True


class TurnRun:
    def __init__(
        self,
        genie: Genie,
        principal: Principal,
        turn: Turn,
        request: TurnRequest,
        emit: Emit,
        sent: Callable[[], int],
    ) -> None:
        self.genie = genie
        self.commerce = genie.commerce
        self.store = genie.store()
        self.principal = principal
        self.turn = turn
        self.request = request
        self.emit = emit
        self.sent = sent
        self.words = request.text or ""
        self.result: dict[str, Any] = {"text": "", "cart_changed": False}
        self.tools: Tools | None = None
        self.cart: Cart | None = None  # The newest cart this turn has read or written.
        self.may_change = False
        self.city: str | None = None
        self.known: dict[str, None] = {}  # From earlier turns and from orders.
        self.unsure: set[str] = set()  # Found by a loose match: ask before adding.
        self.limits = Constraints()
        self.reading = Reading()
        self.memory: Memory | None = None  # None when switched off or not readable.
        self.meal: Meal | None = None  # None when suggestions by context are switched off.
        self.weather: Weather | None = None  # None also when there is no fresh reading.
        self.seen: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
        self.writes = 0
        self.shown: list[str] = []
        # Seconds each timed step took, and when the first model round began (`_timing`).
        self.spans: dict[str, list[float]] = {"reader": [], "setup": [], "model": [], "tool": []}
        self.first_round: float | None = None
        self.new_paragraph = False

    async def run(self) -> None:
        started = monotonic()
        try:
            await self._run()
        finally:
            self._timing(started)

    @contextmanager
    def _span(self, part: str) -> Iterator[None]:
        """Count the time of this block under `part`."""
        started = monotonic()
        try:
            yield
        finally:
            self.spans[part].append(monotonic() - started)

    def _timing(self, started: float) -> None:
        """Where the turn's time went, as one telemetry event.

        Four parts follow one another and add up to the turn: the time before the first model
        round, the model rounds, the tool calls the model made, and the rest. The reader and
        the setup (MCP session, profile and cart) lie inside the first part and may overlap,
        so they are information and are not added.
        """
        ended = monotonic()
        before = (self.first_round or ended) - started
        rounds, calls = self.spans["model"], self.spans["tool"]

        def ms(seconds: float) -> int:
            return round(seconds * 1000)

        event(
            "turn_timing",
            total_ms=ms(ended - started),
            before_model_ms=ms(before),
            model_ms=[ms(each) for each in rounds],
            tool_ms=[ms(each) for each in calls],
            rest_ms=ms(ended - started - before - sum(rounds) - sum(calls)),
            reader_ms=ms(sum(self.spans["reader"])),
            setup_ms=ms(sum(self.spans["setup"])),
        )

    async def _run(self) -> None:
        state: str = "completed"
        try:
            async with asyncio.timeout(TURN_SECONDS):
                await self._turn()
        except DomainError as error:
            state = "failed"
            await self._error(ErrorBody(**error.envelope()["error"]), recoverable=True)
        except ToolError as error:  # A refusal by the app, such as a closed restaurant.
            state = "failed"
            event("genie_turn_failed", reason=error.code)
            refused = error.body.get("error")
            body = ErrorBody(**refused) if isinstance(refused, dict) else _UNAVAILABLE
            await self._error(body, recoverable=True)
        except (LlmError, TimeoutError) as error:
            state = "failed"
            event("genie_turn_failed", reason=str(error) or type(error).__name__)
            await self._error(_UNAVAILABLE, recoverable=True)
        except Exception as error:  # The stream must end with a safe answer.
            state = "failed"
            event("genie_turn_failed", reason=type(error).__name__)
            await self._error(_UNAVAILABLE, recoverable=True)
        await self._finish(state)

    @property
    def key(self) -> tuple[str, str]:
        return (str(self.principal.actor_id), str(self.turn.conversation_id))

    @property
    def language(self) -> Language:
        return self.genie.language.get(self.key, "en")

    async def _line(self, key: str, **values: Any) -> None:
        """One of the fixed sentences, in the language of the conversation."""
        await self._say(say(key, self.language, **values))

    async def _finish(self, state: str) -> None:
        last = self.sent() + 1  # The done event that follows.
        try:
            await self.store.finish(
                self.principal,
                self.turn,
                "completed" if state == "completed" else "failed",
                self.result,
                last,
            )
        except DomainError:
            event("genie_turn_expired")
        await self.emit(
            "done",
            Done(state="completed" if state == "completed" else "failed", language=self.language),
        )

    async def _error(self, body: ErrorBody, *, recoverable: bool) -> None:
        self.result["error"] = body.model_dump(mode="json")
        await self.emit("error", StreamError(error=body, recoverable=recoverable))

    async def _say(self, text: str) -> None:
        if self.new_paragraph and self.result["text"]:
            text = "\n" + text
        self.new_paragraph = False
        self.result["text"] += text
        await self.emit("text_delta", TextDelta(text=text))

    async def _turn(self) -> None:
        action = self.request.action
        # Admission already retired what was shown before (see `approves`).
        if action is None and not approves(self.request):
            await self._chat()
            return
        try:
            if approves(self.request):
                async with self._connected():
                    await self._approve()
            elif isinstance(action, ApprovalAction):
                await self._line("not_placed")
            elif isinstance(action, ReviewAction):
                async with self._connected():
                    await self._review(action.cart_id, action.order_at)
                await self._say(
                    review_line(
                        Cart(**self.result["review"]["cart"]), action.order_at, self.language
                    )
                )
            elif isinstance(action, ReplacementAction):
                async with self._connected():
                    await self._clear(action)
        finally:
            reviewed = isinstance(action, ReviewAction) and "review" in self.result
            history = self.genie.history.get(self.key, [])
            # The review this one replaces is void. Only the newest is worth the model's room.
            said = self.genie.review_said.get(self.key)
            if reviewed and history and history[-1]["content"] == said:
                history.pop()
            # No model ran, so this is all the next message can know of what happened here.
            self._keep(
                self.key,
                [
                    {"role": "user", "content": self.words},
                    {"role": "assistant", "content": self.result["text"]},
                ],
            )
            if reviewed:
                self.genie.review_said[self.key] = self.result["text"]

    def _connected(self) -> "_Connection":
        return _Connection(self)

    # Writes: planned in the journal first, then sent through MCP.

    async def _write(self, tool: str, write: Write) -> dict[str, Any]:
        assert self.tools
        await self.store.record(self.principal, self.turn, write)
        return await self.tools.call(tool, write.model_dump(mode="json", exclude_none=True))

    def _key(self) -> str:
        self.writes += 1
        return f"genie-{self.turn.turn_id}-{self.writes}"

    async def _cart(self) -> Cart:
        assert self.tools
        self.cart = Cart.model_validate(await self.tools.call("view_cart", {}))
        return self.cart

    async def _known_cart(self) -> Cart:
        """The cart this turn already holds. Every write still checks its version."""
        return self.cart or await self._cart()

    async def _cart_changed(self, cart: Cart) -> None:
        self.cart = cart
        self.result["cart_changed"] = True
        await self.emit("cart_updated", CartUpdated(cart=cart))

    async def _address(self) -> ReviewAddress:
        """For the person's own screen only. It never reaches the model."""
        actor = self.principal.actor_id
        async with self.genie.app.state.db.transaction(Role.ACTOR, actor) as tx:
            customer = await data.load_customer(tx, actor)
        if customer.address is None:
            raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="address_required")
        street, locality = read_street(
            self.genie.app.state.secrets, customer.address.address_detail
        )
        return ReviewAddress(
            label=customer.address.label,
            street=street,
            locality=locality,
            city=customer.address.city,
        )

    async def _offer(
        self, step: str, credentials: dict[str, str], cart: Cart, shown: dict[str, Any]
    ) -> None:
        address = await self._address()
        prompt = await self.store.offer(
            self.principal,
            self.turn,
            credentials["confirmation_id"],
            "high_value" if step == "high_value" else "review",
            credentials | {"shown": json.dumps(shown)},
        )
        review = ReviewRequired(
            display_ref=prompt.display_ref,
            step="high_value" if step == "high_value" else "review",
            cart=cart,
            address=address,
            destination_label=shown["destination_label"],
            expires_at=prompt.expires_at,
            delivery_window=shown["delivery_window"],
            order_at=shown.get("order_at"),
        )
        self.result["review"] = review.model_dump(mode="json")
        await self.emit("review_required", review)

    async def _review(
        self, cart_id: str | None, order_at: datetime | None = None
    ) -> dict[str, Any]:
        """`order_at` comes only from the review card, never from words or the model."""
        preview = await self._write(
            "preview_order",
            PreviewOrderInput(
                cart_id=cart_id,
                order_at=order_at,
                idempotency_key=self._key(),
            ),
        )
        cart = Cart.model_validate(preview["cart"])
        await self._offer(
            "review",
            {"confirmation_id": preview["confirmation_id"]},
            cart,
            {
                "destination_label": preview["destination_label"],
                "delivery_window": preview["delivery_window"],
                "order_at": preview.get("order_at"),
            },
        )
        return {"review": "shown to the person", "total_paise": cart.total_paise}

    async def _approve(self) -> None:
        assert self.request.display_ref and self.request.step
        credentials = await self.store.answer(
            self.principal, self.turn, self.request.display_ref, self.request.step
        )
        shown = json.loads(credentials.pop("shown"))
        placed = await self._write(
            "place_order",
            PlaceOrderInput(
                confirmation_id=credentials["confirmation_id"],
                high_value_challenge=credentials.get("high_value_challenge"),
                idempotency_key=self._key(),
            ),
        )
        if placed["outcome"] == "PLACED":
            order = Order.model_validate(placed["order"])
            await self._ordered(order)
            await self._cart_changed(await self._cart())
            if order.scheduled_for:
                await self._line("scheduled", at=said_time(order.scheduled_for))
            else:
                await self._line("placed")
            return
        cart = await self._cart()
        credentials["high_value_challenge"] = placed["high_value_challenge"]
        await self._offer("high_value", credentials, cart, shown)
        await self._line("confirm_again", total=f"₹{placed['total_paise'] / 100:,.2f}")

    async def _ordered(self, order: Order) -> None:
        self.result["order"] = order.order_id
        await self.emit("order_updated", OrderUpdated(order=order))

    async def _clear(self, action: ReplacementAction) -> None:
        cart = await self._write(
            "update_cart",
            UpdateCartInput(
                items=[],
                expected_cart_version=action.expected_cart_version,
                cart_id=action.cart_id,
                idempotency_key=self._key(),
            ),
        )
        await self._cart_changed(Cart.model_validate(cart))
        await self._line("cleared")

    # The model's turn.

    async def _chat(self) -> None:
        llm = self.genie.llm
        if llm is None or self.genie.at_spend_cap():
            raise LlmError("unavailable")
        key = self.key
        history = self.genie.history.get(key, [])
        # A short answer to Genie's own question continues the request.
        answering = bool(history) and history[-1]["content"].rstrip().endswith("?")

        async def ask(
            messages: list[Message], tools: list[dict[str, Any]], choice: dict[str, Any]
        ) -> Completion:
            return await self._model(llm, messages, tools, READING_TOKENS, choice)

        # The reader gets the person's words and Genie's own question. Never tool data.
        asked = history[-1]["content"] if answering else None
        before = next((m["content"] for m in reversed(history) if m["role"] == "user"), None)

        async def reading() -> Reading:
            with self._span("reader"):
                return await read(ask, self.words, asked, before if answering else None)

        self.reading, _ = await asyncio.gather(reading(), self._read_memory())
        if self.reading.language:  # A message too short to tell keeps the one before.
            self.genie.language[key] = self.reading.language
            self.genie.language.move_to_end(key)
            while len(self.genie.language) > CONVERSATIONS:
                self.genie.language.popitem(last=False)
        if unlisted := self.reading.unlisted_allergy:
            await self._line("unknown_allergy", food=unlisted)
            self._remember(key, history)
            return
        # Only a message that asks nothing else is answered here. An order, a cancellation or
        # a stated allergy goes the usual way, so nothing the person said is dropped.
        other = self.reading.wants_cart_change or self.reading.wants_cancel or self._about_taste()
        if self.reading.asks_address and not other and not self.reading.excluded_allergens:
            await self._say_address()
            # The model reads the history, so the address itself is not kept in it.
            self._remember(key, history, said="(The app showed the saved delivery address.)")
            return
        self.may_change = self.reading.wants_cart_change or answering
        limits = self.limits = self.reading.limits()
        async with self._connected():
            assert self.tools
            with self._span("setup"):
                profile, cart = await asyncio.gather(
                    self.tools.call("get_profile", {}), self._cart()
                )
            if not answering and (question := await self._question(cart)):
                await self._line(question)
                self._remember(key, history)  # Its answer is read with it, as for an allergy.
                return
            cart = await self._save_limits(cart)
            budget = self.reading.budget() if self.may_change else None
            # Said back, so a wrong reading is seen.
            likes, dislikes = await self._save_tastes()
            if noted := noted_line(limits, budget, self.language, likes, dislikes):
                await self._say(noted)
                self.new_paragraph = True
            if self.reading.lifts_budget:  # Chat cannot drop the cap, so it says how to change it.
                await self._line("cap_stays", amount=rupees(cart.max_total_paise))
                self.new_paragraph = True
            self.city = profile["city"]
            self.known = dict(self.genie.known.get(key, {}))
            spice = await self._cart_spice(cart)
            swap = self.reading.swap  # Read by spice only when the person asked for that.
            if spice and swap and all(v == _SPICE_END[swap] for v in spice.values()):
                await self._line(f"nothing_{swap}")
                self._remember(key, history)
                return
            state = {
                "profile": profile,
                "cart": cart.model_dump(mode="json"),
                "limits_in_this_message": limits.model_dump(mode="json", exclude_none=True),
                "may_change_cart": self.may_change,
            }
            if spice:
                state["cart_spice_levels"] = spice
            if self.memory:
                state["memory"] = taste.for_model(self.memory)
            if context := await self._read_context():
                state["context"] = context
            wanted = self.reading.portions or 1
            if wanted > 1:  # So that the suggestions fit the budget at that quantity.
                left = max(cart.max_total_paise - cart.total_paise, 0)
                state["portions_asked"] = wanted
                state["price_each_to_fit_budget_paise"] = left // wanted
            messages: list[Message] = [
                {"role": "system", "content": SYSTEM},
                {"role": "system", "content": f"Current state: {json.dumps(state)}"},
                *history,
                {"role": "user", "content": self.words},
                # Last, so the language of this message wins over that of the history.
                {"role": "system", "content": REPLY_IN[self.language]},
            ]
            await self._converse(llm, messages)
        self._remember(key, history)
        if "review" in self.result:
            self.genie.review_said[key] = self.result["text"]
        known = self.known | dict.fromkeys(self.seen)
        self.genie.known[key] = dict.fromkeys(list(known)[-KNOWN_DISHES:])
        self.genie.known.move_to_end(key)
        while len(self.genie.known) > CONVERSATIONS:
            self.genie.known.popitem(last=False)

    async def _question(self, cart: Cart) -> str | None:
        """The fixed line to ask when the message names nothing to act on, or None.

        The reader says what the words lack. Code checks that nothing else gives them a
        meaning: a limit or wish in the same message, the cart, a dish of this conversation,
        a past order, the usual order at this time of day, or, when suggestions by context
        are switched on, the meal time and the weather.
        """
        assert self.tools
        said = self.reading
        if not (said.vague_food_request or said.refers_back) or cart.items:
            return None
        states = said.wants_cancel or said.asks_address or said.lifts_budget
        limits = said.budget_rupees is not None or self.limits.model_dump(exclude_none=True)
        if states or limits or said.about_taste():
            return None
        if said.refers_back:
            if self.genie.known.get(self.key):
                return None
            past = await self.tools.call("list_orders", {"limit": 1})
            return None if past["orders"] else "ask_which"
        if self._sky:
            return None  # A request for ideas is what the meal time and the weather answer.
        habit = taste.habit_now(self.memory) if self.memory else None
        return None if habit and habit.usual else "ask_what"

    async def _cart_spice(self, cart: Cart) -> dict[str, int | None]:
        """The spice level of each cart line, when the person asked for a swap by spice.

        One read of the menu of the cart's restaurant. The cart itself holds no spice level.
        """
        if self.reading.swap not in _SPICE_END or not cart.restaurant_id:
            return {}
        menu = {"restaurant_id": cart.restaurant_id, "limit": MENU_DISHES}
        await self._browse("get_menu", menu)
        return {item.dish_id: self._spice(item.dish_id) for item in cart.items}

    def _spice(self, dish_id: str) -> int | None:
        """From what a tool returned in this turn. None when unknown."""
        found = self.seen.get(dish_id)
        return found[1]["spice_level"] if found else None

    def _about_taste(self) -> bool:
        """Whether a stated taste is acted on: only with the memory switched on."""
        return self.genie.settings.enable_preference_memory and self.reading.about_taste()

    async def _read_memory(self) -> None:
        """Habits and likes for this turn. A failure leaves the turn without them."""
        if not self.genie.settings.enable_preference_memory:
            return
        try:
            self.memory = await self.commerce.memory(self.principal)
        except Exception as error:
            event("memory_read_failed", reason=type(error).__name__)

    @property
    def _sky(self) -> WeatherService | None:
        """The weather service. None when suggestions by context are switched off."""
        service: WeatherService | None = self.genie.app.state.weather
        return service

    async def _read_context(self) -> dict[str, str]:
        """The meal time and the weather of this turn, as the labels the model is told.

        No figure goes to the model, so it cannot word the weather itself: code writes the
        line on the card. Empty when suggestions by context are switched off.
        """
        service = self._sky
        if service is None or self.city is None:
            return {}
        # The meal time of the clock the restaurants open by. The weather has its own clock.
        self.meal = meal_at(self.commerce.clock())
        self.weather = await service.current(City(self.city))
        # "unknown" is said, so that the model does not take silence for fair weather.
        sky = self.weather.condition if self.weather else "unknown"
        return {"meal": self.meal.value, "weather": sky}

    def _because(self, why: Why | None) -> tuple[str, dict[str, Any]] | None:
        """The card line for a dish the model chose for the meal time or the weather.

        Only what this turn read is said: without it the mark is dropped.
        """
        if why == "time" and self.meal:
            return "why_time", {"meal": self.meal.value}
        if why == "weather" and self.weather:
            values = {"city": self.city, "temperature": celsius(self.weather.temperature_c)}
            return f"why_weather_{self.weather.condition}", values
        return None

    async def _save_tastes(self) -> tuple[list[str], list[str]]:
        """Save what the person just said they like. Returns only what was saved."""
        likes, dislikes = self.reading.likes, self.reading.dislikes
        if not self.genie.settings.enable_preference_memory or not (likes or dislikes):
            return [], []
        try:
            await self.commerce.remember(self.principal, likes, dislikes)
        except Exception as error:  # A lost wish must not break the order.
            event("preference_save_failed", reason=type(error).__name__)
            return [], []
        await self._read_memory()
        return likes, dislikes

    async def _say_address(self) -> None:
        """Read by code and written to the person's own screen. The model never sees it."""
        try:
            address = await self._address()
        except DomainError:
            await self._line("no_address")
            return
        await self._line("address", **address.model_dump())

    def _remember(
        self, key: tuple[str, str], history: list[Message], said: str | None = None
    ) -> None:
        """Keep this exchange, also when code asked the question: its answer needs it."""
        self.genie.history.pop(key, None)
        self._keep(
            key,
            [
                *history,
                {"role": "user", "content": self.words},
                *self._shown(),
                {"role": "assistant", "content": said or self.result["text"]},
            ],
        )

    def _keep(self, key: tuple[str, str], messages: list[Message]) -> None:
        kept = [*self.genie.history.get(key, []), *(m for m in messages if m["content"])]
        self.genie.history[key] = kept[-HISTORY_MESSAGES:]
        self.genie.history.move_to_end(key)
        while len(self.genie.history) > CONVERSATIONS:
            gone, _ = self.genie.history.popitem(last=False)
            self.genie.review_said.pop(gone, None)

    def _shown(self) -> list[Message]:
        """The cards of this turn, so that "the first one" still means something next turn."""
        cards = [
            f"{n}. {self.seen[i][1]['name']} ({i}) from {self.seen[i][0]['name']}"
            for n, i in enumerate(self.shown, start=1)
        ]
        if not cards:
            return []
        return [{"role": "system", "content": "Dish cards shown, as data: " + "; ".join(cards)}]

    async def _save_limits(self, cart: Cart) -> Cart:
        """Stated limits persist first, so they survive a failed add.

        A question saves only its allergy: that must hold for the order that follows. Its
        diet and budget shape the answer and are not kept.
        """
        asked = self.may_change
        cap = self.reading.cap_paise() if asked else None
        limits = (
            self.limits if asked else Constraints(excluded_allergens=self.limits.excluded_allergens)
        )
        given = limits.model_dump(exclude_none=True)
        if cap is None and not given:
            return cart
        if given:
            try:
                cart = await self.commerce.bind_constraints(
                    self.principal, cart.cart_id, cart.cart_version, limits
                )
            except DomainError as error:
                if error.code is not ErrorCode.CONSTRAINT_WEAKENING:
                    raise
        if cap is not None:
            cart = await self.commerce.approve_budget(
                self.principal, cart.cart_id, cart.cart_version, cap, source="typed"
            )
        await self._cart_changed(cart)
        return cart

    async def _model(
        self,
        llm: LlmClient,
        messages: list[Message],
        tools: list[dict[str, Any]],
        output_tokens: int,
        choice: dict[str, Any] | None = None,
    ) -> Completion:
        """One model call, counted against the spend cap. A reading writes nothing on screen."""
        started = monotonic()
        reply = await llm.complete(
            messages,
            tools,
            on_text=_quiet if choice else self._say,
            max_output_tokens=output_tokens,
            tool_choice=choice,
        )
        usage = reply.usage
        settings = self.genie.settings
        known, basis = cost_usd(
            usage, settings.llm_input_usd_per_mtok, settings.llm_output_usd_per_mtok
        )
        cost = UNKNOWN_COST_USD if known is None else known
        self.genie.spent_usd += cost
        event(
            "model_call",
            prompt=PROMPT_REVISION,
            kind="reading" if choice else "reply",
            input_count=usage.input_tokens if usage else None,
            output_count=usage.output_tokens if usage else None,
            cost_usd=cost,
            cost_basis=basis,
            duration_ms=round((monotonic() - started) * 1000),
        )
        return reply

    async def _converse(self, llm: LlmClient, messages: list[Message]) -> None:
        dispatched = 0
        for _ in range(MODEL_ROUNDS):
            self.first_round = self.first_round or monotonic()
            with self._span("model"):
                reply = await self._model(llm, messages, TOOL_DEFINITIONS, OUTPUT_TOKENS)
            if not reply.tool_calls:
                return
            self.new_paragraph = True
            messages.append(
                {
                    "role": "assistant",
                    "content": reply.text or None,
                    "tool_calls": [
                        {
                            "id": call.call_id,
                            "type": "function",
                            "function": {
                                "name": call.name,
                                "arguments": json.dumps(call.arguments),
                            },
                        }
                        for call in reply.tool_calls
                    ],
                }
            )
            for call in reply.tool_calls:
                dispatched += 1
                if dispatched > MODEL_DISPATCHES:
                    output = _refusal("LIMIT", "No more tool calls in this turn.")
                else:
                    with self._span("tool"):
                        output = await self._dispatch(call)
                messages.append(
                    {"role": "tool", "tool_call_id": call.call_id, "content": json.dumps(output)}
                )
            if "review" in self.result:  # Nothing left for the model to add or claim.
                review = ReviewRequired.model_validate(self.result["review"])
                await self._say(review_line(review.cart, review.order_at, self.language))
                return
            shown_only = all(call.name == "show_recommendations" for call in reply.tool_calls)
            if reply.text.strip() and shown_only and self.shown:
                return  # The answer is already written. Another round would repeat it.
        await self._line("unfinished")

    async def _dispatch(self, call: ToolCall) -> dict[str, Any]:
        label = LABELS.get(call.name)
        if label is None:
            return _refusal("UNKNOWN_TOOL", "There is no such tool.")
        await self.emit("tool_started", ToolStarted(call_id=call.call_id, label=label))
        try:
            output = await self._use(call.name, call.arguments)
        except ToolError as error:
            output = error.body
        except DomainError as error:
            output = error.envelope()
        except (ValueError, KeyError, TypeError):
            output = _refusal("INVALID_ARGUMENT", "The arguments do not fit this tool.")
        await self.emit(
            "tool_finished",
            ToolFinished(
                call_id=call.call_id,
                label=label,
                outcome="failed" if "error" in output else "success",
            ),
        )
        return output

    async def _use(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        assert self.tools
        if name in ("search_restaurants", "get_menu"):
            return await self._browse(name, arguments)
        if name == "view_cart":
            return (await self._cart()).model_dump(mode="json")
        if name in ("list_orders", "track_order"):
            found = await self.tools.call(name, arguments)
            orders = found["orders"] if name == "list_orders" else [found["order"]]
            self.known |= dict.fromkeys(i["dish_id"] for o in orders for i in o["items"])
            return found
        if name == "show_recommendations":
            shown = Shown.model_validate(arguments)
            return await self._recommend(shown.dish_ids, shown.liked, shown.because)
        if name == "forget_preference":
            return await self._forget(Forgotten.model_validate(arguments).term)
        if name == "cancel_order":
            if not self.reading.wants_cancel:
                return _refusal("NOT_REQUESTED", "The person did not ask to cancel.")
            done = await self._write(
                "cancel_order",
                CancelOrderInput(order_id=arguments["order_id"], idempotency_key=self._key()),
            )
            await self._ordered(Order.model_validate(done["order"]))
            return done
        if not self.may_change:
            return _refusal("NOT_REQUESTED", "The person did not ask for this. Ask them first.")
        if name == "request_review":
            return await self._review((await self._known_cart()).cart_id)
        return await self._change(arguments["changes"])

    async def _browse(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Limits from the person's words always apply, whatever the model asked for. So do the
        diet and allergies the cart keeps: they may come from an earlier conversation."""
        assert self.tools
        arguments = _tidy(arguments)
        arguments.pop("city", None)  # The search is always the person's own city.
        stated = self.limits.model_dump(mode="json", exclude_none=True)
        stated.pop("max_total_paise", None)
        kept = (await self._known_cart()).constraints
        if excluded := {*(kept.excluded_allergens or []), *stated.get("excluded_allergens", [])}:
            stated["excluded_allergens"] = sorted(excluded)
        if kept.diet and kept.diet is not Diet.NONVEG:  # Non-veg rules nothing out.
            said = Diet(stated.get("diet", kept.diet))
            stated["diet"] = stricter_diet(kept.diet, said).value
        if stated:
            arguments = arguments | {"filters": (arguments.get("filters") or {}) | stated}
        if name == "search_restaurants":
            arguments["limit"] = SEARCH_RESULTS
        found = await self.tools.call(name, arguments)
        if name == "get_menu":
            if found["restaurant"]["city"] != self.city:
                return _refusal("OTHER_CITY", "That restaurant is not in the person's city.")
            matches = [(found["restaurant"], dish) for dish in found["dishes"]]
        else:
            if not found["restaurants"]:
                found = await self._nothing_found(arguments)
            matches = [
                (match["restaurant"], dish)
                for match in found["restaurants"] + found.get("alternatives", [])
                for dish in match["matching_dishes"]
            ]
        for restaurant, dish in matches:
            self.seen[dish["dish_id"]] = (restaurant, dish)
        return found

    async def _nothing_found(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """An empty search says why, from searches of its own, and brings other dishes
        within the same limits.

        Otherwise the model repeats the search with small changes until the turn runs out,
        and guesses which limit is the reason. At most five searches find the reason: the
        dish and the cuisine with no typed limit, then each typed limit dropped alone.
        """
        assert self.tools
        tools = self.tools
        names = [k for k in _NARROWING if k in arguments]
        empty: dict[str, Any] = {"restaurants": [], "next_cursor": None}
        if "dish_name" in arguments and (near := await self._near(arguments)):
            note = _DID_YOU_MEAN.format(asked=arguments["dish_name"])
            return empty | {"note": note, "alternatives": near}

        async def search(query: dict[str, Any]) -> list[dict[str, Any]]:
            found = await tools.call("search_restaurants", query)
            restaurants: list[dict[str, Any]] = found["restaurants"]
            return restaurants

        filters = arguments.get("filters") or {}
        typed = [limit for limit, keys in _LIMITS.items() if any(k in filters for k in keys)]
        kinds = [arguments] if names else []
        if "dish_name" in arguments and "cuisine" not in arguments:
            # The word may be a cuisine of the data: "dessert" finds Desserts restaurants.
            named = {k: v for k, v in arguments.items() if k != "dish_name"}
            kinds.append(named | {"cuisine": arguments["dish_name"]})
        # Is anything of the kind asked for open at all, whatever its price, time or spice?
        kind: dict[str, Any] | None = None
        free: list[dict[str, Any]] = []
        for query in kinds:
            if query is arguments and not typed:
                continue  # That is the search that just came back empty.
            if free := await search(_without(query, *typed)):
                kind = query
                break
        wider = {k: v for k, v in arguments.items() if k not in _NARROWING}
        base = kind or wider  # With nothing of the kind open, the limits are about any dish.
        # `within` is the base inside all the limits. Only if it is empty does a limit block.
        if kind is arguments:
            alternatives, within = await search(_without(wider)), []
        elif names:
            alternatives = within = await search(_without(base))
        else:
            alternatives = within = []
        blocked = []
        if not within:
            for limit in typed:
                alone = kind is not None and len(typed) == 1  # Then `free` is this search.
                found = free if alone else await search(_without(base, limit))
                if found:
                    blocked.append({"limit": limit, "closest_found": _closest(found, limit)})

        asked = ", ".join(f"{k} '{arguments[k]}'" for k in names)
        if not names:
            note = _NO_FIT
        elif kind is None:
            note = _NONE_OPEN.format(asked=asked)
        else:
            note = _OUTSIDE.format(asked=asked)
        if blocked:
            note += _BLOCKED if kind or not names else _OTHERS_BLOCKED
        elif not within:
            note += (_NOTHING_ELSE if names and kind is None else "") + (
                _NO_ONE_LIMIT if typed else ""
            )
        result = empty | {"note": note + (_OFFER if alternatives else _STOP)}
        if blocked:
            result["blocked_by"] = blocked
        if alternatives:
            result["alternatives"] = alternatives
        return result

    def _offered(self, dish_id: str) -> bool:
        """Whether the database has returned this dish in this conversation."""
        return dish_id in self.seen or dish_id in self.known

    async def _near(self, arguments: dict[str, Any]) -> list[dict[str, Any]]:
        """Dishes here whose names are close to the asked one. None is added without a yes."""
        assert self.tools
        query: DishQuery | None = self.genie.app.state.dish_query
        if query is None:
            return []
        try:
            vector = await query.vector(str(arguments["dish_name"]))
        except EmbeddingError:
            event("dish_query_failed")
            return []
        names = await self.commerce.similar_dish_names(self.principal, vector, query.model_revision)
        asked = {k: v for k, v in arguments.items() if k != "cursor"}
        matches: dict[str, dict[str, Any]] = {}
        tools = self.tools
        searches = [asked | {"dish_name": name, "limit": ALTERNATIVES} for name in names]
        found = await side_by_side(lambda q: tools.call("search_restaurants", q), searches)
        for result in found:
            for match in result["restaurants"]:
                here = matches.setdefault(
                    match["restaurant"]["restaurant_id"], match | {"matching_dishes": []}
                )
                here["matching_dishes"] += match["matching_dishes"]
        near = list(matches.values())[:ALTERNATIVES]
        self.unsure.update(d["dish_id"] for m in near for d in m["matching_dishes"])
        return near

    async def _recommend(
        self, dish_ids: list[str], liked: list[Liked], because: list[Because]
    ) -> dict[str, Any]:
        known = [self.seen[i] for i in dish_ids[:5] if i in self.seen]
        chosen_for = {one.dish_id: one.term for one in liked}
        marked = {one.dish_id: one.why for one in because}
        cards: list[Recommendation] = []
        for restaurant, dish in known:
            if dish["availability"] != "AVAILABLE":
                continue
            key, values = self._because(marked.get(dish["dish_id"])) or taste.reason(
                self.memory, dish["dish_id"], chosen_for.get(dish["dish_id"])
            )
            cards.append(
                Recommendation(
                    restaurant=Restaurant.model_validate(restaurant),
                    dish=Dish.model_validate(dish),
                    rank=len(cards) + 1,
                    reason=say(key, self.language, **values),
                )
            )
        if cards:
            await self.emit(
                "recommendations",
                Recommendations(recommendation_id="rec_" + random.token_urlsafe(12), cards=cards),
            )
        self.shown = [card.dish.dish_id for card in cards]
        return {"shown": self.shown}

    async def _forget(self, term: str) -> dict[str, Any]:
        if not self.reading.wants_forget:
            return _refusal("NOT_REQUESTED", "The person did not ask to forget anything.")
        if self.memory is None or term not in {p.term for p in self.memory.preferences}:
            return _refusal(
                "NOT_FOUND", "That is not a saved like or dislike. Use a term from memory."
            )
        await self.commerce.forget(self.principal, term)
        await self._read_memory()
        return {"forgotten": term}

    async def _change(self, changes: list[dict[str, Any]]) -> dict[str, Any]:
        """The model names the dish and the kind of change. The sum is done here."""
        cart = await self._known_cart()
        lines = {item.dish_id: item.quantity for item in cart.items}
        for change in changes:
            dish_id, action = change["dish_id"], change["action"]
            if self.reading.swap in _SPICE_END and action != "swap":
                # A removal is committed at once, so it is stopped before any write.
                return _refusal(
                    "USE_SWAP",
                    "The person asked to replace a dish. Use only the action swap, with "
                    "with_dish_id.",
                )
            if action == "swap":
                if self.reading.swap is None:
                    return _refusal(
                        "NOT_REQUESTED",
                        "The person did not ask to replace a dish. The lines of the cart "
                        "stay. To put a new dish in the cart use add.",
                    )
                other = change["with_dish_id"]
                if refused := self._swap_refused(lines, dish_id, other):
                    return refused
                count = lines.pop(dish_id)
                lines[other] = lines.get(other, 0) + count
                continue
            if action == "remove":
                lines.pop(dish_id, None)
                continue
            count = change["quantity"]
            if action not in _SIGNS or type(count) is not int or count < 1:
                raise ValueError(action)
            if dish_id not in lines and action != "subtract":
                if refused := self._not_addable(dish_id):
                    return refused
            lines[dish_id] = (
                count if action == "set" else lines.get(dish_id, 0) + _SIGNS[action] * count
            )
            if lines[dish_id] < 1:
                del lines[dish_id]
        write = UpdateCartInput.model_validate(
            {
                "items": [{"dish_id": d, "quantity": q} for d, q in lines.items()],
                "expected_cart_version": cart.cart_version,
                "cart_id": cart.cart_id,
                "idempotency_key": self._key(),
            }
        )
        try:
            updated = Cart.model_validate(await self._write("update_cart", write))
        except ToolError as error:
            self.cart = None  # It may have changed elsewhere. Read it again before the next use.
            if error.code == ErrorCode.CART_RESTAURANT_CONFLICT:
                await self._ask_to_replace(cart, changes)
            raise
        await self._cart_changed(updated)
        return updated.model_dump(mode="json")

    def _not_addable(self, dish_id: str) -> dict[str, Any] | None:
        """Why a dish that is not in the cart may not be put there, or None."""
        if dish_id in self.unsure:
            return _refusal("ASK_FIRST", "Ask the person if they meant this dish.")
        if not self._offered(dish_id):
            return _refusal("UNKNOWN_DISH", "Search first and use a dish_id from the result.")
        return None

    def _swap_refused(self, lines: dict[str, int], old: str, new: str) -> dict[str, Any] | None:
        """Why this swap may not be done, or None. Checked before anything is written."""
        if old not in lines:
            return _refusal("NOT_IN_CART", "dish_id must be a line of the cart.")
        if new not in lines and (refused := self._not_addable(new)):
            return refused
        wanted = self.reading.swap
        if wanted not in _SPICE_END:
            return None
        was, now = self._spice(old), self._spice(new)
        if was is None or now is None:
            return _refusal(
                "SPICE_UNKNOWN",
                "The spice level of one of the two dishes is not known. Choose a dish from "
                "the menu of the cart's restaurant that has a spice_level.",
            )
        if now < was if wanted == "milder" else now > was:
            return None
        code = f"NOT_{wanted.upper()}"
        if was == _SPICE_END[wanted]:
            why = f"The dish in the cart is at spice level {was}: nothing is {wanted}."
            return _refusal(code, f"{why} Tell the person and change nothing.")
        return _refusal(
            code,
            f"The dish in the cart is at spice level {was} and this one at {now}, so it is "
            f"not {wanted}. Choose a dish that is.",
        )

    async def _ask_to_replace(self, cart: Cart, wanted: list[dict[str, Any]]) -> None:
        new = [w.get("with_dish_id", w["dish_id"]) for w in wanted]  # A swap brings the other.
        other = next((self.seen[dish_id] for dish_id in new if dish_id in self.seen), None)
        if other is None:
            return
        await self.emit(
            "replacement_required",
            ReplacementRequired(
                offer_ref="rp_" + random.token_urlsafe(18),
                cart_id=cart.cart_id,
                expected_cart_version=cart.cart_version,
                restaurant_id=other[0]["restaurant_id"],
                expires_at=self.commerce.clock() + timedelta(minutes=5),
            ),
        )


class _Connection:
    """The MCP session of one turn, with a short-lived bearer the model never sees."""

    def __init__(self, run: TurnRun) -> None:
        self.run = run

    async def __aenter__(self) -> None:
        genie = self.run.genie
        # Admission issued the bearer together with the turn.
        token = self.run.turn.token or await issue_delegated(
            genie.app.state.db,
            genie.app.state.secrets,
            self.run.principal,
            genie.settings.mcp_delegated_token_ttl_seconds,
        )
        self.context = genie.connect(token)
        with self.run._span("setup"):
            self.run.tools = Tools(await self.context.__aenter__())

    async def __aexit__(self, *details: object) -> None:
        # Close as after success. Given the error, the SDK would wrap it in a group.
        await self.context.__aexit__(None, None, None)


async def status_parts(
    genie: Genie, principal: Principal, turn: Turn
) -> tuple[Cart, Order | None, ReviewRequired | None]:
    """The current cart and order, and the review only while it still matches them."""
    cart = await genie.commerce.view_cart(principal, ViewCartInput())
    result = turn.result or {}
    order = None
    if order_id := result.get("order"):
        order = (
            await genie.commerce.track_order(principal, TrackOrderInput(order_id=order_id))
        ).order
    review = None
    if turn.state == "completed" and (stored := result.get("review")):
        shown = ReviewRequired.model_validate(stored)
        same = (shown.cart.cart_id, shown.cart.cart_version) == (cart.cart_id, cart.cart_version)
        if same and shown.expires_at > genie.commerce.clock():
            review = shown
    return cart, order, review
