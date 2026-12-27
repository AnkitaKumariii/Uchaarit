"""Checking the pronunciation in a chat, against stand-ins for Azure and Sarvam."""

import asyncio
import json
from dataclasses import replace

import pytest

from server.azure import Azure, Ear, Said, Sound
from server.chat_report import unclear_in
from server.delivery import Word
from server.listen_closely import Checked, CloseListener, SaidWrong, split
from server.pronunciation_list import I_EE, S_SH
from server.session import Answer
from server.swaps import Swap
from server.tests.test_conversation import SETTINGS, conversation
from server.tests.test_deep_interview import ASKS, FOUND, PROBES

AZURE = Azure("secret", "eastasia")
SECOND = 16_000 * 2
NOW = replace(SETTINGS, still_answering=0.05)
SHOP = {"word": "shop", "wanted": "SH", "heard": "S", "tip": S_SH.tip}


@pytest.fixture
def azure(monkeypatch):
    """Hears an S in every "shop", and a long EE in every "live"."""
    asked = []

    async def assess(_, text, audio, rate, timeout):
        asked.append((text, len(audio) / SECOND))
        off = {"shop": Sound("ʃ", {"s": 100, "ʃ": 20}), "live": Sound("ɪ", {"i": 100, "ɪ": 60})}
        words = [word.strip(".?!,").lower() for word in text.split()]
        return [Said(word, (off.get(word, Sound("b", {"b": 100})), Sound("t", {"t": 100}))) for word in words]

    monkeypatch.setattr("server.azure.assess", assess)
    return asked


async def test_a_word_that_was_off_is_shown_and_reported(azure):
    async with conversation(["I went to the shop."], NOW, azure=AZURE, sounds="on") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        found = browser.log[await browser.until(type="sounds")]
        assert (found["number"], found["wrong"], found["problem"]) == (1, [SHOP], "")
        [(text, seconds)] = azure
        assert text == "I went to the shop." and 0.5 < seconds < 3
        await browser.socket.send("end")
        report = browser.log[await browser.until(type="report")]["report"]
        assert report["unclear"] == [{"word": "shop", "wanted": "SH", "heard": "S", "clear_later": False}]


async def test_nothing_goes_to_azure_unless_they_switch_it_on(azure):
    async with conversation(["I went to the shop."] * 3, NOW, azure=AZURE) as (browser, _):
        ready = await browser.until(type="state", state="listening")
        await browser.speak()
        ready = await browser.until(after=ready + 1, type="state", state="listening")
        await asyncio.sleep(0.2)
        assert not azure
        await browser.socket.send("sounds:on")
        await browser.speak()
        await browser.until(type="sounds", number=2)
        assert len(azure) == 1
        await browser.socket.send("sounds:off")
        await browser.until(after=ready + 1, type="state", state="listening")
        await browser.speak()
        await browser.until(type="answer", number=3)
        await browser.socket.send("end")
        await browser.until(type="ended")
        assert len(azure) == 1


async def test_without_a_key_the_switch_does_nothing():
    async with conversation(["I went to the shop."], NOW, sounds="on") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        await browser.socket.send("end")
        assert browser.log[await browser.until(type="report")]["report"]["unclear"] is None
        assert not any(m["type"] == "sounds" for m in browser.log)


async def test_it_also_works_with_other_people(azure):
    async with conversation(["I fixed the shop page."], NOW, azure=AZURE, sounds="on", mode="standup") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert browser.log[await browser.until(type="sounds")]["wrong"] == [SHOP]


async def test_it_also_works_in_an_interview_on_their_resume(azure):
    on = {"mode": "interview", "role": "software", "resume": json.dumps(FOUND), "azure": AZURE, "sounds": "on"}
    async with conversation(["I made the shop page."], NOW, questions=ASKS, probes=PROBES, **on) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert browser.log[await browser.until(type="sounds")]["wrong"] == [SHOP]


@pytest.mark.parametrize("limits, problem", [({"azure_seconds_in_chats": 0}, "used_up"), ({"longest_piece": 0.0}, "")])
async def test_the_chat_goes_on_when_it_cannot_be_checked(azure, limits, problem):
    async with conversation(["I went to the shop."], replace(NOW, **limits), azure=AZURE, sounds="on") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert browser.log[await browser.until(type="sounds")]["problem"] == problem


