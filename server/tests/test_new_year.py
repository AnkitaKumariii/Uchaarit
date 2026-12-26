"""The New Year challenge: which days count, who finishes, and what they agree to."""

from datetime import date, timedelta

from server.challenge_session import ChallengeSession
from server.new_year import BEGINS, LAST_START, LENGTH, MISSES, Run, first_day
from server.tests.test_challenge import FIRST, SECOND, challenge
from server.tests.test_registration import accounts, needs_database, page, sign_in  # noqa: F401


def run(*days: int) -> Run:
    """Talks on these days, where 0 is the first day of the challenge."""
    return Run(BEGINS, tuple(BEGINS + timedelta(days=day) for day in days))


def test_it_starts_on_new_years_day_or_when_they_join():
    assert first_day(date(2026, 12, 27)) == BEGINS
    assert first_day(date(2027, 1, 9)) == date(2027, 1, 9)
    assert Run(BEGINS).describe(date(2026, 12, 27))["starts_in"] == 5


def test_today_is_not_missed_until_it_is_over():
    going = run(0, 1)
    assert going.missed(BEGINS + timedelta(days=2)) == 0
    assert going.missed(BEGINS + timedelta(days=3)) == 1


def test_a_few_missed_days_are_fine_and_more_end_it():
    going = run(0, 1)
    assert not going.over(BEGINS + timedelta(days=2 + MISSES))
    assert going.over(BEGINS + timedelta(days=3 + MISSES))


def test_who_finished_stays_finished():
    done = run(*range(MISSES, LENGTH + MISSES))
    assert done.finished and done.describe(date(2027, 6, 1))["state"] == "finished"
    assert not run(*range(LENGTH - 1)).finished
    assert not run(*range(MISSES + 1, LENGTH + MISSES + 1)).finished


@needs_database
async def test_from_joining_to_the_shoutout(accounts):  # noqa: F811
    day = date(2026, 12, 27)
    accounts.today = lambda: day
    async with page(accounts) as browser:
        assert (await browser.post("/account/new-year")).status_code == 401
        await sign_in(browser)

        async def now() -> dict:
            return (await browser.get("/account")).json()["account"]["new_year"]

        assert await now() is None
        assert await accounts.add_new_year_day("id-Asha") is None  # They have not joined.
        assert (await browser.post("/account/new-year")).status_code == 204
        await accounts.add_new_year_day("id-Asha")
        assert ((await now())["days"], (await now())["starts_in"]) == (0, 5)  # Talks before it starts don't count.

        for number in range(LENGTH):
            day = BEGINS + timedelta(days=number)
            assert (await browser.put("/account/new-year/shoutout", json={"name": "Asha"})).status_code == 409
            await accounts.add_new_year_day("id-Asha")
            await accounts.add_new_year_day("id-Asha")  # A second talk on the same day adds nothing.
            assert (await now())["days"] == number + 1
        done = await now()
        assert (done["state"], done["first"], done["last"], done["shoutout"]) == ("finished", "2027-01-01", "2027-01-21", None)

        await browser.post("/account/new-year")  # Joining again takes nothing away.
        assert (await now())["state"] == "finished"
        for bad in ("", "  ", "x" * 61):
            assert (await browser.put("/account/new-year/shoutout", json={"name": bad})).status_code == 422
        await browser.put("/account/new-year/shoutout", json={"name": " Asha K "})
        assert (await now())["shoutout"] == "Asha K"
        await browser.put("/account/new-year/shoutout", json={"name": None})
        assert (await now())["shoutout"] is None

        await browser.delete("/account")
        assert not await accounts._run("select * from new_year")


@needs_database
async def test_starting_again(accounts):  # noqa: F811
    day = BEGINS
    accounts.today = lambda: day
    await accounts.sign_in("id", "Asha", "asha@example.com")
    await accounts.join_new_year("id")
    await accounts.add_new_year_day("id")
    day = BEGINS + timedelta(days=MISSES + 2)
    assert (await accounts.add_new_year_day("id")).over(day)  # Too late to count.
    await accounts.join_new_year("id")
    assert await accounts.add_new_year_day("id") == Run(day, (day,))

    await accounts.sign_in("late", "Ravi", "ravi@example.com")
    day = LAST_START + timedelta(days=1)
    await accounts.join_new_year("late")
    assert await accounts.add_new_year_day("late") is None


async def test_only_a_whole_talk_counts(monkeypatch):
    """Take one stops early, and take two goes on to the end."""
    counted = []

    async def whole_talk() -> dict:
        counted.append(True)
        return {"days": 1}

    plain = ChallengeSession.__init__
    monkeypatch.setattr(ChallengeSession, "__init__", lambda self, *given: plain(self, *given[:7], whole_talk))
    async with challenge([FIRST, SECOND]) as (browser, _):
        await browser.take()
        first = await browser.until(type="report")
        assert (browser.log[first]["new_year"], counted) == (None, [])
        await browser.socket.send("take")
        await browser.until(after=first, type="ready")
        for _ in range(45):
            await browser.socket.send((b"\x00\x20" * 16_000))
        second = await browser.until(after=first + 1, type="report")
        assert (browser.log[second]["new_year"], counted) == ({"days": 1}, [True])
