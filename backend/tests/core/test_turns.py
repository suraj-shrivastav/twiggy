"""Durable chat turns and approval prompts (master plan C2, C02/C03)."""

import asyncio
import uuid
from contextlib import contextmanager

import pytest
from sqlalchemy import event

from app.core.chat_contracts import TurnRequest
from app.core.contracts import (
    AddToCartInput,
    CancelOrderInput,
    ErrorCode,
    PlaceOrderInput,
    PreviewOrderInput,
    UpdateCartInput,
    ViewCartInput,
)
from app.core.crypto import Secrets
from app.core.errors import DomainError
from app.core.tokens import issue_delegated, resolve_bearer
from app.core.turns import TurnStore
from tests.support.app import settings_for
from tests.support.commerce import Clock, commerce, customer, open_dishes, rows, signed_in

SECRETS = Secrets.from_settings(settings_for("postgresql+asyncpg://unused@localhost/unused"))


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(db, clock):
    return TurnStore(db, SECRETS, clock)


@pytest.fixture
async def me(db, owner_engine):
    return await signed_in(owner_engine, await customer(db))


def says(text="find me a dosa", conversation=None, turn=None):
    return TurnRequest(turn_id=turn or uuid.uuid4(), conversation_id=conversation, text=text)


async def refused(code, awaitable):
    with pytest.raises(DomainError) as error:
        await awaitable
    assert error.value.code == code


def preview(key):
    return PreviewOrderInput(idempotency_key=key)


async def chat_token(db, web):
    """The principal Genie's MCP client acts as during a turn of this web session."""
    return await resolve_bearer(db, SECRETS, await issue_delegated(db, SECRETS, web, 600))


async def expire_lease(owner_engine, turn_id):
    async with owner_engine.begin() as connection:
        from sqlalchemy import text

        await connection.execute(
            text("UPDATE twiggy.chat_turns SET lease_until = now() WHERE turn_id = :t"),
            {"t": turn_id},
        )


async def test_a_repeated_turn_returns_the_stored_outcome_and_never_runs_again(store, me):
    request = says()
    first = await store.claim(me, request, "trace")
    assert first.fresh and first.state == "pending"
    again = await store.claim(me, request, "trace")
    assert not again.fresh and again.state == "pending"

    await store.finish(me, first, "completed", {"text": "here"}, last_seq=3)
    done = await store.claim(me, request, "trace")
    assert (done.fresh, done.state, done.result, done.last_seq) == (
        False,
        "completed",
        {"text": "here"},
        3,
    )
    assert done.conversation_id == first.conversation_id


@contextmanager
def reads_of_turns(db):
    """The SELECT statements that read the turn table while the block runs."""
    seen = []

    def sent(_conn, _cursor, statement, *_rest) -> None:
        if statement.startswith("SELECT") and "twiggy.chat_turns" in statement:
            seen.append(statement)

    engine = db.engine.sync_engine
    event.listen(engine, "before_cursor_execute", sent)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", sent)


async def test_admitting_a_turn_reads_the_turns_once(db, store, me):
    request = says()
    with reads_of_turns(db) as fresh:
        turn = await store.claim(me, request, "trace")
    with reads_of_turns(db) as repeated:
        await store.claim(me, request, "trace")
    with reads_of_turns(db) as asked:
        await store.status(me, turn.turn_id)
    assert (len(fresh), len(repeated), len(asked)) == (1, 1, 1)


async def test_a_repeated_turn_whose_lease_lapsed_is_returned_as_failed(store, me, owner_engine):
    request = says()
    await store.claim(me, request, "trace")
    await expire_lease(owner_engine, request.turn_id)
    again = await store.claim(me, request, "trace")
    assert (again.fresh, again.state) == (False, "failed")


