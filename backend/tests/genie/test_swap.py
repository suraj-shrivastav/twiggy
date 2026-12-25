"""A swap is one cart write done by code, and "less spicy" is held to a milder dish."""

import json

import pytest

from app.genie.reading import READ_TOOL, SYSTEM, Reading
from app.genie.replies import say
from tests.genie.support import ORDER, chatting, payloads, told
from tests.genie.test_memory_chat import said
from tests.support.commerce import open_dishes

pytestmark = pytest.mark.usefixtures("seeded")

SHOP = "R089"  # Spice Express 89 in Pune: dishes at every spice level from 0 to 4.
MENU = [("get_menu", {"restaurant_id": SHOP, "limit": 50})]
SWAPS = ("dish", "milder", "spicier")
SWAP = ORDER | {"swap": "dish"}
LESS = ORDER | {"swap": "milder"}
MORE = ORDER | {"swap": "spicier"}


@pytest.fixture
def chat(database_urls, owner_engine):
    return lambda **options: chatting(database_urls[1], owner_engine, **options)


@pytest.fixture
async def at(owner_engine):
    """Dishes of the one restaurant by spice level, two for each level where it has two."""
    dishes = await open_dishes(owner_engine, where="d.restaurant_id = :shop", limit=50, shop=SHOP)
    by: dict[int, list] = {}
    for dish in dishes:
        by.setdefault(dish.spice_level, []).append(dish)
    return by


def change(*lines):
    return [("change_cart", {"changes": list(lines)})]


def sets(dish, quantity):
    return {"dish_id": dish.id, "action": "set", "quantity": quantity}


def swaps(old, new):
    return {"dish_id": old.id, "action": "swap", "with_dish_id": new.id}


async def filled(c, *lines):
    """Put the lines in the cart through the chat, so the conversation knows the menu."""
    c.llm.then(MENU, change(*lines), "Added.")
    await c.send("add these", read=ORDER)
    return await c.cart()


def quantities(cart):
    return {i["dish_id"]: i["quantity"] for i in cart["items"]}


async def refused(c, words, read, *steps):
    """Send one message whose tool calls are all refused. Returns the refusal codes."""
    before = await c.cart()
    c.llm.then(*steps, "Sorry.")
    events = await c.send(words, read=read)
    assert payloads(events, "cart_updated") == [] and await c.cart() == before
    return [r["error"]["code"] for r in told(c.llm.seen[-1]) if "error" in r]


async def test_a_swap_replaces_the_line_in_one_write_and_keeps_its_quantity(chat, at):
    hot, mild, rice = at[4][0], at[1][0], at[0][0]
    async with chat() as c:
        before = await filled(c, sets(hot, 2), sets(rice, 1))
        c.llm.then(change(swaps(hot, mild)), "Swapped.")
        events = await c.send("swap the paneer for the dal", read=SWAP)

        (updated,) = payloads(events, "cart_updated")
        assert quantities(updated["cart"]) == {mild.id: 2, rice.id: 1}
        assert updated["cart"]["cart_version"] == before["cart_version"] + 1

        # With no word about spice, a swap to a spicier dish is a plain swap.
        c.llm.then(change(swaps(mild, hot)), "Swapped back.")
        await c.send("swap the dal for the paneer again", read=SWAP)
        assert quantities(await c.cart()) == {hot.id: 2, rice.id: 1}

        # A swap for a dish that is already a line adds the quantity to that line.
        c.llm.then(change(swaps(hot, rice)), "Three rice.")
        await c.send("swap the paneer for more rice", read=SWAP)
        assert quantities(await c.cart()) == {rice.id: 3}


async def test_a_swap_needs_a_line_of_the_cart_and_a_dish_the_database_returned(chat, at):
    hot, mild = at[4][0], at[1][0]
    async with chat() as c:
        await filled(c, sets(hot, 2))

        assert await refused(
            c,
            "swap the dal for the paneer",
            SWAP,
            change(swaps(mild, hot)),
            change({"dish_id": hot.id, "action": "swap", "with_dish_id": "D9999"}),
            change({"dish_id": hot.id, "action": "swap"}),
        ) == ["NOT_IN_CART", "UNKNOWN_DISH", "INVALID_ARGUMENT"]


async def test_a_swap_for_a_dish_of_another_restaurant_offers_that_restaurant(
    chat, at, owner_engine
):
    hot, rice = at[4][0], at[0][0]
    (far,) = await open_dishes(owner_engine, where="d.restaurant_id <> :shop", limit=1, shop=SHOP)
    async with chat() as c:
        await filled(c, sets(hot, 2), sets(rice, 1))
        c.llm.then(
            [("get_menu", {"restaurant_id": far.restaurant_id, "limit": 50})],
            change(swaps(hot, far)),
            "That is from another restaurant.",
        )
        events = await c.send("swap the paneer for that one", read=SWAP)

        assert told(c.llm.seen[-1])[-1]["error"]["code"] == "CART_RESTAURANT_CONFLICT"
        (offer,) = payloads(events, "replacement_required")
        assert offer["restaurant_id"] == far.restaurant_id
        assert quantities(await c.cart()) == {hot.id: 2, rice.id: 1}


async def test_asked_for_a_milder_swap_nothing_but_a_swap_is_accepted(chat, at):
    hot, mild, rice = at[4][0], at[1][0], at[0][0]
    async with chat() as c:
        await filled(c, sets(hot, 2), sets(rice, 1))

        assert await refused(
            c,
            "swap the paneer for something less spicy",
            LESS,
            change({"dish_id": hot.id, "action": "remove"}),
            change(sets(mild, 2)),
            change({"dish_id": hot.id, "action": "remove"}, sets(mild, 2)),
        ) == ["USE_SWAP", "USE_SWAP", "USE_SWAP"]


