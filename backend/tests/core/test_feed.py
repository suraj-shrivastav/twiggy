"""The feed tells a person's open pages which of their orders changed."""

import uuid

from app.core.feed import Feed


async def test_a_subscriber_gets_the_ids_of_its_own_actor_and_none_of_another():
    feed, me, other = Feed(), uuid.uuid4(), uuid.uuid4()
    with feed.subscribe(me) as mine, feed.subscribe(me) as second, feed.subscribe(other) as theirs:
        feed.publish(me, "o1")
        feed.publish(other, "o2")
        feed.publish(me, "o3")

        assert [mine.get_nowait(), mine.get_nowait()] == ["o1", "o3"] and mine.empty()
        assert [second.get_nowait(), second.get_nowait()] == ["o1", "o3"]  # Two open pages.
        assert theirs.get_nowait() == "o2" and theirs.empty()


async def test_a_subscriber_that_goes_away_is_dropped():
    feed, me = Feed(), uuid.uuid4()
    with feed.subscribe(me):
        assert feed.listening(me) == 1
    assert feed.listening(me) == 0
    feed.publish(me, "o1")  # Nobody listens: nothing is kept.
    with feed.subscribe(me) as later:
        assert later.empty()
