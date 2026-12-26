"""A stuck learner says it in their own language, then says it in English."""

import asyncio

from server.care import MESSAGE
from server.tests.test_conversation import EVERYDAY, conversation

HINDI = "तबीयत खराब थी इसलिए नहीं जा पाया"
ENGLISH = "I was sick, so I could not go."


async def test_they_get_a_sentence_and_the_conversation_goes_on():
    async with conversation([HINDI, ENGLISH]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        await browser.speak()
        given = await browser.until(type="sentence", said=HINDI)
        assert sarvam.translations[0]["input"] == HINDI
        assert sarvam.translations[0]["model"] == "sarvam-translate:v1"
        await browser.until(after=given, type="coach", text=ENGLISH)
        assert sarvam.speech[-1] == f"You can say: {ENGLISH}"
        assert not [m for m in browser.log if m["type"] == "answer"]  # Only English counts as an answer.

        ready = await browser.until(after=given, type="state", state="listening")
        await browser.speak()
        said = browser.log[await browser.until(after=ready, type="answer")]
        assert (said["number"], said["take"]["text"]) == (1, ENGLISH)
        assert sarvam.switches == [("hi-IN", "codemix"), ("en-IN", "verbatim")]
        talk = [c for c in sarvam.chats if c.get("stream")][-1]["messages"]
        assert talk[1]["content"] == EVERYDAY  # Still the question they were stuck on.
        assert talk[2]["content"] == ENGLISH


async def test_what_they_had_started_in_english_is_kept():
    async with conversation(["I did not go because", HINDI]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="you", text="I did not go because")
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        await browser.speak()
        await browser.until(type="sentence", said=HINDI)
        asked = [c["messages"][-1]["content"] for c in sarvam.chats]
        assert any("Started: I did not go because\n" in text for text in asked)


async def test_words_still_on_their_way_when_they_switch_are_not_taken_for_hindi():
    async with conversation(["I did not go because", HINDI]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        browser.loud = True
        await browser.until(type="you")
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        browser.loud = False
        await asyncio.sleep(0.5)  # The rest of the English piece arrives now.
        await browser.speak()
        await browser.until(type="sentence", said=HINDI)
        assert any("Started: I did not go because\n" in c["messages"][-1]["content"] for c in sarvam.chats)
        assert sarvam.translations[0]["input"] == HINDI


async def test_odia_has_another_code_for_listening():
    async with conversation(["ମୁଁ ଯାଇପାରିଲି ନାହିଁ"]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("od-IN")
        await browser.until(type="own_language", language="od-IN")
        await browser.speak()
        await browser.until(type="sentence")
        assert sarvam.switches[0][0] == "or-IN"
        assert sarvam.translations[0]["source_language_code"] == "od-IN"


async def test_they_can_go_back_to_english():
    async with conversation(["I like tea."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("ta-IN")
        await browser.until(type="own_language", language="ta-IN")
        await browser.socket.send("skip")
        await browser.until(type="own_language", language=None)
        await browser.speak()
        await browser.until(type="answer", number=1)
        assert sarvam.switches[-1] == ("en-IN", "verbatim")
        assert not sarvam.translations


async def test_a_failed_translation_can_be_tried_again():
    async with conversation([HINDI]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        sarvam.fail_chat = True
        await browser.speak()
        notice = await browser.until(type="notice")
        await browser.until(after=notice, type="state", state="listening")
        sarvam.fail_chat = False
        await browser.socket.send("done")
        await browser.until(type="sentence", said=HINDI)


async def test_distress_in_their_own_language_gets_help():
    async with conversation([HINDI]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.translate = lambda text: "I don't feel like living anymore."
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        await browser.speak()
        await browser.until(type="coach", text=MESSAGE)
        await browser.until(type="audio_end", after=await browser.until(type="coach", text=MESSAGE))
        assert sarvam.speech[-1].startswith("I'm really sorry")
        assert not [m for m in browser.log if m["type"] == "sentence"]


async def test_distress_gets_help_even_when_the_translation_fails():
    async with conversation(["मैं जीना नहीं चाहता"]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.socket.send("hi-IN")
        await browser.until(type="own_language", language="hi-IN")
        sarvam.fail_chat = True
        await browser.speak()
        await browser.until(type="coach", text=MESSAGE)
