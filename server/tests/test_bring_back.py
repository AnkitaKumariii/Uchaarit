"""A mistake from last time comes back in a new question."""

import json

from server.bring_back import read_phrase
from server.coach import OPENINGS
from server.tests.test_conversation import conversation

PHRASE = json.dumps({"said": "I have went", "better": "I went", "aloud": "I went home"})
WELCOME = "Welcome back. Last time we practised: I went home. Where did you go last weekend?"
PRAISE = "Well done, you got last time's phrase right."


async def test_the_coach_opens_with_it_and_notices_when_they_get_it_right():
    script = ["I like tea.", "Then I went to Goa.", "I went to the beach."]
    async with conversation(script, phrase=PHRASE) as (browser, sarvam):
        await browser.until(type="coach", text=WELCOME)
        seen = 0
        for number in (1, 2, 3):
            ready = await browser.until(after=seen, type="state", state="listening")
            await browser.speak()
            seen = await browser.until(after=ready, type="answer", number=number)
            seen = await browser.until(after=seen, type="audio_end")
        assert [m["number"] for m in browser.log if m["type"] == "recalled"] == [2]  # Once is enough.
        assert [PRAISE in line for line in sarvam.speech] == [False, False, True, False]


async def test_the_same_mistake_again_is_corrected_and_not_praised():
    async with conversation(["Yesterday I have went to college."], phrase=PHRASE) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        await browser.until(type="audio_end", after=await browser.until(type="answer"))
        assert not [m for m in browser.log if m["type"] == "recalled"]
        assert sarvam.speech[-1].startswith("Small fix: Yesterday I went to college.")


async def test_the_usual_opening_is_used_when_there_is_no_question():
    async with conversation([], phrase=PHRASE, fail_chat=True) as (browser, _):
        await browser.until(type="coach", text=OPENINGS["everyday"])


async def test_the_usual_opening_is_used_when_the_page_sends_nonsense():
    async with conversation([], phrase="hello") as (browser, _):
        await browser.until(type="coach", text=OPENINGS["everyday"])


def test_only_a_short_phrase_is_read():
    assert read_phrase(PHRASE).better == "I went"
    assert read_phrase('{"said": "a\\nb", "better": "c", "aloud": ""}').said == "a b"
    for wrong in ("", "[]", "3", "{}", '{"said": 1, "better": "a", "aloud": "b"}', '{"said": "", "better": "a", "aloud": "a"}'):
        assert read_phrase(wrong) is None
    assert read_phrase(json.dumps({"said": "a", "better": "b", "aloud": "too long to say " * 9})).welcome("Why?") == (
        "Welcome back. Last time we practised: b. Why?"
    )
    assert read_phrase(json.dumps({"said": "a", "better": "b" * 101, "aloud": ""})) is None
