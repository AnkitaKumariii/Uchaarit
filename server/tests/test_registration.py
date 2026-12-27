"""Registering, against a real Postgres database and a stand-in for Google.

Tests that need the database run only if TEST_DATABASE_URL is set. They empty its tables, so never use a real one.
"""

import asyncio
import os
from datetime import date

import httpx
import pytest

from server.accounts import BAD_ADDRESS, Accounts, Unavailable
from server.main import create_app
from server.chat_report import TOPICS
from server.registration import DAY_DONE, Person, Registration, from_environment
from server.tests.test_chat_report import report
from server.tests.test_conversation import conversation

DATABASE = os.getenv("TEST_DATABASE_URL", "")
NOWHERE = "postgresql://nobody@127.0.0.1:1/none"
SITE = "https://coach.test"
FRIDAY, SATURDAY = date(2026, 12, 25), date(2026, 12, 26)
OFFER = {"open": True, "length": 21, "misses": 3, "starts": "2027-01-01", "starts_in": 7, "last_start": "2027-01-31"}
PROGRESS = {
    "phrases": [{"said": "I have went", "better": "I went", "aloud": "I went home.", "mode": "everyday", "due": 20_812, "recalled": 1}],
    "streak": 4,
    "lastDay": 20_811,
    "days": [20_810, 20_811],
}

needs_database = pytest.mark.skipif(not DATABASE, reason="TEST_DATABASE_URL is not set")


def who(credential: str) -> Person:
    if not credential.startswith("google:"):
        raise ValueError("Not from Google")
    name = credential.removeprefix("google:")
    return Person(f"id-{name}", name, f"{name.lower()}@example.com")


@pytest.fixture
async def accounts():
    accounts = Accounts(DATABASE)
    await accounts._run("select 1")
    await accounts._run("truncate accounts cascade")
    yield accounts
    await accounts._pool.close()


def page(accounts: Accounts, origin: str = SITE) -> httpx.AsyncClient:
    app = create_app(None, people=Registration("client-id", accounts, who))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=SITE, headers={"Origin": origin})


async def sign_in(browser: httpx.AsyncClient, name: str = "Asha") -> dict:
    answer = await browser.post("/account", json={"credential": f"google:{name}", "adult": True})
    assert answer.status_code == 200
    return answer.json()["account"]


async def test_it_is_off_unless_it_is_set_up(monkeypatch):
    for name in ("GOOGLE_CLIENT_ID", "DATABASE_URL", "REGISTRATION"):
        monkeypatch.delenv(name, raising=False)
    assert from_environment() is None
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "id")
    monkeypatch.setenv("DATABASE_URL", NOWHERE)
    assert from_environment()
    monkeypatch.setenv("REGISTRATION", "off")
    assert from_environment() is None

    async with httpx.AsyncClient(transport=httpx.ASGITransport(create_app(None)), base_url=SITE) as browser:
        assert (await browser.get("/account")).json() == {"registration": None, "account": None}


async def test_without_the_database_registration_is_off_and_the_page_is_told():
    async with page(Accounts(NOWHERE)) as browser:
        assert (await browser.get("/account")).json() == {"registration": None, "account": None}
        answer = await browser.post("/account", json={"credential": "google:Asha", "adult": True})
        assert answer.status_code == 503


@pytest.mark.parametrize("password", ["[YOUR-PASSWORD]", "[abc]", "a#b", "a/b", "a?b"])
async def test_a_badly_pasted_address_turns_registration_off_without_logging_the_password(password, caplog):
    accounts = Accounts(f"postgresql://postgres:{password}@db.invalid:5432/postgres")
    async with page(accounts) as browser:
        assert (await browser.get("/account")).json() == {"registration": None, "account": None}
    assert BAD_ADDRESS in caplog.text
    assert "db.invalid" not in caplog.text


async def test_without_the_database_people_can_still_talk():
    people = Registration("client-id", Accounts(NOWHERE), who)
    async with conversation(["I like cricket."], people=people, cookie="session=anything") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="answer")


