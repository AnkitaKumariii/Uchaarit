"""Learners take back what they are saying, and say it again."""

import asyncio

import pytest

from server.delivery import Word
from server.retake import Cut, after_starting_again
from server.tests.test_conversation import conversation

WRONG = "Yesterday I have went to"
RIGHT = "Yesterday I went to college."


async def answers(browser):
    first = await browser.until(type="answer")
    await browser.until(after=first, type="audio_end")
    return [m["take"]["text"] for m in browser.log if m["type"] == "answer"]


async def test_retake_after_a_pause():
    async with conversation([WRONG, RIGHT]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you", text=WRONG)
        await browser.socket.send("retake")
        await browser.until(type="retake", spoken=False)
        await browser.speak()
        assert await answers(browser) == [RIGHT]
        assert browser.log[await browser.until(type="fix")]["fix"] is None  # The first try is not corrected.
        assert not any("have went" in str(chat["messages"]) for chat in sarvam.chats if chat.get("stream"))


async def test_retake_while_still_talking_keeps_only_the_new_words():
    async with conversation(["I have went no I went to college."]) as (browser, _):
        await browser.until(type="state", state="listening")
        browser.loud = True
        await browser.until(type="you")
        await asyncio.sleep(0.4)
        await browser.socket.send("retake")
        await browser.until(type="retake")
        await asyncio.sleep(0.4)
        browser.loud = False
        said = (await answers(browser))[0]
        assert "I have went no I went to college.".endswith(said) and not said.startswith("I have")


async def test_retake_while_the_coach_is_thinking():
    async with conversation(["I have went home.", RIGHT]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.reply_delay = 1.0
        await browser.speak()
        thinking = await browser.until(type="state", state="thinking")
        await browser.socket.send("retake")
        await browser.until(after=thinking, type="state", state="listening")
        await browser.until(type="retake")
        sarvam.reply_delay = 0.0
        await browser.speak()
        assert await answers(browser) == [RIGHT]


async def test_retake_by_voice():
    async with conversation([WRONG, "Sorry, let me start again.", RIGHT]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you", text=WRONG)
        await browser.speak()
        await browser.until(type="retake", spoken=True)
        await browser.speak()
        assert await answers(browser) == [RIGHT]


async def test_retake_does_nothing_while_the_coach_talks():
    async with conversation([RIGHT]) as (browser, _):
        browser.playback = 0.3
        await browser.until(type="audio_end")
        await browser.socket.send("retake")
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert await answers(browser) == [RIGHT]
        assert not [m for m in browser.log if m["type"] == "retake"]


async def test_words_of_distress_are_never_thrown_away():
    async with conversation(["There is no point in living and", "Sorry, let me start again."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="hint")
        await browser.socket.send("retake")
        await browser.speak()
        await answers(browser)
        assert "Tele MANAS" in sarvam.speech[-1]


def timed(text):
    return [Word(w, float(i), i + 0.5) for i, w in enumerate(text.split())]


def test_the_cut():
    text = "I have went. I went home."
    cut = Cut(at=2.6, piece=4, shown=3)
    assert cut.final(4, text, timed(text)) == ("I went home.", timed(text)[3:])
    assert cut.partial(4, "I have went. I went") == "I went"
    assert cut.partial(5, "I went") == "I went"
    assert Cut(at=99, piece=4, shown=3).final(4, text, timed(text)) == ("", [])
    assert cut.final(4, text, []) == ("", [])  # No word times, so all of that piece goes.
    assert cut.final(5, text, []) == (text, [])


@pytest.mark.parametrize(
    "text, rest",
    [
        ("Let me start again.", ""),
        ("I have went to, no wait, let me start again. I went home.", "I went home."),
        ("I have went uh sorry can I say that again I went home", "I went home"),
        ("Wait. Let me rephrase that. I like it.", "I like it."),
        ("Scratch that. I went home.", "I went home."),
        ("Retake.", ""),
    ],
)
def test_starting_again_by_voice(text, rest):
    assert after_starting_again(text, []) == (rest, [])
    assert after_starting_again(text, timed(text)) == (rest, timed(text)[len(timed(text)) - len(rest.split()) :])


@pytest.mark.parametrize(
    "text",
    [
        "My teacher let me start again.",
        "He said, let me start again.",
        "I want to start again in a new city.",
        "I had to retake the exam.",
        "Sorry, can you repeat the question?",
        "Let me start with my family.",
        "Let me do that for you.",
    ],
)
def test_ordinary_sentences_are_left_alone(text):
    assert after_starting_again(text, []) is None