@pytest.mark.parametrize("read, start, worse, better", [(LESS, 3, 4, 2), (MORE, 2, 1, 3)])
async def test_a_swap_by_spice_is_held_to_the_direction_asked(chat, at, read, start, worse, better):
    line, same, wrong, right = at[start][0], at[start][1], at[worse][0], at[better][0]
    code = "NOT_MILDER" if read is LESS else "NOT_SPICIER"
    async with chat() as c:
        before = await filled(c, sets(line, 3))

        assert await refused(
            c, "swap it", read, change(swaps(line, wrong)), change(swaps(line, same))
        ) == [code, code]

        c.llm.then(change(swaps(line, right)), "Swapped.")
        events = await c.send("swap it", read=read)

        (updated,) = payloads(events, "cart_updated")
        assert quantities(updated["cart"]) == {right.id: 3}
        assert updated["cart"]["cart_version"] == before["cart_version"] + 1


async def test_the_model_is_told_the_spice_level_of_each_cart_line(chat, at):
    hot, rice = at[4][0], at[0][0]
    async with chat() as c:
        await filled(c, sets(hot, 2), sets(rice, 1))
        c.llm.then("Which one?")
        events = await c.send("swap the paneer for something less spicy", read=LESS)

        assert payloads(events, "tool_started") == []  # The app's own look at the menu.
        state = json.loads(c.llm.seen[-1][1]["content"].removeprefix("Current state: "))
        assert state["cart_spice_levels"] == {hot.id: 4, rice.id: 0}

        c.llm.then("Hello.")
        await c.send("hi")
        assert "cart_spice_levels" not in c.llm.seen[-1][1]["content"]


async def test_nothing_is_milder_than_a_cart_at_the_lowest_level(chat, at):
    dal, rice = at[0][0], at[0][1]
    async with chat() as c:
        before = await filled(c, sets(dal, 1), sets(rice, 2))
        calls = len(c.llm.seen)
        events = await c.send("swap the dal for something less spicy", read=LESS)

        assert said(events) == say("nothing_milder")
        assert len(c.llm.seen) == calls and await c.cart() == before

        events = await c.send("kuch kam teekha kar do", read=LESS | {"language": "hinglish"})
        assert said(events) == say("nothing_milder", "hinglish")


async def test_nothing_is_spicier_than_a_cart_at_the_highest_level(chat, owner_engine):
    (fiery,) = await open_dishes(owner_engine, where="d.spice_level = 5", limit=1)
    async with chat() as c:
        c.llm.then(
            [("get_menu", {"restaurant_id": fiery.restaurant_id, "limit": 50})],
            change(sets(fiery, 1)),
            "Added.",
        )
        await c.send("add this", read=ORDER)
        events = await c.send("swap it for something spicier", read=MORE)

        assert said(events) == say("nothing_spicier")
        assert quantities(await c.cart()) == {fiery.id: 1}


async def test_in_a_mixed_cart_the_line_at_the_lowest_level_cannot_get_milder(chat, at):
    hot, dal, rice = at[4][0], at[0][0], at[0][1]
    async with chat() as c:
        await filled(c, sets(hot, 1), sets(dal, 1))
        c.llm.then(change(swaps(dal, rice)), "Nothing is milder than the dal.")
        events = await c.send("swap the dal for something less spicy", read=LESS)

        (refusal,) = [r["error"] for r in told(c.llm.seen[-1]) if "error" in r]
        assert refusal["code"] == "NOT_MILDER" and "nothing is milder" in refusal["message"]
        assert payloads(events, "cart_updated") == []
        assert quantities(await c.cart()) == {hot.id: 1, dal.id: 1}


async def test_asking_for_a_new_dish_that_is_less_spicy_never_replaces_a_line(chat, at):
    hot, mild = at[4][0], at[1][0]
    async with chat() as c:
        await filled(c, sets(hot, 2))

        # The person did not ask to replace anything, so a swap is refused before any write.
        assert await refused(c, "add something less spicy", ORDER, change(swaps(hot, mild))) == [
            "NOT_REQUESTED"
        ]

        c.llm.then(change({"dish_id": mild.id, "action": "add", "quantity": 1}), "Added.")
        await c.send("add something less spicy", read=ORDER)
        assert quantities(await c.cart()) == {hot.id: 2, mild.id: 1}

        # A plain add of any dish is accepted as before, also of a spicier one.
        c.llm.then(change({"dish_id": at[3][0].id, "action": "add", "quantity": 1}), "Added.")
        await c.send("add that one too", read=ORDER)
        assert quantities(await c.cart()) == {hot.id: 2, mild.id: 1, at[3][0].id: 1}


def test_the_reader_reports_a_swap_only_for_a_dish_already_in_the_order():
    lines = SYSTEM.replace("\n  ", " ").split("\n- ")
    (line,) = [text for text in lines if text.startswith("swap:")]
    told_to_set, told_to_leave = line.split("Leave it out")

    assert '"swap the paneer for something less spicy"' in told_to_set
    assert '"swap the paneer for dal makhani"' in told_to_set
    assert '"add something less spicy"' in told_to_leave
    assert [Reading.model_validate({"swap": kind}).swap for kind in SWAPS] == list(SWAPS)
    assert Reading().swap is None
    assert READ_TOOL["function"]["parameters"]["properties"]["swap"]["enum"] == list(SWAPS)
    with pytest.raises(ValueError):
        Reading.model_validate({"swap": "less"})
