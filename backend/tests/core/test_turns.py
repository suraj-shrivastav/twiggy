"""Durable chat turns and approval prompts (master plan C2, C02/C03)."""

import asyncio
import uuid

import pytest

from app.core.chat_contracts import TurnRequest
from app.core.contracts import AddToCartInput, ErrorCode, PreviewOrderInput
from app.core.crypto import Secrets
from app.core.errors import DomainError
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
    await refused(ErrorCode.CART_CONFLICT, store.record(me, old, {"key": "late"}))
    await refused(ErrorCode.CART_CONFLICT, store.finish(me, old, "completed", {}, last_seq=1))


async def test_planned_writes_are_kept_sealed_before_dispatch(store, me, owner_engine):
    turn = await store.claim(me, says(), "trace")
    await store.record(me, turn, {"operation": "add_to_cart", "key": "k-1"})
    await store.record(me, turn, {"operation": "preview_order", "key": "k-2"})

    assert [o["key"] for o in (await store.status(me, turn.turn_id)).operations] == ["k-1", "k-2"]
    stored = await rows(
        owner_engine,
        "SELECT operation_refs FROM twiggy.chat_turns WHERE turn_id = :t",
        t=turn.turn_id,
    )
    assert b"add_to_cart" not in stored[0].operation_refs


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
