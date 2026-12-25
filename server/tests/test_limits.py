from datetime import date

import pytest

from server.limits import BUSY, USED_UP, Limits, Refused

MONDAY, TUESDAY = date(2026, 12, 28), date(2026, 12, 29)


async def refused(limits: Limits) -> str:
    with pytest.raises(Refused) as error:
        async with limits.chat(300):
            pass
    return str(error.value)


async def test_no_limit_unless_one_is_set():
    async with Limits().chat(600) as seconds:
        assert seconds == 600


async def test_chats_running_together_share_the_day():
    limits = Limits(daily_seconds=500)
    async with limits.chat(300) as first, limits.chat(300) as second:
        assert (first, second) == (300, 200)
        assert await refused(limits) == USED_UP


async def test_unused_time_is_given_back():
    limits = Limits(daily_seconds=300)
    async with limits.chat(300):
        pass
    async with limits.chat(300) as seconds:
        assert seconds >= 298


async def test_a_place_is_free_again_when_a_chat_ends():
    limits = Limits(max_chats=1)
    with pytest.raises(ZeroDivisionError):  # Also when it ends badly.
        async with limits.chat(300):
            assert await refused(limits) == BUSY
            1 / 0
    async with limits.chat(300) as seconds:
        assert seconds == 300


async def test_being_refused_for_time_does_not_keep_a_place():
    limits = Limits(daily_seconds=60, max_chats=1)
    assert await refused(limits) == USED_UP
    assert await refused(limits) == USED_UP


async def test_a_restart_keeps_the_total_and_a_new_day_clears_it(tmp_path):
    file = tmp_path / "usage.json"
    async with Limits(300, file, today=lambda: MONDAY).chat(300):
        # The server stops here, in the middle of a chat, and a new one starts.
        assert await refused(Limits(300, file, today=lambda: MONDAY)) == USED_UP
        async with Limits(300, file, today=lambda: TUESDAY).chat(300) as seconds:
            assert seconds == 300


async def test_a_running_server_starts_each_day_fresh():
    day = MONDAY
    limits = Limits(300, today=lambda: day)
    async with limits.chat(300):
        day = TUESDAY
        async with limits.chat(300) as seconds:
            assert seconds == 300
