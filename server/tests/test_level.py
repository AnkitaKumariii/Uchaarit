"""The learner's level and the coach's speed, which they can change at any time."""

from dataclasses import replace

import pytest

from server.config import SPEEDS
from server.level import LEVELS
from server.tests.test_conversation import SETTINGS, conversation
from server.tests.test_nudge import CHOICE, REPLY, SAID, answer

ASKING = replace(SETTINGS, ask_first=True)


def rules(sarvam):
    return [chat["messages"][0]["content"] for chat in sarvam.chats if chat.get("stream")][-1]


async def test_a_beginner_gets_easy_words_and_a_choice():
    async with conversation([SAID, "The first one."], ASKING, level="beginner", speed="slow") as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=f"Let's fix one thing. {CHOICE}")
        assert sarvam.voice_options["pace"] == SPEEDS["slow"][0]
        await answer(browser, asked)
        after = await browser.until(after=asked, type="coach", text=REPLY)
        await browser.until(after=after, type="state", state="listening")
        await browser.socket.send("end")
        assert browser.log[await browser.until(type="report")]["report"]["best"]["kind"] == "chose_fix"
        assert "They are a beginner" in rules(sarvam) and "{ask}" not in rules(sarvam)


async def test_changing_both_during_the_chat():
    async with conversation(["I went home.", "I went out."]) as (browser, sarvam):
        done = await browser.until(after=await answer(browser), type="coach", text=REPLY)
        assert "a beginner" not in rules(sarvam) and "speak English well" not in rules(sarvam)
        assert sarvam.voice_options["pace"] == SPEEDS["normal"][0]
        for command in ("level:advanced", "speed:fast", "level:expert", "speed:9"):  # The last two change nothing.
            await browser.socket.send(command)
        await answer(browser, done)
        await browser.until(after=await browser.until(type="answer", number=2), type="coach", text=REPLY)
        assert LEVELS["advanced"].rules(1) in rules(sarvam)
        assert sarvam.voice_options["pace"] == SPEEDS["fast"][0]


async def test_an_odd_level_in_the_address_is_the_usual_one():
    async with conversation(["I went home."], level="expert", speed="9") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert sarvam.voice_options["pace"] == SPEEDS["normal"][0]


@pytest.mark.parametrize("level", LEVELS)
async def test_every_level_gets_a_more_natural_way(level):
    async with conversation(["I took a decision to stay at home."], replace(SETTINGS, big_fix_words=3), level=level) as (browser, _):
        fix = browser.log[await browser.until(after=await answer(browser), type="fix")]["fix"]
        assert (fix["better"], fix["said"]) == ("I decided to stay home.", None)
        await browser.until(after=await browser.until(type="answer"), type="state", state="listening")
        assert not any("I decided" in event.get("text", "") for event in browser.log if event["type"] == "coach")  # Only shown.
        await browser.socket.send("end")
        natural = browser.log[await browser.until(type="report")]["report"]["natural"]
        assert natural == [{"said": "I took a decision to stay at home.", "better": "I decided to stay home."}]


async def test_the_interview_questions_suit_the_level():
    async with conversation(["I am Asha."], mode="interview", role="sales", level="beginner") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert any(LEVELS["beginner"].questions in chat["messages"][0]["content"] for chat in sarvam.chats)
