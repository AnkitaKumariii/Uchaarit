from datetime import date

from server.limits import DailyLimit

MONDAY, TUESDAY = date(2026, 12, 28), date(2026, 12, 29)


async def test_no_limit_unless_one_is_set():
    async with DailyLimit().chat(600) as seconds:
        assert seconds == 600


async def test_chats_running_together_share_the_day():
    daily = DailyLimit(seconds=500)
    async with daily.chat(300) as first, daily.chat(300) as second, daily.chat(300) as third:
        assert (first, second, third) == (300, 200, 0)


async def test_unused_time_is_given_back():
    daily = DailyLimit(seconds=300)
    async with daily.chat(300):
        pass
    async with daily.chat(300) as seconds:
        assert seconds >= 298


async def test_a_restart_keeps_the_total_and_a_new_day_clears_it(tmp_path):
    file = tmp_path / "usage.json"
    daily = DailyLimit(300, file, today=lambda: MONDAY)
    async with daily.chat(300):
        # The server stops here, in the middle of a chat, and a new one starts.
        async with DailyLimit(300, file, today=lambda: MONDAY).chat(300) as seconds:
            assert seconds == 0
        async with DailyLimit(300, file, today=lambda: TUESDAY).chat(300) as seconds:
            assert seconds == 300


async def test_a_running_server_starts_each_day_fresh():
    day = MONDAY
    daily = DailyLimit(300, today=lambda: day)
    async with daily.chat(300):
        day = TUESDAY
        async with daily.chat(300) as seconds:
            assert seconds == 300