async def test_a_finished_turn_is_returned_while_another_runs(store, me):
    first = says()
    done = await store.claim(me, first, "trace")
    await store.finish(me, done, "completed", {"text": "here"}, last_seq=1)
    await store.claim(me, says("two", conversation=done.conversation_id), "trace")
    again = await store.claim(me, first, "trace")
    assert (again.fresh, again.state) == (False, "completed")
    await refused(ErrorCode.CART_CONFLICT, store.claim(me, says("three"), "trace"))


async def test_the_same_turn_id_with_other_input_conflicts(store, me):
    request = says()
    await store.claim(me, request, "trace")
    await refused(
        ErrorCode.IDEMPOTENCY_CONFLICT,
        store.claim(me, says("cancel it", turn=request.turn_id), "trace"),
    )


async def test_only_one_turn_runs_at_a_time(store, me):
    results = await asyncio.gather(
        store.claim(me, says("one"), "a"), store.claim(me, says("two"), "b"), return_exceptions=True
    )
    assert sum(isinstance(r, DomainError) for r in results) == 1
    assert next(r for r in results if isinstance(r, DomainError)).code == ErrorCode.CART_CONFLICT


async def test_an_expired_lease_fails_the_turn_and_fences_the_old_worker(store, me, owner_engine):
    old = await store.claim(me, says("one"), "trace")
    await expire_lease(owner_engine, old.turn_id)

    new = await store.claim(me, says("two", conversation=old.conversation_id), "trace")

    assert new.fresh
    assert (await store.status(me, old.turn_id)).state == "failed"
    await refused(ErrorCode.CART_CONFLICT, store.record(me, old, preview("late")))
    await refused(ErrorCode.CART_CONFLICT, store.finish(me, old, "completed", {}, last_seq=1))


async def test_planned_writes_are_kept_sealed_before_dispatch(store, me, owner_engine):
    turn = await store.claim(me, says(), "trace")
    await store.record(me, turn, preview("k-1"))
    await store.record(me, turn, CancelOrderInput(order_id="o-1", idempotency_key="k-2"))

    recorded = (await store.status(me, turn.turn_id)).operations
    assert [o["operation"] for o in recorded] == ["preview_order", "cancel_order"]
    stored = await rows(
        owner_engine,
        "SELECT operation_refs FROM twiggy.chat_turns WHERE turn_id = :t",
        t=turn.turn_id,
    )
    assert b"preview_order" not in stored[0].operation_refs


async def test_a_write_without_a_retry_key_cannot_be_planned(store, me):
    turn = await store.claim(me, says(), "trace")
    await refused(ErrorCode.INVALID_ARGUMENT, store.record(me, turn, PreviewOrderInput()))


async def test_turns_are_private_and_need_a_browser_session(db, store, me, owner_engine):
    turn = await store.claim(me, says(), "trace")
    other = await signed_in(owner_engine, await customer(db))

    await refused(ErrorCode.NOT_FOUND, store.status(other, turn.turn_id))
    await refused(
        ErrorCode.NOT_FOUND,
        store.claim(other, says(conversation=turn.conversation_id), "trace"),
    )
    await refused(ErrorCode.UNAUTHENTICATED, store.claim(await customer(db), says(), "trace"))


async def previewed(db, owner_engine, me):
    shop = commerce(db, Clock())
    dish = (await open_dishes(owner_engine))[0]
    await shop.add_to_cart(me, AddToCartInput(dish_id=dish.id, quantity=1), surface="web")
    return (await shop.preview_order(me, PreviewOrderInput(), surface="web")).confirmation_id


@pytest.fixture
async def offered(db, owner_engine, store, me):
    """A finished turn that showed one review prompt."""
    confirmation = await previewed(db, owner_engine, me)
    turn = await store.claim(me, says("review my order"), "trace")
    prompt = await store.offer(me, turn, confirmation, "review", {"confirmation_id": confirmation})
    await store.finish(me, turn, "completed", {}, last_seq=1)
    return turn.conversation_id, prompt.display_ref, confirmation


