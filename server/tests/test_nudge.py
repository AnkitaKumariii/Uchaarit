"""The coach asks them to put a mistake right, or to add what is missing, before it goes on."""

from dataclasses import replace

from server.advice import ADVICE
from server.coach import OPENINGS
from server.fixes import Fix, used
from server.nudge import Nudge, worth_asking
from server.tests.test_conversation import SETTINGS, conversation

ASKING = replace(SETTINGS, ask_first=True)
FIX = Fix("I have went", "I went", aloud="Yesterday I went to college")
SAID = "Yesterday I have went to college."
NUDGE = Nudge(FIX, SAID, 1)
CHOICE = "Which one sounds right? First: I went. Or second: I have went."
WHY = "Yesterday is finished, so it needs the simple past."
REPLY = "That sounds fun. What did you do there?"


async def answer(browser, after=0):
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return ready + 1


def talk_requests(sarvam):
    return [[m["content"] for m in chat["messages"][1:]] for chat in sarvam.chats if chat.get("stream")]


async def test_they_fix_it_themselves():
    script = [SAID, "I went.", "I have went to the shop."]
    async with conversation(script, ASKING) as (browser, sarvam):
        start = await answer(browser)
        asked = await browser.until(after=start, type="coach", text=NUDGE.words)
        assert await browser.until(type="nudge", number=1) < await browser.until(type="fix", number=1)
        assert "I went" not in "".join(sarvam.speech[1:])

        await answer(browser, asked)
        done = await browser.until(after=asked, type="nudged", number=1, right=True)
        await browser.until(after=done, type="coach", text=REPLY)
        assert sarvam.speech[-1] == f"That's it: I went. {REPLY}"
        # The conversation carries on from the answer, as if there had been no detour.
        assert talk_requests(sarvam)[-1] == [OPENINGS["everyday"], SAID]

        ready = await answer(browser, done)  # The next answer is not stopped.
        await browser.until(after=ready, type="answer", number=2)
        await browser.until(after=ready, type="coach", text=REPLY)
        assert sarvam.speech[-1].startswith("Small fix: I went to the shop.")
        assert talk_requests(sarvam)[-1] == [OPENINGS["everyday"], SAID, REPLY, "I have went to the shop."]
        assert len([m for m in browser.log if m["type"] == "nudge"]) == 1


async def test_a_wrong_try_gets_a_choice_and_then_the_answer():
    async with conversation([SAID, "I have gone.", "The second one."], ASKING) as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        await answer(browser, asked)
        choice = await browser.until(after=asked, type="coach", text=CHOICE)
        await answer(browser, choice)
        await browser.until(after=choice, type="nudged", number=1, right=False)
        await browser.until(after=choice, type="coach", text=REPLY)
        assert sarvam.speech[-1] == f"The better way is: Yesterday I went to college. {WHY} {REPLY}"


async def test_picking_the_right_one_also_gets_the_reason():
    async with conversation([SAID, "I have gone.", "The first one."], ASKING) as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        assert browser.log[await browser.until(type="fix")]["fix"]["why"] == WHY
        await answer(browser, asked)
        choice = await browser.until(after=asked, type="coach", text=CHOICE)
        await answer(browser, choice)
        await browser.until(after=choice, type="coach", text=REPLY)
        assert sarvam.speech[-1] == f"Yes, that's right: I went. {WHY} {REPLY}"


async def test_a_reason_that_may_be_false_is_not_said_or_shown():
    async with conversation([SAID], ASKING) as (browser, sarvam):
        sarvam.reason_is_true = False
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        assert browser.log[await browser.until(type="fix")]["fix"]["why"] == ""
        await browser.until(after=asked, type="state", state="listening")
        await browser.socket.send("skip")
        await browser.until(after=asked, type="coach", text=REPLY)
        assert sarvam.speech[-1] == f"The better way is: Yesterday I went to college. {REPLY}"


