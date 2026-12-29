"""The coach and the report never call wrong English right, and a slow or dropped request costs no correction."""

import asyncio
from dataclasses import replace

import httpx
import pytest

from server.about_english import asks_about_english, notes
from server.chat_report import mistakes_in, natural_in, write
from server.coach import UNCHECKED, UNSURE, _try_twice
from server.config import Patience, Settings
from server.fixes import CORRECTED, Fix
from server.session import Answer
from server.tests.test_chat_report import SilentCoach
from server.tests.test_conversation import SETTINGS, conversation
from server.turns import TurnTaker

WENT = Fix("I have went", "I went", why="Yesterday is finished.", aloud="Yesterday I went home.")
AGAIN = Fix(None, "I was late because it rained.", instead_of="Rain so me late.", big=True, wrong=True)


def answer(text="Yesterday I have went home.", **options) -> Answer:
    return Answer(1, "What did you do?", text, **{"doubt": "", **options})


@pytest.mark.parametrize(
    "text",
    ["What was my mistake in that sentence?", "Did I say that correctly?", "Can you correct my English?", "Was that right?", "How is my English?", "Did I say it right?", "Kya yeh sahi hai?"],
)
def test_they_ask_about_their_english(text):
    assert asks_about_english(text)


@pytest.mark.parametrize(
    "text",
    ["I went to the market with my brother.", "Yes, that was fun.", "I turned right at the station.", "I once made a big mistake at work because I sent the wrong file to our oldest customer."],
)
def test_they_talk_about_something_else(text):
    assert not asks_about_english(text)
    assert notes([answer(fix=WENT, mistakes=[WENT])], text) == ""


def test_the_coach_is_told_what_was_wrong():
    told = notes([answer(fix=WENT, mistakes=[WENT])], "Did I say that correctly?")
    assert "It had a mistake" in told and "Yesterday I went home." in told
    assert "I was late because it rained." in notes([answer("Rain so me late.", fix=AGAIN, doubt=UNSURE)], "Was that right?")


def test_the_coach_does_not_guess_about_an_answer_that_was_not_checked():
    assert "could not be checked" in notes([answer(doubt=UNCHECKED)], "Was that right?")
    assert "found no mistake" in notes([answer("I went home.")], "Was that right?")


def test_asking_twice_is_still_about_the_answer_before():
    told = notes([answer(fix=WENT, mistakes=[WENT]), answer("Was that right?")], "Are you sure it was correct?")
    assert "Yesterday I went home." in told and "Was that right?" not in told


async def test_the_notes_reach_the_chat_model():
    async with conversation(["Yesterday I have went to college.", "Did I say that correctly?"]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        ready = await browser.until(type="state", state="listening", after=await browser.until(type="answer"))
        await browser.until(type="fix")  # It can come after the coach has spoken.
        assert "It had a mistake" not in sarvam.chats[-1]["messages"][0]["content"]
        await browser.speak()
        await browser.until(after=ready, type="answer", number=2)
        told = [chat for chat in sarvam.chats if chat.get("stream")][-1]["messages"][0]["content"]
        assert "It had a mistake" in told and "Yesterday I went to college." in told


def test_a_sentence_that_was_written_again_is_a_mistake():
    piece = Fix("me late", "I was late")
    broken = answer("Rain so me late.", fix=AGAIN, mistakes=[piece], doubt=UNSURE)
    (mistake,) = mistakes_in([broken])
    assert (mistake.said, mistake.better, mistake.aloud, mistake.mentioned) == ("Rain so me late.", AGAIN.better, AGAIN.better, True)
    assert natural_in([broken]) == []
    assert AGAIN.spoken() == f"{CORRECTED[0]}: {AGAIN.better}"


def test_a_guess_is_in_the_report_too():
    guess = Fix(None, "I drink tea when I study.", guess=True)
    (mistake,) = mistakes_in([answer("Study drink.", fix=guess)])
    assert (mistake.said, mistake.better) == ("Study drink.", guess.better)


async def test_the_report_says_how_many_answers_were_not_checked():
    made = await write(SilentCoach(), [answer(doubt=UNCHECKED), answer(doubt=UNSURE), answer(), answer(fix=AGAIN, doubt=UNSURE)], "everyday")
    assert made.unchecked == 2


async def test_a_correction_that_comes_late_is_still_said():
    slow = replace(SETTINGS, wait_for_fix=Settings().wait_for_fix)
    async with conversation(["Yesterday I have went to college."], slow) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.correction_delay = 1.0  # It is corrected twice, one after the other.
        await browser.speak()
        await browser.until(type="audio_end", after=await browser.until(type="answer"))
        assert "Yesterday I went to college." in sarvam.speech[-1]


async def test_a_dropped_connection_is_tried_once_more():
    tries = []

    async def ask(error, times):
        tries.append(1)
        if len(tries) <= times:
            raise error
        return "answer"

    assert await _try_twice(ask, error=httpx.ReadError(""), times=1) == "answer"
    tries.clear()
    with pytest.raises(httpx.ReadError):
        await _try_twice(ask, error=httpx.ReadError(""), times=9)
    assert len(tries) == 2
    tries.clear()
    with pytest.raises(httpx.ReadTimeout):  # They have waited long enough.
        await _try_twice(ask, error=httpx.ReadTimeout(""), times=9)
    assert len(tries) == 1


async def test_the_coach_does_not_wait_long_for_prism():
    replied = asyncio.Event()

    async def never(text):
        await asyncio.sleep(60)

    turns = TurnTaker(Patience(wait_for_chance=0.05, wait_if_unsure=0.05), never, replied.set, lambda: None)
    turns.heard("I went to the market with my brother.", [])
    await asyncio.wait_for(replied.wait(), 1)
