"""The coach's words translated, and a correction explained, in the learner's language."""

import asyncio
from dataclasses import replace

from server.own_language import says_note
from server.tests.test_conversation import EVERYDAY, SETTINGS, conversation

MISTAKE = "yesterday I have went to college"
OPENING = "अपने बारे में बताइए।"


async def test_the_coachs_last_words_are_translated_and_it_stays_their_turn():
    async with conversation([MISTAKE]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.translate = lambda text: OPENING
        await browser.socket.send("translate hi-IN")
        given = browser.log[await browser.until(type="translation")]
        assert (given["of"], given["language"], given["text"]) == (EVERYDAY, "hi-IN", OPENING)
        asked = sarvam.translations[0]
        assert (asked["input"], asked["source_language_code"], asked["target_language_code"]) == (EVERYDAY, "en-IN", "hi-IN")
        await browser.speak()
        await browser.until(type="answer", number=1)
        assert not sarvam.switches  # It still listens in English.


async def test_the_same_words_are_translated_once():
    async with conversation([]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("translate ta-IN")
        first = await browser.until(type="translation")
        await browser.socket.send("translate ta-IN")
        await browser.until(after=first, type="translation")
        assert len(sarvam.translations) == 1


async def test_english_to_learn_is_not_translated():
    async with conversation([MISTAKE], settings=replace(SETTINGS, ask_first=True)) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        asked = await browser.until(type="nudge")
        await browser.until(after=asked, type="state", state="listening")
        sarvam.translate = lambda text: "<" + text + ">"
        await browser.socket.send("translate hi-IN")
        given = browser.log[await browser.until(type="translation")]
        assert '"I have went".' in given["text"]
        assert not any("went" in sent["input"] for sent in sarvam.translations)


async def test_a_failed_translation_says_so_and_can_be_tried_again():
    async with conversation([]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.fail_chat = True
        await browser.socket.send("translate hi-IN")
        failed = await browser.until(type="translation", text="")
        sarvam.fail_chat = False
        sarvam.translate = lambda text: OPENING
        await browser.socket.send("translate hi-IN")
        await browser.until(after=failed, type="translation", text=OPENING)


async def test_a_correction_is_explained_with_the_reason_that_was_checked():
    async with conversation([MISTAKE]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        await browser.socket.send("explain hi-IN")
        await browser.until(type="explained", number=1, language="hi-IN", text=sarvam.explanation)
        _, asked = next(c["messages"] for c in sarvam.chats if "You get a note" in c["messages"][0]["content"])
        assert asked["content"] == f"Language: Hindi\nNote: {sarvam.reason}"


async def test_an_explanation_that_is_still_in_english_is_not_shown():
    async with conversation([MISTAKE]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.explanation = sarvam.reason
        await browser.speak()
        await browser.until(type="fix")
        await browser.socket.send("explain hi-IN")
        await browser.until(type="explained", number=1, text="")


async def test_an_explanation_never_gives_the_answer_away():
    async with conversation([MISTAKE], settings=replace(SETTINGS, ask_first=True)) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        asked = await browser.until(type="nudge")
        await browser.until(after=asked, type="state", state="listening")
        await browser.socket.send("explain hi-IN")
        await asyncio.sleep(0.3)
        assert not [m for m in browser.log if m["type"] == "explained"]


def test_the_english_they_are_learning_must_still_be_there():
    note = 'Yesterday is finished, so it needs the simple past, "went," without "have".'
    assert says_note('कल बीत चुका है, इसलिए simple past "went" आएगा, "have" के बिना।', note)
    assert not says_note('कल बीत चुका है, इसलिए simple past "वेंट" आएगा।', note)
    assert not says_note(f'शिक्षक ने कहा: {note}', note)