async def test_silence_gets_the_same_help():
    quick = replace(ASKING, patience=replace(ASKING.patience, hint_before_answer=0.3))
    async with conversation([SAID], quick) as (browser, _):
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        choice = await browser.until(after=asked, type="coach", text=CHOICE)
        done = await browser.until(after=choice, type="nudged", right=False)
        await browser.until(after=done, type="coach", text=REPLY)


async def test_asking_for_the_answer():
    async with conversation([SAID], ASKING) as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        await browser.until(after=asked, type="state", state="listening")
        await browser.socket.send("again")  # Not now.
        await browser.socket.send("skip")
        await browser.until(after=asked, type="coach", text=REPLY)
        assert sarvam.speech[-1].startswith("The better way is")
        assert not [m for m in browser.log if m["type"] == "again"]


async def test_talking_about_something_new_is_the_next_answer():
    new = "Then my friends called me and we played cricket near the lake."
    async with conversation([SAID, new], ASKING) as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=NUDGE.words)
        await answer(browser, asked)
        await browser.until(after=asked, type="answer", number=2)
        await browser.until(after=asked, type="coach", text=REPLY)
        assert sarvam.speech[-1].startswith("The better way is")
        opening = OPENINGS["everyday"]
        assert talk_requests(sarvam)[-1] == [opening, SAID, opening, new]


async def test_carrying_on_over_the_question():
    """The answer was not over, so the coach takes the question back."""
    async with conversation([SAID, "And I met my friends."], ASKING) as (browser, sarvam):
        browser.playback = 3
        await browser.until(type="state", state="listening", timeout=8)
        await browser.speak()
        await browser.until(type="nudge", number=1)
        await browser.speak()
        await browser.until(type="interrupted", number=1)
        await browser.until(type="answer", number=1, after=await browser.until(type="interrupted"))
        assert talk_requests(sarvam)[-1][0] == OPENINGS["everyday"] and len(talk_requests(sarvam)[-1]) == 2


async def test_an_interview_answer_without_their_own_part():
    advice = ADVICE["own_part"]
    script = ["We made an app and I have went to college.", "I wrote the login page.", "I am hard-working person."]
    async with conversation(script, ASKING, mode="interview") as (browser, sarvam):
        asked = await browser.until(after=await answer(browser), type="coach", text=advice.asks)
        await browser.until(type="advice", number=1, text=advice.note)
        await answer(browser, asked)
        followed = await browser.until(after=asked, type="answer", number=2)
        await browser.until(after=followed, type="coach", text=REPLY)
        assert sarvam.speech[-1] == f"{advice.praise} {REPLY}"
        assert talk_requests(sarvam)[-1] == [OPENINGS["interview"], script[0], advice.asks, script[1]]
        assert not [m for m in browser.log if m["type"] == "fix" and m["number"] == 1]  # One thing at a time.

        await answer(browser, followed)
        await browser.until(after=followed, type="coach", text=ADVICE["example"].asks)


async def test_everyday_chat_has_no_interview_advice():
    async with conversation(["We made an app."], ASKING) as (browser, _):
        await browser.until(after=await answer(browser), type="coach", text=REPLY)


def test_only_what_can_be_heard_is_asked():
    assert worth_asking(FIX)
    assert not worth_asking(None)
    assert not worth_asking(Fix(None, "I just slept today."))
    assert not worth_asking(Fix("its good", "it's good"))
    assert not worth_asking(Fix("go everyday", "go every day"))


def test_understands_first_and_second():
    choosing = replace(NUDGE, choosing=True)
    assert choosing.words == CHOICE
    assert choosing.picked("The first one.") is True
    assert choosing.picked("second") is False
    assert choosing.picked("I went") is None
    assert NUDGE.picked("the first one") is None
    assert replace(choosing, number=2).picked("The first one.") is False


def test_better_words_inside_the_wrong_ones():
    fix = Fix("discuss about", "discuss")
    assert used(fix, "we discuss about it") is False
    assert used(fix, "we discuss it") is True