async def test_one_later_turn_answers_the_exact_visible_prompt(store, me, offered):
    conversation, ref, confirmation = offered
    turn = await store.claim(me, says("yes", conversation), "trace")

    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, ref, "high_value"))
    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, "ap_guess", "review"))
    assert await store.answer(me, turn, ref, "review") == {"confirmation_id": confirmation}
    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, ref, "review"))


async def test_the_turn_that_showed_a_prompt_cannot_approve_it(db, owner_engine, store, me):
    confirmation = await previewed(db, owner_engine, me)
    turn = await store.claim(me, says("order it"), "trace")
    prompt = await store.offer(me, turn, confirmation, "review", {})

    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, prompt.display_ref, "review"))


async def test_an_expired_prompt_cannot_be_answered(store, me, offered, clock):
    conversation, ref, _ = offered
    clock.advance(minutes=6)
    turn = await store.claim(me, says("yes", conversation), "trace")

    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, ref, "review"))


async def test_a_retired_prompt_cannot_be_answered(store, me, offered):
    conversation, ref, _ = offered
    await store.retire(me, conversation)
    turn = await store.claim(me, says("yes", conversation), "trace")

    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, ref, "review"))


async def test_credentials_are_erased_once_a_prompt_is_over(store, me, offered, owner_engine):
    conversation, ref, _ = offered
    turn = await store.claim(me, says("no", conversation), "trace")
    await store.answer(me, turn, ref, "review")
    await store.finish(me, turn, "failed", None, last_seq=1)

    prompts = await rows(
        owner_engine,
        "SELECT state, credential_bundle FROM twiggy.approval_prompts WHERE conversation_id = :c",
        c=conversation,
    )
    assert [(p.state, p.credential_bundle) for p in prompts] == [("retired", None)]


async def test_a_completed_turn_marks_its_prompt_answered(store, me, offered, owner_engine):
    conversation, ref, _ = offered
    turn = await store.claim(me, says("yes", conversation), "trace")
    await store.answer(me, turn, ref, "review")
    await store.finish(me, turn, "completed", {}, last_seq=1)

    prompts = await rows(
        owner_engine,
        "SELECT state, credential_bundle FROM twiggy.approval_prompts WHERE conversation_id = :c",
        c=conversation,
    )
    assert [(p.state, p.credential_bundle) for p in prompts] == [("answered", None)]


@pytest.fixture
async def genie(db, me):
    return await chat_token(db, me)


@pytest.fixture
def shop(db, clock):
    return commerce(db, clock)


async def one_dish(owner_engine, key="k-add", quantity=1):
    dish = (await open_dishes(owner_engine))[0]
    return AddToCartInput(dish_id=dish.id, quantity=quantity, idempotency_key=key)


async def quantities(shop, me):
    return [line.quantity for line in (await shop.view_cart(me, ViewCartInput())).items]


@pytest.mark.parametrize(
    "operation, write",
    [
        ("add_to_cart", AddToCartInput(dish_id="d", quantity=1, idempotency_key="k")),
        ("update_cart", UpdateCartInput(items=[], expected_cart_version=1, idempotency_key="k")),
        ("preview_order", PreviewOrderInput(idempotency_key="k")),
        ("place_order", PlaceOrderInput(confirmation_id="c", idempotency_key="k")),
        ("cancel_order", CancelOrderInput(order_id="o", idempotency_key="k")),
    ],
)
async def test_a_chat_token_cannot_write_what_no_turn_planned(
    store, me, genie, shop, operation, write
):
    await refused(ErrorCode.CART_CONFLICT, getattr(shop, operation)(genie, write))
    await store.claim(me, says(), "trace")
    await refused(ErrorCode.CART_CONFLICT, getattr(shop, operation)(genie, write))


async def test_a_chat_token_writes_exactly_what_the_turn_planned(
    store, me, genie, shop, owner_engine
):
    turn = await store.claim(me, says("add one"), "trace")
    write = await one_dish(owner_engine)
    await store.record(me, turn, write)

    for changed in ({"quantity": 2}, {"idempotency_key": "other"}, {"idempotency_key": None}):
        await refused(
            ErrorCode.CART_CONFLICT, shop.add_to_cart(genie, write.model_copy(update=changed))
        )
    cart = await shop.add_to_cart(genie, write)
    assert await shop.add_to_cart(genie, write) == cart
    assert await quantities(shop, me) == [1]


