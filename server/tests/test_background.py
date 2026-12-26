"""Other people talk in the same room."""

import asyncio
from array import array
from dataclasses import replace

from server.delivery import Word
from server.nearness import Nearness
from server.tests.test_conversation import SETTINGS, conversation

MINE = "Yesterday I went to college."
THEIRS = "Bring the keys and close the door."


def answers(browser):
    return [m["take"]["text"] for m in browser.log if m["type"] == "answer"]


def states(browser, after=0):
    return [m["state"] for m in browser.log[after:] if m["type"] == "state"]


async def test_done_ends_the_answer_while_someone_as_loud_keeps_talking():
    async with conversation([MINE, THEIRS, THEIRS]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.reply_delay = 0.5
        browser.loud = True  # From here on, the room is never quiet.
        await browser.until(type="you")
        await asyncio.sleep(0.2)
        pressed = len(browser.log)
        await browser.socket.send("done")
        await browser.until(type="audio_end", after=pressed)
        assert answers(browser) == [MINE]
        assert states(browser, pressed) == ["thinking", "speaking"]  # Never back to listening.
        assert not any(m["type"] == "interrupted" for m in browser.log)


async def test_done_after_a_pause_is_not_undone_by_the_next_voice():
    patient = replace(SETTINGS, patience=replace(SETTINGS.patience, wait_if_broken_off=5.0))
    async with conversation(["I went there and", THEIRS], patient) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you", text="I went there and")
        sarvam.reply_delay = 0.5
        pressed = len(browser.log)
        await browser.socket.send("done")
        browser.loud = True
        await browser.until(type="audio_end", after=pressed)
        assert answers(browser) == ["I went there and"]
        assert states(browser, pressed) == ["thinking", "speaking"]


async def test_done_uses_the_words_on_the_screen_if_the_last_ones_never_come():
    never_quiet = replace(SETTINGS, silence_ms=60_000, wait_after_done=0.3)
    async with conversation([MINE], never_quiet) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you")
        await browser.socket.send("done")
        await browser.until(type="answer")
        assert answers(browser) == [MINE[:12].strip()]


async def test_done_with_only_a_filler_goes_back_to_listening():
    never_quiet = replace(SETTINGS, silence_ms=60_000, wait_after_done=0.3)
    async with conversation(["Um"], never_quiet) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you")
        await browser.socket.send("done")
        pressed = await browser.until(type="done")
        await browser.until(after=pressed, type="state", state="listening")
        assert answers(browser) == []


async def test_far_voices_do_not_keep_an_answer_open():
    async with conversation([MINE, THEIRS]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak(0.3)
        browser.far = True  # They start as the learner stops, and go on.
        await browser.until(type="audio_end", after=await browser.until(type="answer"))
        assert answers(browser) == [MINE]


async def test_the_coach_does_not_reply_to_a_far_voice():
    async with conversation([MINE, THEIRS, "I met my friends."]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak(0.3)
        again = await browser.until(after=await browser.until(type="answer"), type="state", state="listening")
        browser.far = True
        await asyncio.sleep(0.3)
        browser.far = False
        await browser.until(after=again, type="faint", text=THEIRS)
        await asyncio.sleep(0.5)
        assert answers(browser) == [MINE]
        await browser.speak(0.3)
        await browser.until(type="answer", number=2)
        assert answers(browser) == [MINE, "I met my friends."]


async def test_a_learner_who_spoke_softly_can_still_send_it():
    async with conversation([MINE, "I met my friends."]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak(0.3)
        await browser.until(after=await browser.until(type="answer"), type="state", state="listening")
        browser.far = True
        await asyncio.sleep(0.3)
        browser.far = False
        await browser.until(type="faint")
        await browser.socket.send("done")
        await browser.until(type="answer", number=2)
        assert answers(browser) == [MINE, "I met my friends."]


def block(loudness):
    return array("h", [loudness] * 1600).tobytes()


def listen(near, loudness, seconds, speaking=True, their_turn=True):
    return [near.add(block(loudness), speaking, their_turn) for _ in range(round(seconds * 10))]


def nearness():
    return Nearness(faint=0.22, hold=0.4, rate=16_000)


def test_everything_is_heard_until_they_speak():
    assert all(listen(nearness(), 50, 5))


def test_their_own_softer_words_are_heard():
    near = nearness()
    listen(near, 4000, 2)
    assert all(listen(near, 1000, 5))  # A quarter as loud.


def test_a_far_voice_is_left_out_after_the_end_of_their_last_word():
    near = nearness()
    listen(near, 4000, 2)
    assert listen(near, 400, 1) == [True] * 4 + [False] * 6


def test_a_slammed_door_does_not_make_their_voice_faint():
    near = nearness()
    listen(near, 1000, 1)
    listen(near, 30_000, 0.2)
    assert all(listen(near, 1000, 3))


def test_someone_who_leaned_back_is_heard_again():
    near = nearness()
    listen(near, 4000, 2)
    assert listen(near, 400, 12)[-1]


def test_a_new_turn_starts_open():
    near = nearness()
    listen(near, 4000, 2)
    near.answered()
    assert not listen(near, 400, 5, their_turn=False)[-1]
    near.new_turn()
    assert all(listen(near, 400, 2))
    assert near.far_away([Word("hello", 7.5, 8.0)])
    assert not near.far_away([Word("hello", 1.0, 1.5)])
    assert not near.far_away([Word("hello", None, None)])
