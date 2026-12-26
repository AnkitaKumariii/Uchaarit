"""The 45-second challenge, against the stand-in for Sarvam."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace

import httpx
import pytest
import websockets
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server.care import MESSAGE
from server.challenge import sentences_of, stops_on_one_more
from server.challenge_session import TOO_LITTLE
from server.fixes import Fix
from server.limits import BUSY, Limits
from server.main import create_app
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import SETTINGS, Browser, serve

TOPIC = {"id": "sales-easy-2"}  # How would you sell a simple pen?
FIRST = "I think I have went to many shops. I ask what they need because it helps me to sell."
SECOND = "I went to a shop last year and I ask first because it helps. So that is why I ask."


class Page(Browser):
    """Sends sound only during a take, as the real page does."""

    talking = False

    async def mic(self):
        while True:
            if self.talking:
                await self.socket.send((b"\x00\x20" * 1600) if self.loud else bytes(3200))
            await asyncio.sleep(0.02)

    async def take(self, after=0, seconds=0.2):
        await self.socket.send("take")
        ready = await self.until(after=after, type="ready")
        self.talking = True
        await self.speak(seconds)
        await asyncio.sleep(0.1)
        await self.socket.send("done")
        self.talking = False
        return ready


@asynccontextmanager
async def challenge(script, topic=TOPIC, settings=SETTINGS, limits=None):
    fake = create_fake(script)
    async with serve(fake) as sarvam:
        client = AsyncSarvamAI(
            api_subscription_key="test",
            environment=SarvamAIEnvironment(
                base=f"http://127.0.0.1:{sarvam}", creative="", production=f"ws://127.0.0.1:{sarvam}"
            ),
        )
        async with serve(create_app(client, settings, limits)) as port:
            async with websockets.connect(f"ws://127.0.0.1:{port}/challenge", origin=f"http://127.0.0.1:{port}") as socket:
                await socket.send(json.dumps(topic))
                page = Page(socket)
                tasks = [asyncio.create_task(page.mic()), asyncio.create_task(page.listen())]
                try:
                    yield page, fake.state
                finally:
                    for task in tasks:
                        task.cancel()


async def test_two_takes_make_one_report():
    async with challenge([FIRST, SECOND]) as (page, sarvam):
        await page.take()
        shown = await page.until(type="report")
        report = page.log[shown]["report"]
        made = report["challenge"]
        assert (made["topic"], made["area"]) == ("How would you sell a simple pen?", "Sales")
        assert (made["first"]["parts"], made["first"]["covered"], made["second"]) == (["point", "reason"], [0, 1, 2], None)
        assert made["first"]["speech"]["words"] == 19
        assert made["best_sentence"] == ""  # Only one of the two sentences has no mistake.
        assert [(m["better"], m["fixed"]) for m in report["mistakes"]] == [("I went", False)]

        await page.take(after=shown)
        again = await page.until(after=shown + 1, type="report")
        second = page.log[again]["report"]
        assert second["made"] == report["made"]  # So it takes the place of the first one in an account.
        assert second["challenge"]["second"]["parts"] == ["point", "reason", "example", "ending"]
        assert second["mistakes"][0]["fixed"] is True
        assert second["best"]["kind"] == "used_fix"
        assert not sarvam.speech  # The coach never spoke.


async def test_the_time_is_up_after_45_seconds_of_sound():
    async with challenge([FIRST], settings=replace(SETTINGS, challenge_seconds=1)) as (page, _):
        await page.socket.send("take")
        await page.until(type="ready")
        page.talking = page.loud = True  # They never stop.
        await page.until(type="report")


async def test_too_little_does_not_count():
    async with challenge(["Um hello.", FIRST]) as (page, _):
        await page.take()
        problem = await page.until(type="problem", text=TOO_LITTLE)
        await page.take(after=problem)
        shown = await page.until(type="report")
        assert page.log[shown]["report"]["challenge"]["second"] is None


async def test_distress_gets_help_and_no_report():
    async with challenge(["I do not know what to say about this. There is no point in living."]) as (page, _):
        await page.take()
        await page.until(type="care", text=MESSAGE)
        assert not [m for m in page.log if m["type"] == "report"]


async def test_the_report_comes_even_if_the_models_fail():
    async with challenge([FIRST]) as (page, sarvam):
        sarvam.fail_chat = True
        await page.take()
        shown = await page.until(type="report")
        assert page.log[shown]["report"]["challenge"]["first"]["parts"] == ["point", "reason"]
        assert page.log[shown]["report"]["mistakes"] == []


async def test_no_place_is_held_while_they_read():
    limits = Limits(daily_seconds=1000, max_chats=1)
    async with challenge([FIRST], limits=limits) as (page, _):
        await page.take()
        shown = await page.until(type="report")
        await asyncio.sleep(0.05)
        async with limits.chat(60):
            await page.socket.send("take")
            await page.until(after=shown, type="problem", text=BUSY)


async def test_a_topic_that_is_not_one_ends_it():
    async with challenge([], topic={"text": "x" * 5000}) as (page, _):
        await asyncio.wait_for(page.socket.wait_closed(), 5)


async def test_no_other_website_can_start_one():
    async with serve(create_app(None)) as port:
        with pytest.raises(websockets.InvalidStatus):
            async with websockets.connect(f"ws://127.0.0.1:{port}/challenge", origin="https://evil.test"):
                pass


def test_the_best_sentence_is_whole_and_has_no_mistake():
    talk = "I have went there many times. Um, my uncle runs a small shop in Pune. Yes. And then we were"
    assert sentences_of(talk, [Fix("I have went", "I went")]) == ["My uncle runs a small shop in Pune."]


async def test_the_page_can_ask_for_topics():
    transport = httpx.ASGITransport(create_app(None))
    async with httpx.AsyncClient(transport=transport, base_url="https://coach.test", headers={"Origin": "https://coach.test"}) as page:
        assert (await page.get("/topics/today")).json()["area"] == "Everyday topics"
        found = (await page.post("/topics", json={"area": "bank", "level": "hard"})).json()
        assert (found["area"], found["level"], len(found["points"])) == ("Banking", "hard", 3)
        assert (await page.post("/topics", json={"area": "bank", "level": "huge"})).status_code == 422
        assert (await page.post("/topics", json={"area": "I want to die", "level": "easy"})).json()["detail"] == MESSAGE
        foreign = await page.post("/topics", json={"area": "bank", "level": "hard"}, headers={"Origin": "https://evil.test"})
        assert foreign.status_code == 403


def test_one_more_point_is_not_an_ending():
    assert stops_on_one_more("He should call the bank. Also he should never share OTP again.")
    assert not stops_on_one_more("It is also cheap. So that is why I like it.")