async def test_azure_can_fail(monkeypatch):
    async def assess(*_):
        raise TimeoutError

    monkeypatch.setattr("server.azure.assess", assess)
    async with conversation(["I went to the shop."], NOW, azure=AZURE, sounds="on") as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        found = browser.log[await browser.until(type="sounds")]
        assert (found["wrong"], found["problem"]) == ([], "unchecked")


# --- Alone ----------------------------------------------------------------


def words(text: str, start=1.0, each=0.5) -> list[Word]:
    return [Word(word, start + n * each, start + (n + 1) * each) for n, word in enumerate(text.split())]


def listener(chance=0.0, **settings) -> tuple[CloseListener, list]:
    asked = []

    async def judge(state, questions):
        asked.append((state, questions))
        return dict.fromkeys(questions, chance)

    settings = replace(SETTINGS, **settings)
    return CloseListener(Ear(AZURE, settings), settings, judge), asked


async def test_the_word_they_meant_is_checked(azure):
    """Saaras wrote "leave". The sentence says that they meant "live", and Azure hears a long EE in it."""
    close, asked = listener(chance=0.9)
    close.add(bytes(SECOND * 6), SECOND * 6)
    checked = await close.check(words("I leave in Pune."))
    assert azure[0][0] == "I live in Pune."
    assert [(one.word, one.swap.pair) for one in checked.wrong] == [("live", I_EE)]
    [(state, questions)] = asked
    assert state == {"answer": "I leave in Pune."} and '"live"' in questions["q0"][0]

    close, _ = listener(chance=0.5)
    close.add(bytes(SECOND * 6), SECOND * 6)
    assert (await close.check(words("I leave in Pune."))).wrong == ()
    assert azure[1][0] == "I leave in Pune."


async def test_the_right_part_of_the_sound_is_sent(azure):
    close, _ = listener()
    for second in range(1, 301):
        close.add(bytes(SECOND), second * SECOND)
    assert await close.check(words("too old to have", start=20)) is None
    assert await close.check(words("I like the shop", start=290))
    assert [round(seconds, 1) for _, seconds in azure] == [2.5]
    assert await close.check([Word("No times.", None, None)]) is None


async def test_sound_from_before_it_was_switched_on_is_not_there(azure):
    close, _ = listener()
    close.add(bytes(SECOND), SECOND * 5)  # Switched on at 4 seconds.
    assert await close.check(words("I like the shop", start=3)) is None
    assert not azure


async def test_when_azure_does_not_follow(monkeypatch):
    async def assess(_, text, *__):
        return [Said(word, (Sound("ʃ", {"s": 100}),), missed=n > 0) for n, word in enumerate(text.split())]

    monkeypatch.setattr("server.azure.assess", assess)
    close, _ = listener()
    close.add(bytes(SECOND * 6), SECOND * 6)
    assert await close.check(words("shop is not open")) is None


async def test_a_small_lead_is_let_through(monkeypatch):
    async def assess(_, text, *__):
        return [Said(word, (Sound("p", {"f": 100, "p": 90}),)) for word in text.split()]

    monkeypatch.setattr("server.azure.assess", assess)
    close, _ = listener()
    close.add(bytes(SECOND * 6), SECOND * 6)
    assert (await close.check(words("put it there"))).wrong == ()


def test_long_answers_are_cut_at_the_longest_pause():
    first, second = words("one two three", start=0, each=4), words("four five six", start=14, each=4)
    assert split([*first, *second], 25) == [first, second]
    assert split(first, 25) == [first]
    assert [len(piece) for piece in split(words("a b c d", each=20), 25)] == [1, 1, 1, 1]
    assert split([], 25) == []


def test_the_report_says_what_became_clear_later():
    def answer(number, wrong=(), clear=()):
        swaps = tuple(SaidWrong(word, Swap(50, 0, "ʃ", "s", S_SH)) for word in wrong)
        return Answer(number, "", "", sounds=Checked(swaps, frozenset(clear)))

    assert unclear_in([Answer(1, "", "")]) is None
    assert unclear_in([answer(1, clear=["shop"])]) == []
    found = unclear_in([answer(1, ["shop", "ship"]), answer(2, ["shoe"], ["shop"]), answer(3, ["ship"], ["shoe"])])
    assert [(one.word, one.clear_later) for one in found] == [("ship", False), ("shop", True), ("shoe", True)]
