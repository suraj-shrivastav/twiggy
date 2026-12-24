# Scheduled orders implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** A person picks a date and time, approves the order once, and it is placed at that time.

**Architecture:** A booking is an order row with status `SCHEDULED`. Preview and approval reuse the existing confirmation flow. The existing worker places due bookings after repeating every check through the same cart quote that priced them. In chat, the time is one more field of the message reading (`genie/reading.py`); code carries it to the review.

**Status, 25 December 2026:** Tasks 1, 2, 4 and 5 are built on branch `feat/scheduling`. Added beyond this plan, on the owner's request: a Schedules tab in the navigation and `list_orders(scheduled=true)`. See `PROGRESS.md` for what differs from the steps below.

**Scope, revised 24 December 2026 (owner):** the first release is Tasks 1, 2, 4, 5 and 6. Task 3 (change the time) and the time picker are dropped. A booking is changed by cancelling it and booking again.

**Tech stack:** FastAPI, SQLAlchemy async, Supabase Postgres, Next.js. No new package and no migration.

**Spec:** [PRD](../../../prd.md) and the owner decisions below, 24 December 2026. This plan replaces Tasks 7 and 8 of [the features plan](2026-12-24-twiggy-features.md).

## Global constraints

- Implementation starts when the owner says so. Work on a branch in a separate worktree. Test first. Never work on `main`.
- Commit and push only on the owner's explicit words. No AI attribution or co-author trailer.
- No migration and no hosted database change. If a test shows a missing grant, stop and report.
- Money is integer paise. Allergens and diet are hard blocks.
- Approval words stay as they are. Above ₹2,000 needs a second approval, given at booking.
- Times are stored in UTC and shown in `Asia/Kolkata`.
- `ENABLE_MEAL_SCHEDULING=false` refuses new bookings and changes. Existing bookings still place or cancel.

## Owner decisions

| Topic | Decision |
| --- | --- |
| Meaning of the time | The order is **placed** at that time. Delivery follows after the ETA. |
| Repeat | One time only, from 1 minute to 7 days ahead. |
| Failed check | "Action required", seen when the app is opened. No email or push. |
| Edit | Dropped for the first release. Any change means cancel and book again. |
| Server | A cron job keeps the app awake. |
| How to set it | Chat or voice, and MCP. The time picker is dropped for the first release. |

## Changes from the PRD (record in `prd.md` in Task 6)

1. The requested time is the placement time, not the start of a delivery window.
2. `preview_order` takes `order_at` in place of `requested_delivery_at`.
3. A booking that fails its checks stays "Action required" until the person cancels it. It does not cancel itself.
4. The delivery estimate is `order_at + ETA`, 10 minutes wide, as for an immediate order.

## Flow

```text
preview_order(order_at) -> review -> approve -> SCHEDULED
  at order_at: worker re-checks -> PLACED -> normal timeline
                              \-> ACTION_REQUIRED -> cancel
SCHEDULED -> cancel
```

## Files

| File | Responsibility |
| --- | --- |
| `backend/app/core/contracts.py` | `order_at`, `scheduled_for`, event `reason` |
| `backend/app/commerce/scheduling.py` (new) | time rules, draft from an order, checks at dispatch |
| `backend/app/commerce/checkout.py` | preview and place for a booking |
| `backend/app/commerce/orders.py` | cancel rules, views |
| `backend/app/core/jobs.py` | place due bookings |
| `backend/app/genie/{reading,controller}.py` | chat booking |
| `frontend/src/features/checkout/ReviewCard.tsx`, `orders/Orders.tsx` | booked time, cancel, reason |

## Task order