@needs_database
async def test_progress_follows_them_to_another_device(accounts):
    accounts.today = lambda: FRIDAY
    async with page(accounts) as laptop, page(accounts) as phone:
        visitor = (await laptop.get("/account")).json()
        assert visitor == {"registration": {"client_id": "client-id", "free_chats": 3, "free_challenges": 3, "chats_a_day": 3, "challenges_a_day": 3, "new_year": OFFER}, "account": None}

        assert await sign_in(laptop) == {"name": "Asha", "email": "asha@example.com", "chats_left": 3, "challenges_left": 3, "progress": None, "new_year": None}
        assert (await laptop.put("/account/progress", json=PROGRESS)).status_code == 204
        assert (await sign_in(phone))["progress"] == PROGRESS
        assert (await sign_in(page(accounts), "Ravi"))["progress"] is None


@needs_database
async def test_the_cookie_is_safe_and_the_database_does_not_hold_it(accounts):
    async with page(accounts) as browser:
        answer = await browser.post("/account", json={"credential": "google:Asha", "adult": True})
        cookie = answer.headers["set-cookie"].lower()
        assert all(word in cookie for word in ("httponly", "secure", "samesite=lax"))
        stored = await accounts._run("select token_hash from sign_ins")
        assert browser.cookies["session"] not in [row["token_hash"] for row in stored]


@needs_database
async def test_who_cannot_register(accounts):
    async with page(accounts) as browser:
        assert (await browser.post("/account", json={"credential": "forged", "adult": True})).status_code == 401
        assert (await browser.post("/account", json={"credential": "google:Asha", "adult": False})).status_code == 422
    async with page(accounts, origin="https://elsewhere.test") as elsewhere:
        assert (await elsewhere.post("/account", json={"credential": "google:Asha", "adult": True})).status_code == 403
    assert not await accounts._run("select * from accounts")


@needs_database
async def test_only_their_own_page_can_change_an_account(accounts):
    async with page(accounts) as browser:
        assert (await browser.put("/account/progress", json=PROGRESS)).status_code == 401
        assert (await browser.delete("/account")).status_code == 401
        await sign_in(browser)
        assert (await browser.put("/account/progress", json={**PROGRESS, "streak": "lots"})).status_code == 422
        browser.headers["Origin"] = "https://elsewhere.test"
        assert (await browser.delete("/account")).status_code == 403


@needs_database
async def test_signing_out_and_deleting(accounts):
    async with page(accounts) as laptop, page(accounts) as phone:
        await sign_in(laptop)
        await sign_in(phone)
        old = laptop.cookies["session"]
        await laptop.post("/account/sign-out")
        assert await accounts.find(old) is None
        assert (await phone.get("/account")).json()["account"]
        await accounts.save_report("id-Asha", report("past"))

        assert (await phone.delete("/account")).status_code == 204
    assert not await accounts._run("select 1 from accounts union all select 1 from sign_ins union all select 1 from reports")


@needs_database
async def test_reports_are_kept_only_for_their_owner(accounts, monkeypatch):
    monkeypatch.setattr("server.accounts.MOST_REPORTS", 2)
    monkeypatch.setattr(Accounts.reports, "__defaults__", (2,))
    async with page(accounts) as asha, page(accounts) as ravi:
        assert (await ravi.get("/account/reports")).status_code == 401
        await sign_in(asha)
        await sign_in(ravi, "Ravi")
        assert (await asha.post("/account/reports", json={"mistakes": "lots"})).status_code == 422
        for topic in ("past", "verbs", "articles"):
            sent = report(topic).model_dump(mode="json")
            assert (await asha.post("/account/reports", json=sent)).status_code == 204
        kept = (await asha.get("/account/reports")).json()
        assert [r["mistakes"][0]["topic"] for r in kept] == ["articles", "verbs"]  # Newest first, and no more than two.
        assert (await ravi.get("/account/reports")).json() == []

        await ravi.delete("/account/reports")
        assert len(await accounts.reports("id-Asha")) == 2
        await asha.delete("/account/reports")
        assert await accounts.reports("id-Asha") == []


@needs_database
async def test_a_report_in_an_old_shape_is_left_out(accounts):
    await accounts.sign_in("id", "Asha", "asha@example.com")
    await accounts._run("insert into reports (google_id, report) values ('id', '{\"score\": 7}')")
    await accounts.save_report("id", report("past"))
    assert len(await accounts.reports("id")) == 1


