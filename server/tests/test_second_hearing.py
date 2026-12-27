"""Mistakes that Saaras writes as good English. See second_hearing.py."""

import pytest

from server.delivery import Word
from server.second_hearing import Tape, only_difference
from server.tests.test_conversation import conversation


def test_one_difference_can_be_a_mistake():
    change = only_difference("I bought a new phone last month.", "I buyed a new phone last month.")
    assert (change.said, change.better) == ("I buyed a", "I bought a")


@pytest.mark.parametrize(
    "heard, again",
    [
        ("I bought a phone.", "I bought a phone"),
        ("I'm from Pune.", "I am from Pune."),
        ("He goes every day.", "He goes everyday."),
        ("I have 3 brothers.", "I have three brothers."),
        ("My friend Priya is here.", "My friend Pria is here."),
        ("I bought a phone last month.", "I buyed a phone last months."),  # Heard badly, if so much differs.
        ("I went home.", ""),
    ],
)
def test_other_differences_are_not(heard, again):
    assert only_difference(heard, again) is None


def test_the_tape_has_only_the_answer():
    tape = Tape(seconds=2.0, rate=10)  # So 20 bytes a second.
    for second in range(10):
        tape.add(bytes([second]) * 20)
    assert set(tape.cut([Word("I", 7.4, 7.5), Word("know", 7.5, 7.7)])) == {7}
    assert tape.cut([Word("I", 1.0, 1.5)]) == b""  # Long gone.
    assert tape.cut([Word("I", 5.0, 5.5), Word("know", 8.9, 9.0)]) == b""  # Too long.
    assert tape.cut([Word("I", None, None)]) == b""


async def test_it_is_shown_and_never_said():
    async with conversation(["I went to college."]) as (browser, sarvam):
        sarvam.heard_again = "I goed to college."
        await browser.until(type="state", state="listening")
        await browser.speak()
        fix = browser.log[await browser.until(type="fix")]
        assert fix["perhaps"] == {"said": "I goed to", "better": "I went to"}
        assert not fix["fix"] or not fix["fix"]["said"]
        assert b"saaras:v3" in sarvam.sounds[0]
        assert "goed" not in " ".join(sarvam.speech)


async def test_a_mistake_that_was_heard_is_enough():
    async with conversation(["Yesterday I have went to college."]) as (browser, sarvam):
        sarvam.heard_again = "Yesterday I have goed to college."
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert browser.log[await browser.until(type="fix")]["perhaps"] is None
        assert not sarvam.sounds


async def test_the_chat_goes_on_without_it():
    async with conversation(["I went to college."]) as (browser, sarvam):  # The stand-in refuses to listen again.
        await browser.until(type="state", state="listening")
        await browser.speak()
        assert browser.log[await browser.until(type="fix")]["perhaps"] is None
        assert sarvam.sounds