async def test_a_plan_belongs_to_the_session_that_recorded_it(db, store, me, shop, owner_engine):
    turn = await store.claim(me, says("add one"), "trace")
    write = await one_dish(owner_engine)
    await store.record(me, turn, write)
    elsewhere = await chat_token(db, await signed_in(owner_engine, me))

    await refused(ErrorCode.CART_CONFLICT, shop.add_to_cart(elsewhere, write))


async def test_a_late_write_is_refused_once_the_lease_has_lapsed(
    store, me, genie, shop, owner_engine
):
    turn = await store.claim(me, says("add one"), "trace")
    write = await one_dish(owner_engine)
    await store.record(me, turn, write)
    await expire_lease(owner_engine, turn.turn_id)

    await refused(ErrorCode.CART_CONFLICT, shop.add_to_cart(genie, write))
    assert (await store.status(me, turn.turn_id)).state == "failed"
    await refused(ErrorCode.CART_CONFLICT, shop.add_to_cart(genie, write))
    assert await quantities(shop, me) == []


async def test_an_expired_turn_whose_write_landed_is_not_reported_as_failed(
    store, me, genie, shop, owner_engine
):
    turn = await store.claim(me, says("add one"), "trace")
    write = await one_dish(owner_engine)
    await store.record(me, turn, write)
    await store.record(me, turn, preview("k-never-sent"))
    await shop.add_to_cart(genie, write)
    await expire_lease(owner_engine, turn.turn_id)

    found = await store.status(me, turn.turn_id)

    assert found.state == "completed"
    assert found.result == {"recovered": True, "committed": ["add_to_cart"]}


async def test_an_order_placed_by_an_expired_turn_is_recovered(
    store, me, genie, shop, owner_engine, offered
):
    conversation, ref, _ = offered
    turn = await store.claim(me, says("yes", conversation), "trace")
    credentials = await store.answer(me, turn, ref, "review")
    write = PlaceOrderInput(**credentials, idempotency_key="k-place")
    await store.record(me, turn, write)
    assert (await shop.place_order(genie, write)).outcome == "PLACED"
    await expire_lease(owner_engine, turn.turn_id)

    found = await store.status(me, turn.turn_id)

    assert (found.state, found.result["committed"]) == ("completed", ["place_order"])
    prompts = await rows(
        owner_engine,
        "SELECT state, credential_bundle FROM twiggy.approval_prompts WHERE conversation_id = :c",
        c=conversation,
    )
    assert [(p.state, p.credential_bundle) for p in prompts] == [("answered", None)]


async def test_admission_retires_old_prompts_and_issues_the_bearer_once(db, store, me, offered):
    conversation, ref, _ = offered
    request = says("something else", conversation)
    turn = await store.claim(me, request, "trace", retire=True, token_ttl=600)
    assert turn.token
    bearer = await resolve_bearer(db, SECRETS, turn.token)
    assert (bearer.actor_id, bearer.kind, bearer.session_id) == (
        me.actor_id,
        "delegated",
        me.session_id,
    )
    await refused(ErrorCode.STALE_PREVIEW, store.answer(me, turn, ref, "review"))
    again = await store.claim(me, request, "trace", retire=True, token_ttl=600)
    assert not again.fresh and again.token is None


async def test_a_repeated_turn_does_not_retire_a_newer_prompt(store, me, offered):
    conversation, ref, _ = offered
    old = says("review my order", conversation)
    await store.finish(me, await store.claim(me, old, "trace"), "completed", None, 1)
    await store.claim(me, old, "trace", retire=True, token_ttl=600)
    turn = await store.claim(me, says("yes", conversation), "trace")
    assert await store.answer(me, turn, ref, "review")