@needs_database
@pytest.mark.parametrize("leaves", [False, True])
async def test_the_report_is_saved_and_the_next_chat_uses_the_earlier_ones(accounts, leaves):
    people = Registration("client-id", Accounts(DATABASE), who)
    token = await accounts.sign_in("id", "Asha", "asha@example.com")
    await accounts.save_report("id", report("past"))
    await accounts.save_report("id", report("past"))
    async with conversation(["Yesterday I have went to college."], people=people, cookie=f"session={token}") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        talk = [chat for chat in sarvam.chats if chat.get("stream")][0]
        assert TOPICS["past"] in talk["messages"][0]["content"]
        if leaves:
            await browser.socket.close()  # They closed the tab.
            for _ in range(50):
                if len(await accounts.reports("id")) == 3:
                    break
                await asyncio.sleep(0.1)
        else:
            await browser.socket.send("end")
            assert browser.log[await browser.until(type="report")]["kept"] is True
        assert (await accounts.reports("id"))[0].mistakes[0].better == "I went"


@needs_database
async def test_a_sign_in_ends_after_90_days(accounts):
    token = await accounts.sign_in("id", "Asha", "asha@example.com")
    await accounts._run("update sign_ins set since = now() - interval '91 days'")
    assert await accounts.find(token) is None


@needs_database
async def test_chats_are_counted_for_each_day(accounts):
    day = FRIDAY
    accounts.today = lambda: day
    token = await accounts.sign_in("id", "Asha", "asha@example.com")
    for left in (2, 1, 0, 0):
        await accounts.count_chat("id")
        assert (await accounts.find(token)).chats_left == left
    assert (await accounts.find(token)).challenges_left == 3  # They have a count of their own.
    await accounts.count_challenge("id")
    assert (await accounts.find(token)).challenges_left == 2
    day = SATURDAY
    assert (await accounts.find(token)).chats_left == 3
    await accounts.count_chat("id")
    account = await accounts.find(token)
    assert (account.chats_left, account.challenges_left) == (2, 3)


@needs_database
async def test_an_older_table_gets_the_new_count(accounts):
    await accounts._run("alter table accounts drop column challenges")
    newer = Accounts(DATABASE)
    token = await newer.sign_in("id", "Asha", "asha@example.com")
    assert (await newer.find(token)).challenges_left == 3
    await newer._pool.close()


@needs_database
async def test_a_chat_counts_once_they_answer_and_the_fourth_is_refused(accounts):
    people = lambda: Registration("client-id", Accounts(DATABASE), who)  # The app runs in another event loop.
    token = await accounts.sign_in("id", "Asha", "asha@example.com")

    async def left() -> int:
        return (await accounts.find(token)).chats_left

    script = ["I like cricket.", "I play on Sundays."]
    async with conversation(script, people=people(), cookie=f"session={token}") as (browser, _):
        ready = await browser.until(type="state", state="listening")
        assert await left() == 3
        await browser.speak()
        await browser.until(after=ready + 1, type="state", state="listening")
        assert await left() == 2
        await browser.speak()
        await browser.until(type="answer", number=2)
        assert await left() == 2

    await accounts.count_chat("id")
    await accounts.count_chat("id")
    async with conversation([], people=people(), cookie=f"session={token}") as (browser, _):
        await browser.until(type="ended", message=DAY_DONE)
    async with conversation([], people=people()) as (browser, _):  # The page counts a visitor's chats.
        await browser.until(type="state", state="listening")


@needs_database
async def test_a_broken_query_is_reported_as_unavailable(accounts):
    with pytest.raises(Unavailable):
        await accounts._run("select nonsense")


@needs_database
async def test_a_report_saved_again_takes_the_place_of_the_first(accounts):
    token = await accounts.sign_in("id-Asha", "Asha", "asha@example.com")
    assert await accounts.find(token)
    other, first = report("past"), report()
    for saved in (other, first, first.model_copy(update={"recalled": "I went"})):
        await accounts.save_report("id-Asha", saved)
    kept = await accounts.reports("id-Asha")
    assert [(r.made, r.recalled) for r in kept] == [(first.made, "I went"), (other.made, "")]
