"""The learner's level and the coach's speed, which they can change at any time."""

from dataclasses import replace

import pytest

from server.config import SPEEDS
from server.fixes import Fix
from server.level import LEVELS, is_small
from server.tests.test_conversation import SETTINGS, conversation
from server.tests.test_nudge import CHOICE, REPLY, SAID, answer

ASKING = replace(SETTINGS, ask_first=True)
SMALL = Fix("bought car", "bought a car")
BIG = Fix("I have went", "I went")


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


@pytest.mark.parametrize("level, shown", [("beginner", False), ("intermediate", True), ("advanced", True)])
async def test_a_missing_article_waits_for_the_report_of_a_beginner(level, shown):
    async with conversation(["Yesterday I bought car and drove home."], level=level) as (browser, _):
        fix = browser.log[await browser.until(after=await answer(browser), type="fix")]
        assert fix["small"] and bool(fix["fix"]) == shown
        await browser.until(after=await browser.until(type="answer"), type="state", state="listening")
        await browser.socket.send("end")
        report = browser.log[await browser.until(type="report")]["report"]
        assert [(m["better"], m["mentioned"]) for m in report["mistakes"]] == [("bought a car", shown)]


@pytest.mark.parametrize("level", LEVELS)
async def test_only_advanced_learners_get_a_more_natural_way(level):
    async with conversation(["I took a decision to stay at home."], level=level) as (browser, _):
        fix = browser.log[await browser.until(after=await answer(browser), type="fix")]["fix"]
        assert (fix and fix["better"]) == ("I decided to stay home." if level == "advanced" else None)
        await browser.until(after=await browser.until(type="answer"), type="state", state="listening")
        await browser.socket.send("end")
        natural = browser.log[await browser.until(type="report")]["report"]["natural"]
        better = {"said": "I took a decision to stay at home", "better": "I decided to stay home."}
        assert natural == ([better] if level == "advanced" else [])


async def test_a_longer_answer_is_not_polished():
    long = "I took a decision to stay at home because it was raining and my friends were busy with their work."
    async with conversation([long], level="advanced") as (browser, _):
        assert browser.log[await browser.until(after=await answer(browser), type="fix")]["fix"] is None


async def test_the_interview_questions_suit_the_level():
    async with conversation(["I am Asha."], mode="interview", role="sales", level="beginner") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert any(LEVELS["beginner"].questions in chat["messages"][0]["content"] for chat in sarvam.chats)


def test_only_articles_are_small():
    assert is_small(SMALL) and is_small(Fix("an university", "a university"))
    assert not is_small(BIG) and not is_small(Fix(None, "I went home."))
    assert LEVELS["beginner"].worth_saying([SMALL, BIG]) == BIG
    assert LEVELS["beginner"].worth_saying([SMALL]) is None
    assert LEVELS["intermediate"].worth_saying([SMALL, BIG]) == SMALL