Tasks 1 and 2 touch commerce only. Tasks 4 and 5 touch `controller.py`, `reading.py` and the chat screen. Voice (PR #9) and `feat/dish-search` (PR #10) are merged, so every task can start from `main` at `1ef87af` or later. PR #10 deleted `genie/intent.py` and `genie/hindi.py`: what the person's words ask for is now read by the model into the typed `Reading` and enforced by code. Do not add word rules.

---

### Task 1: Book a scheduled order

**Files:** create `backend/app/commerce/scheduling.py`, `backend/tests/commerce/test_scheduling.py`; modify `contracts.py`, `checkout.py`, `service.py`, `orders.py`, `core/settings.py`, `main.py`, `mcp_server/tools.py`.

**Produces**

```python
# contracts.py
class PreviewOrderInput(Strict):
    cart_id: Id | None = None
    order_at: datetime | None = None   # replaces requested_delivery_at
    idempotency_key: Key | None = None

# added: PreviewOrderResult.order_at, ReviewRequired.order_at (core/chat_contracts.py),
#        Order.scheduled_for, all `datetime | None = None`

# Commerce(..., scheduling: bool = False)
```

- [x] **Step 1: Write the failing tests** in `test_scheduling.py`.

```python
from datetime import timedelta

import pytest

from app.core.contracts import AddToCartInput, PlaceOrderInput, PreviewOrderInput
from app.core.errors import DomainError
from tests.support.commerce import Clock, commerce, customer, open_dishes


@pytest.fixture
async def booking(app_db, seeded, owner_engine):
    """A customer with one dish in the cart, on a clock the test moves."""
    clock = Clock()
    service = commerce(app_db, clock)
    service.scheduling = True
    person = await customer(app_db)
    (dish,) = await open_dishes(owner_engine, limit=1)
    await service.add_to_cart(person, AddToCartInput(dish_id=dish.id, quantity=1))
    return service, person, clock, dish


async def book(service, person, at):
    preview = await service.preview_order(person, PreviewOrderInput(order_at=at))
    placed = await service.place_order(
        person, PlaceOrderInput(confirmation_id=preview.confirmation_id)
    )
    return preview, placed.order


async def test_approval_books_and_places_nothing_yet(booking):
    service, person, clock, _ = booking
    at = clock() + timedelta(hours=1)
    preview, order = await book(service, person, at)
    assert preview.order_at == at
    assert preview.delivery_window.start == at + timedelta(minutes=preview.cart.eta_minutes)
    assert order.status == "SCHEDULED" and order.placed_at is None
    assert order.scheduled_for == at and order.can_cancel


@pytest.mark.parametrize(
    "delta", [timedelta(seconds=-1), timedelta(seconds=30), timedelta(days=7, seconds=1)]
)
async def test_a_time_outside_the_range_is_refused(booking, delta):
    service, person, clock, _ = booking
    with pytest.raises(DomainError) as refused:
        await service.preview_order(person, PreviewOrderInput(order_at=clock() + delta))
    assert refused.value.details["reason"] == "order_time_out_of_range"


async def test_a_time_without_an_offset_is_refused(booking):
    service, person, clock, _ = booking
    naive = (clock() + timedelta(hours=1)).replace(tzinfo=None)
    with pytest.raises(DomainError):
        await service.preview_order(person, PreviewOrderInput(order_at=naive))


async def test_the_flag_off_refuses_a_booking(booking):
    service, person, clock, _ = booking
    service.scheduling = False
    with pytest.raises(DomainError) as refused:
        await service.preview_order(
            person, PreviewOrderInput(order_at=clock() + timedelta(hours=1))
        )
    assert refused.value.details["reason"] == "scheduling_unavailable"
```

`app_db` stands for the fixture the other commerce tests use for a `Database`; take its real name from `tests/commerce`. Add two more tests in the same shape: a restaurant closed at `order_at` is refused with `RESTAURANT_CLOSED`, and one closed now but open at `order_at` is accepted.

- [x] **Step 2: Run** `uv run pytest tests/commerce/test_scheduling.py -q`. Expected: fail, `order_at` unknown.

- [x] **Step 3: Add the time rule** in `scheduling.py`.

```python
"""Bookings: when one may be made, and whether a due one is still what was approved."""

from datetime import datetime, timedelta

from app.core.contracts import ErrorCode
from app.core.errors import DomainError

EARLIEST = timedelta(minutes=1)
LATEST = timedelta(days=7)
MISSED = timedelta(minutes=30)  # A worker this late asks again instead of placing.


def check_time(at: datetime, now: datetime) -> None:
    if at.tzinfo is None or not now + EARLIEST <= at <= now + LATEST:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="order_time_out_of_range")
```

- [x] **Step 4: Preview at the booked time.** In `checkout.preview` add `order_at: datetime | None`. Call `_facts(tx, secrets, customer, draft, order_at or now)` so hours are judged then. When `order_at` is set, require `quote.cart.eta_minutes`, set `facts["order_at"] = order_at.isoformat()`, return `_window(order_at, eta)` and `order_at`. `expires_at` stays on the real clock. In `service.preview_order`, replace the `scheduling_unavailable` block:

```python
if request.order_at is not None:
    if not self.scheduling:
        raise DomainError(ErrorCode.INVALID_ARGUMENT, reason="scheduling_unavailable")
    scheduling.check_time(request.order_at, self.clock())
```

- [x] **Step 5: Place a booking.** In `checkout.place`, read the time from the sealed snapshot and compare facts at that time:

```python
approved = json.loads(secrets.unseal(confirmation.snapshot))
order_at = datetime.fromisoformat(approved["order_at"]) if "order_at" in approved else None
if order_at is not None and order_at <= now:
    raise DomainError(ErrorCode.STALE_PREVIEW)
facts, quote = await _facts(tx, secrets, customer, draft, order_at or now)
if order_at is not None:
    facts["order_at"] = approved["order_at"]
```

In `_write_order`, a booking has status `SCHEDULED`, `placed_at = NULL`, `next_action_at = order_at`, `dispatch_at = order_at`, `window_start/end = _window(order_at, eta)`, and its first event is `SCHEDULED`. The cart closes as for an immediate order.

- [x] **Step 6: Views and reads.** `orders.view` sets `scheduled_for` from `dispatch_at` when `placed_at` is null. `summaries` takes `scheduled_for` from `v.dispatch_at` and includes `ACTION_REQUIRED`. `Timeline.cancellable` returns `True` for `SCHEDULED` and `ACTION_REQUIRED` before the `placed_at` test. `is_due` and `due_among` skip `SCHEDULED`, because only the worker moves it.
- [x] **Step 7:** Add `enable_meal_scheduling: bool = False` to settings and pass `scheduling=` to `Commerce`. Add to the `preview_order` MCP description: "For a later order send order_at (ISO 8601 with offset), at most 7 days ahead. The order is placed then. Show that time before approval."
- [x] **Step 8: Run** `uv run pytest -q`. Regenerate `openapi.json` and the web types. Expected: all pass. Replace the old `scheduling_unavailable` test input with `order_at`.

### Task 2: Place due bookings

**Files:** modify `scheduling.py`, `core/jobs.py`, `main.py`, `contracts.py` (`OrderEvent.reason: str | None = None`), `orders.py`, `test_scheduling.py`.

**Produces:** `jobs.advance_due_orders(db, secrets, clock, timeline) -> int`; `scheduling.draft_of(tx, secrets, row) -> Draft`; `scheduling.mismatch(tx, secrets, row, now) -> str | None`.

- [x] **Step 1: Failing tests**

```python
async def due(service):
    return await jobs.advance_due_orders(
        service.db, service.secrets, service.clock, service.timeline
    )


async def status(service, person, order):
    return (await service.track_order(person, TrackOrderInput(order_id=order.order_id))).order


async def test_it_is_placed_once_at_its_time(booking):
    service, person, clock, _ = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    await due(service)
    assert (await status(service, person, order)).status == "SCHEDULED"
    clock.advance(hours=1)
    await due(service)
    await due(service)
    found = await service.track_order(person, TrackOrderInput(order_id=order.order_id))
    assert found.order.status == "PLACED" and found.order.placed_at == clock()
    assert [e.status for e in found.events] == ["SCHEDULED", "PLACED"]


async def test_a_changed_price_is_not_placed(booking, owner_engine):
    service, person, clock, dish = booking
    _, order = await book(service, person, clock() + timedelta(hours=1))
    async with owner_engine.begin() as connection:
        await connection.execute(
            text("UPDATE twiggy.dishes SET price_paise = price_paise + 100 WHERE id = :d"),
            {"d": dish.id},
        )
    clock.advance(hours=1)
    await due(service)
    found = await service.track_order(person, TrackOrderInput(order_id=order.order_id))
    assert found.order.status == "ACTION_REQUIRED"
    assert found.events[-1].reason == "price_changed"
```

Restore the price at the end of the test, because the database is shared. Add one test per remaining reason: `unavailable`, `allergen_blocked` (profile gains an allergy after booking), `restaurant_closed`, `address_changed`, `missed` (clock 31 minutes late). Add one that a cancelled booking is never placed.

- [x] **Step 2: Run.** Expected: fail on the new signature.
- [x] **Step 3: Rebuild the approved draft and check it** in `scheduling.py`.

```python
async def draft_of(tx, secrets, row) -> tuple[carts.Draft, Any]:
    """The booking as a cart draft, so one quote applies every rule again."""
    revision = (await tx.execute(text(
        "SELECT * FROM twiggy.order_revisions WHERE order_id = :o "
        "ORDER BY revision DESC LIMIT 1"), {"o": row.id})).one()
    items = (await tx.execute(text(
        "SELECT dish_id, quantity, unit_price_paise, membership_id FROM twiggy.order_items "
        "WHERE order_id = :o AND revision = :r ORDER BY line_no"),
        {"o": row.id, "r": revision.revision})).all()
    limits = Constraints.model_validate_json(secrets.unseal(revision.constraints))
    draft = carts.Draft(
        cart_id=row.cart_id,
        membership_id=items[0].membership_id,
        version=0,
        restaurant_id=row.restaurant_id,
        max_total_paise=revision.total_paise,  # Never more than was approved.
        diet=limits.diet,
        excluded=frozenset(limits.excluded_allergens or []),
        max_eta_minutes=limits.max_eta_minutes,
        lines={i.dish_id: i.quantity for i in items},
    )
    return draft, (revision, items)


async def mismatch(tx, secrets, row, now) -> str | None:
    """None when the booking can still be placed exactly as approved."""
    draft, (revision, items) = await draft_of(tx, secrets, row)
    if now > revision.dispatch_at + MISSED:
        return "missed"
    customer = await data.load_customer(tx, row.owner_id)
    address = customer.address
    approved = json.loads(secrets.unseal(revision.destination))
    if address is None or approved != _destination(secrets, address):
        return "address_changed"
    cart = (await carts.quote(tx, customer, draft, now)).cart
    prices = {i.dish_id: i.unit_price_paise for i in items}
    if any(line.unit_price_paise != prices[line.dish_id] for line in cart.items):
        return "price_changed"
    if cart.blockers:
        return cart.blockers[0].value.lower()
    if cart.total_paise != revision.total_paise:
        return "price_changed"
    return None
```

Move the destination dictionary built inside `checkout._facts` into `_destination(secrets, address)` and use it in both places. Use the reason strings the blockers really give, and adjust the tests to them.

- [x] **Step 4: Dispatch from the worker.** The worker role cannot read profiles or addresses, so each due booking runs in a gated `Role.CHECKOUT` transaction bound to its owner. In `advance_due_orders`, select `status` with the targets and branch:

```python
if status == OrderStatus.SCHEDULED:
    async with db.transaction(Role.CHECKOUT, owner_id) as tx:
        await gate(tx, owner_id)
        advanced += await scheduling.dispatch(tx, secrets, order_id, timeline, now)
    continue
```

```python
async def dispatch(tx, secrets, order_id, timeline, now) -> int:
    row = (await tx.execute(text(
        "SELECT * FROM twiggy.orders WHERE id = :o AND status = 'SCHEDULED' "
        "AND next_action_at <= :now"), {"o": order_id, "now": now})).first()
    if row is None:  # Cancelled, moved or already placed.
        return 0
    reason = await mismatch(tx, secrets, row, now)
    status = OrderStatus.ACTION_REQUIRED if reason else OrderStatus.PLACED
    placed = None if reason else now
    following = None if reason else now + timedelta(minutes=timeline.accepted)
    await orders.add_event(tx, row.id, status, now, reason)
    await tx.execute(text(
        "UPDATE twiggy.orders SET status = :s, placed_at = :p, next_action_at = :n, "
        "updated_at = :now WHERE id = :o"),
        {"s": status.value, "p": placed, "n": following, "now": now, "o": row.id})
    return 1
```

`add_event` gains `reason: str | None = None` and writes `reason_code`; `events_of` reads it. Wrap each order in `try/except` in the loop, so one bad booking does not stop the rest. Pass `app.state.secrets` through `jobs.run` in `main.py`.

- [x] **Step 5: Run** `uv run pytest -q`. Expected: all pass. This also proves the checkout role's grants. A permission error means a migration is needed: stop and report.

### Task 3: Change the time (dropped)

Dropped for the first release on 24 December 2026 (owner). Do not build it. A person who wants another time cancels the booking and books again. A booking in `ACTION_REQUIRED` can only be cancelled. The columns `target_order_id` and `expected_revision` stay unused.

### Task 4: Book from chat and voice

Rewritten on 24 December 2026. The first version noticed a later time with a word list (`intent.mentions_later`). That file no longer exists, and a word list misses every phrase outside it. The time is now one more field of the reading, and code carries it to the review. The model that converses never handles the time.

**Files:** modify `backend/app/genie/reading.py`, `backend/app/genie/controller.py`, `backend/tests/genie/test_reading.py`, `backend/tests/genie/test_chat.py`. `prompts.py` needs one sentence only.

**Consumes (Task 1):** `PreviewOrderInput.order_at`, `PreviewOrderResult.order_at`, `ReviewRequired.order_at`, `Order.scheduled_for`, `Order.status == "SCHEDULED"`, and the refusal reasons `order_time_out_of_range` and `scheduling_unavailable`.

**Produces**

```python
# reading.py
class Reading(Strict):
    ...
    timing: Literal["now", "later", "unclear"] | None = None
    order_at: AwareDatetime | None = None      # pydantic.AwareDatetime: an offset is required

async def read(ask: Ask, words: str, asked: str | None, now: datetime | None = None) -> Reading
def said_time(at: datetime) -> str             # "Friday 25 December, 8:00 pm", in Asia/Kolkata

# controller.py
def review_line(cart: Cart, order_at: datetime | None = None) -> str
Genie.order_at: OrderedDict[tuple[str, str], datetime]   # per conversation, like Genie.history
```

**Rules**

- `timing` is `later` when the person asks for the order at a later time and both the day and the hour are clear. Then `order_at` holds that moment. It is `unclear` when a later time is asked for but the day, the hour, or morning against evening is open ("kal 8 baje", "schedule it for 9", "later"). It is `now` when the person asks to order at once after a time was set ("order it now instead"). It is left out when the message says nothing about when.
- `later` without `order_at` counts as `unclear`. Code never guesses a time.
- On `unclear`, code asks, in fixed words, and the turn ends: `When should I place it? Tell me the day and the time, for example "tomorrow 8 pm".` The model is not called, as for an unlisted allergy.
- On `later`, the time is kept for the conversation in `Genie.order_at`. It is needed there because the dish is often named in a later message. A new time replaces it. `now` removes it. An approved order removes it.
- Every review of that conversation, from the model's `request_review` or from the card's refresh action, is previewed with the kept time. The tool `request_review` keeps its empty arguments.
- The time is said back twice by code before approval: in the "Noted" line and in the review line. A wrong reading ("kal" read as the wrong day, morning for evening) is seen there.
- A time the server refuses (`order_time_out_of_range`, `scheduling_unavailable`, `RESTAURANT_CLOSED` at that time) reaches the model as the tool error, as every refusal does, and the model tells the person.

- [x] **Step 1: Failing reader tests** in `tests/genie/test_reading.py`. The `Reader` double there records every call.

```python
from datetime import UTC, datetime, timedelta, timezone

from app.genie.reading import said_time

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 24, 13, 0, tzinfo=IST)  # A Thursday.


async def test_a_clear_later_time_is_read_with_the_current_time_given() -> None:
    reader = Reader({"wants_cart_change": True, "timing": "later",
                     "order_at": "2026-12-25T20:00:00+05:30"})
    reading = await read(reader, "kal raat 8 baje order karo", None, NOW)

    assert reading.timing == "later"
    assert reading.order_at == datetime(2026, 12, 25, 20, 0, tzinfo=IST)
    told = reader.asked[0]["messages"]
    assert [m["role"] for m in told] == ["system", "system", "user"]
    assert told[1]["content"] == "Now: Thursday 24 December 2026, 13:00, Asia/Kolkata (+05:30)."


async def test_later_without_a_time_is_unclear() -> None:
    reading = await read(Reader({"timing": "later"}), "order it later", None, NOW)
    assert reading.timing == "unclear" and reading.order_at is None


async def test_a_time_without_an_offset_does_not_fit() -> None:
    bad = {"timing": "later", "order_at": "2026-12-25T20:00:00"}
    with pytest.raises(LlmError):
        await read(Reader(bad, bad), "tomorrow 8 pm", None, NOW)


def test_the_time_is_said_in_india_time() -> None:
    assert said_time(datetime(2026, 12, 25, 14, 30, tzinfo=UTC)) == "Friday 25 December, 8:00 pm"


def test_the_noted_line_names_the_time() -> None:
    at = datetime(2026, 12, 25, 20, 0, tzinfo=IST)
    assert noted_line(Constraints(), None, at) == (
        "Noted: to be ordered on Friday 25 December, 8:00 pm."
    )
```

Change the two existing `noted_line` assertions only if the new third argument is not given a default; give it the default `None` and they stay as they are.

- [x] **Step 2: Run** `uv run pytest tests/genie/test_reading.py -q -p no:cacheprovider`. Expected: fail, `said_time` cannot be imported.

- [x] **Step 3: Implement in `reading.py`.**

```python
from datetime import datetime
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, ValidationError, model_validator

INDIA = ZoneInfo("Asia/Kolkata")


class Reading(Strict):
    ...
    timing: Literal["now", "later", "unclear"] | None = None
    order_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _a_later_order_needs_its_time(self) -> "Reading":
        if self.timing == "later" and self.order_at is None:
            self.timing = "unclear"
        if self.timing != "later":
            self.order_at = None
        return self


def said_time(at: datetime) -> str:
    local = at.astimezone(INDIA)
    hour, half = local.hour % 12 or 12, "am" if local.hour < 12 else "pm"
    return f"{local:%A} {local.day} {local:%B}, {hour}:{local:%M} {half}"
```

Add to `SYSTEM`, after the `portions` line:

```text
- timing: "later" when the person asks for the order to be placed at a later time and both
  the day and the hour are clear. "unclear" when they ask for a later time but the day, the
  hour, or morning against evening is not stated ("kal 8 baje", "schedule it for 9",
  "later"). "now" when they ask to order at once instead of at a time set before. Leave it
  out when the message says nothing about when. "In 30 minutes" as a delivery limit is
  max_eta_minutes, not timing.
- order_at: only with timing "later": that moment as ISO 8601 with the offset +05:30,
  worked out from the "Now" line. "kal" with "raat", "shaam", "subah" or a meal means
  tomorrow. Never guess a missing part.
```

Add both properties to `READ_TOOL`: `"timing": {"type": "string", "enum": ["now", "later", "unclear"]}` and `"order_at": {"type": "string"}`.

In `read`, take `now: datetime | None = None`. When it is given, put a second system message after `SYSTEM`:

```python
if now is not None:
    local = now.astimezone(INDIA)
    stamp = f"{local:%A} {local.day} {local:%B %Y}, {local:%H:%M}"
    messages.append({"role": "system", "content": f"Now: {stamp}, Asia/Kolkata (+05:30)."})
```

`noted_line(limits, budget, order_at=None)` appends `f"to be ordered on {said_time(order_at)}"` as its last part.

- [x] **Step 4: Run** the reader tests. Expected: pass.

- [x] **Step 5: Failing chat tests** in `tests/genie/test_chat.py`. The scripted model answers a reading with the `read=` argument of `c.send`. The app in these tests must have scheduling on: set `c.app.state.commerce.scheduling = True` first. Import `timedelta` and `timezone` from `datetime` and `said_time` from `app.genie.reading`, and define `IST = timezone(timedelta(hours=5, minutes=30))` at the top of the file.

```python
async def test_a_later_time_books_the_order_and_places_nothing_yet(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        at = c.app.state.commerce.clock() + timedelta(hours=1)
        c.llm.then(adds(dish.id), REVIEW)
        events = await c.send(
            "order this in an hour",
            read=ORDER | {"timing": "later", "order_at": at.astimezone(IST).isoformat()},
        )

        (prompt,) = payloads(events, "review_required")
        said = "".join(p["text"] for p in payloads(events, "text_delta"))
        assert prompt["order_at"] and said_time(at) in said and "to be placed on" in said

        done = await c.send("haan", display_ref=prompt["display_ref"], step="review")
        (order,) = payloads(done, "order_updated")
        assert order["order"]["status"] == "SCHEDULED"
        assert payloads(done, "text_delta")[-1]["text"] == (
            f"Your order is scheduled for {said_time(at)}. It will be placed then."
        )


async def test_an_unclear_time_is_asked_by_code_and_changes_nothing(chat):
    async with chat() as c:
        events = await c.send("kal 8 baje order karo", read=ORDER | {"timing": "unclear"})

        assert "When should I place it?" in payloads(events, "text_delta")[0]["text"]
        assert c.llm.seen == [] and (await c.cart())["cart_version"] == 1


async def test_the_time_is_kept_until_the_dish_is_named(chat, owner_engine):
    dish = await cheap(owner_engine)
    async with chat() as c:
        c.app.state.commerce.scheduling = True
        at = c.app.state.commerce.clock() + timedelta(hours=1)
        c.llm.then("Which dish?")
        await c.send(
            "order dinner in an hour",
            read=ORDER | {"timing": "later", "order_at": at.astimezone(IST).isoformat()},
        )
        c.llm.then(adds(dish.id), REVIEW)
        (prompt,) = payloads(await c.send("this one", read=ORDER), "review_required")
        assert prompt["order_at"]

        c.llm.then(REVIEW)
        (prompt,) = payloads(
            await c.send("order it now instead", read=ORDER | {"timing": "now"}),
            "review_required",
        )
        assert prompt["order_at"] is None
```

Add one more in the same shape: with scheduling off, the review tool result is the error with reason `scheduling_unavailable`, no review is shown and the cart keeps its dish.

- [x] **Step 6: Run.** Expected: fail, no `order_at` on the review.

- [x] **Step 7: Implement in `controller.py`.**

1. `Genie.__init__`: `self.order_at: OrderedDict[tuple[str, str], datetime] = OrderedDict()`, trimmed to `CONVERSATIONS` like `history`.
2. `_chat`: call `read(ask, self.words, asked, self.commerce.clock())`. After the unlisted-allergy check:

```python
if self.reading.timing == "unclear":
    await self._say(
        'When should I place it? Tell me the day and the time, for example "tomorrow 8 pm".'
    )
    return
if self.reading.timing == "later" and self.reading.order_at:
    self.genie.order_at[key] = self.reading.order_at
elif self.reading.timing == "now":
    self.genie.order_at.pop(key, None)
```

   Pass the kept time to `noted_line` only in the turn that stated it.
3. `_review`: `PreviewOrderInput(cart_id=cart_id, order_at=self._order_at(), idempotency_key=self._key())`, where `_order_at()` returns `self.genie.order_at.get(key)` for this actor and conversation. Put `preview["order_at"]` into the `shown` dictionary, so the second approval above ₹2,000 shows the same time. The `ReviewAction` path calls the same `_review`, so a refresh from the card keeps the time.
4. `_offer`: set `order_at` on `ReviewRequired` from `shown`.
5. `review_line(cart, order_at=None)`: with a time, the middle of the sentence becomes `total ₹456, to be placed on Friday 25 December, 8:00 pm.` Pass `review.order_at` where the line is said.
6. `_approve`: when the placed order has status `SCHEDULED`, say `Your order is scheduled for {said_time(order.scheduled_for)}. It will be placed then.` in place of "Your simulated order is placed." and remove the kept time of this conversation.

In `prompts.py` add one sentence to `SYSTEM`: "If the person asks for a later time, the app sets it on the review itself. Never state or change the time yourself." Bump `PROMPT_REVISION` to `genie-10`.

- [x] **Step 8: Run** all backend commands: the six test folders, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`. Regenerate `openapi.json` and the web types if `ReviewRequired` changed in this task.

- [x] **Step 9: Try the reader with the real model.** Needs the owner's word, because it spends provider credit (about 20 calls). Read these phrases with `read(...)` and a fixed `now`, and record right and wrong in `PROGRESS.md`: "order it tomorrow at 8 pm", "kal raat 8 baje order karo", "parso lunch mangwa do", "schedule it for 9", "30 minute baad order karna", "कल रात 8 बजे ऑर्डर करना", "aaj shaam 7:30 baje", "order it now", "lunch in 30 minutes", "30 minute mein chahiye", "kal wala order phir se mangwao", "order it now instead". Expected: the first, second, sixth and seventh give `later` with the right moment; "parso lunch" and "schedule it for 9" give `unclear`; "30 minute baad" gives `later`, 30 minutes after `now`; the others give no `timing`, except the last, which gives `now`. Change the two `SYSTEM` lines until they do, then run the 40-case eval once: it must stay at 37/40 with no violation.

### Task 5: Booked review and Orders screen

The time picker is dropped for the first release (owner, 24 December 2026). A time is set by chat, by voice or through MCP. The `review` and `refresh_review` actions do not change.

**Files:** modify `ReviewCard.tsx`, `Orders.tsx`; tests `frontend/tests/review.test.ts`, `orders.test.ts`.

- [x] **Step 1: Failing tests:** a review with `order_at` shows "Will be ordered <time>" and the button reads "Schedule order · ₹…"; a review without it is unchanged; Orders shows a `SCHEDULED` order with its time and Cancel; `ACTION_REQUIRED` shows the reason in plain words and Cancel, and nothing else.
- [x] **Step 2: Card.** Show the time in `Asia/Kolkata` whatever the device zone is. No input.
- [x] **Step 3: Orders.** Reasons: price changed, dish unavailable, allergy conflict, restaurant closed, address changed, time missed. Under an `ACTION_REQUIRED` order write: "Not placed. Cancel it and order again."
- [x] **Step 4: Run** all frontend commands.

### Task 6: Documents and release

- [ ] The 40 eval cases come from `twiggy_genie_v1/intents.json`, which is read-only, so no case is added there. Booking is covered by the chat tests of Task 4 and the phrase trial in its Step 9.
- [ ] Update `prd.md` (four changes above, and that changing a booking and the picker are not built), `README.md`, `.env.example`, `PROGRESS.md`.
- [ ] Review the diff. Open the PR on the owner's words.
- [ ] Set `ENABLE_MEAL_SCHEDULING=true` on Render on the owner's words. No migration.
- [ ] Live check, at an hour when restaurants in the test city are open (they were closed at 23:30 India time): book 2 minutes ahead in chat, see it place itself; book and cancel; book through external MCP.

**Rollback:** set the flag to `false`. Existing bookings still place or can be cancelled.

## Limits

- A booking cannot be changed, neither its time nor its dishes. Cancel and book again.
- There is no time picker. The time is set by chat, voice or MCP.
- The time kept for a conversation lives in memory, like the chat history. After a restart the person states it again; a review already shown keeps its time.
- The time is read by the model. A wrong reading is caught by the two lines code writes before approval, not by code itself.
- No reminder or notification.
- If the cron job or the server is down for more than 30 minutes, the booking asks for action instead of placing late.

## Coverage check

| Decision | Task |
| --- | --- |
| Order placed at the chosen time | 1, 2 |
| One time, 7 days | 1 |
| Failed check shows "Action required" | 2, 5 |
| Cancel | 1, 5 |
| Change time | Dropped |
| Chat, voice, MCP | 4, 1 |
| Picker | Dropped |
