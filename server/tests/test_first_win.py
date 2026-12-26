"""The first 90 seconds: a question, one fix, a second take, both takes, then the chat goes on."""

from server.coach import OPENINGS
from server.delivery import Delivery
from server.first_win import BOTH_TAKES, FIRST_QUESTIONS, ask_for_second_take, compare
from server.fixes import Fix
from server.tests.test_conversation import conversation

FIRST = FIRST_QUESTIONS["everyday"]
REPLY = "That sounds fun. What did you do there?"


async def answer(browser, after=0):
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return ready


async def test_from_the_first_question_to_the_usual_chat():
    script = ["Yesterday I have went to college.", "Yesterday I went to college.", "I met my friends there."]
    async with conversation(script, first="everyday") as (browser, sarvam):
        starters = await browser.until(type="starters", texts=list(FIRST.starters))
        assert starters < await browser.until(type="coach", text=FIRST.opening)

        ready = await answer(browser)
        again = await browser.until(after=ready, type="again", question=FIRST.question)
        line = "Small fix: Yesterday I went to college. Yesterday is finished, so it needs the simple past. Now say your whole answer again."
        await browser.until(after=again, type="coach", text=line)
        await browser.until(type="fix", number=1)

        await answer(browser, after=again)
        second = await browser.until(type="second_take", number=1, fixed=True, waiting=True)
        await browser.until(after=second, type="coach", text=f"That's it: I went. {BOTH_TAKES}")

        ready = await browser.until(after=second, type="state", state="listening")
        assert not any(chat.get("stream") for chat in sarvam.chats)  # No next question until they ask for it.
        await browser.socket.send("skip")
        follow_up = await browser.until(after=ready, type="coach", text=REPLY)
        sent = next(chat for chat in sarvam.chats if chat.get("stream"))["messages"]
        assert [m["content"] for m in sent[1:]] == [FIRST.opening, script[0]]

        ready = await answer(browser, after=follow_up)
        await browser.until(after=ready, type="answer", number=2)
        await browser.until(after=ready, type="coach", text=REPLY)  # Once is enough.
        assert len([m for m in browser.log if m["type"] == "again" and m["question"]]) == 1


async def test_skipping_the_second_take_goes_on_to_the_chat():
    async with conversation(["Yesterday I have went to college."], first="everyday") as (browser, _):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        ready = await browser.until(after=again, type="state", state="listening")
        await browser.socket.send("skip")
        await browser.until(after=ready, type="again", question=None)
        await browser.until(after=ready, type="coach", text=REPLY)


async def test_talking_instead_of_pressing_keep_talking():
    script = ["Yesterday I have went to college.", "Yesterday I went to college.", "That was much better I think."]
    async with conversation(script, first="everyday") as (browser, _):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        await answer(browser, after=again)
        second = await browser.until(type="second_take")
        ready = await answer(browser, after=second)
        await browser.until(after=ready, type="answer", number=2)
        await browser.until(after=ready, type="coach", text=REPLY)


async def test_an_answer_not_worth_repeating_does_not_use_up_the_first_win():
    script = ["What is this?", "Yesterday I have went to college."]
    async with conversation(script, first="everyday") as (browser, _):
        ready = await answer(browser)
        reply = await browser.until(after=ready, type="coach", text=REPLY)
        assert not [m for m in browser.log if m["type"] == "again"]
        ready = await answer(browser, after=reply)
        await browser.until(after=ready, type="again", question="What did you do there?")


async def test_carrying_on_over_the_coach_takes_the_answer_back():
    script = ["Yesterday I have went to college.", "and then I met all my old friends."]
    async with conversation(script, first="everyday") as (browser, _):
        await browser.until(type="state", state="listening")
        browser.playback = 1.0
        ready = await answer(browser)
        speaking = await browser.until(after=ready, type="state", state="speaking")
        await browser.speak()
        back = await browser.until(after=speaking, type="interrupted", number=1)
        whole = browser.log[await browser.until(after=back, type="answer", number=1)]
        assert whole["take"]["text"] == " ".join(script)
        await browser.until(after=back, type="again", question=FIRST.question)


async def test_an_unknown_goal_is_a_usual_chat():
    async with conversation([], first="nonsense") as (browser, _):
        await browser.until(type="coach", text=OPENINGS["everyday"])
        assert not [m for m in browser.log if m["type"] == "starters"]


def pauses(count: int) -> Delivery:
    return Delivery(words=20, seconds=12, long_pauses=count, longest_pause=1, words_between_pauses=5, fillers=0)


def test_what_the_coach_says():
    fuller = Fix(None, "I love cricket.")
    assert ask_for_second_take(fuller, None) == "You could say: I love cricket. Now say your answer that way."
    went = Fix("I have went", "I went")
    assert ask_for_second_take(went, None) == "Small fix: I went. Now say your whole answer again."
    assert ask_for_second_take(went, None, "It is over.") == "Small fix: I went. It is over. Now say your whole answer again."
    assert ask_for_second_take(None, pauses(3)).endswith("try to pause less.")
    assert ask_for_second_take(None, pauses(0)).endswith("add one small detail.")
    assert compare("", pauses(3), pauses(0)) == f"Thank you. Your long pauses went from 3 to none. {BOTH_TAKES}"
    assert compare("That's it: I went.", pauses(1), pauses(2)) == f"That's it: I went. {BOTH_TAKES}"
