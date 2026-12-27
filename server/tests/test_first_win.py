"""The first 90 seconds: a question, one fix, a second try, both to hear, then the chat goes on."""

from server.delivery import Delivery
from server.first_win import CARRY_ON, FIRST_QUESTIONS, LISTEN, after_listening, ask_for_second_take, before_listening
from server.fixes import Fix
from server.first_win import first_question
from server.second_try import MOVE_ON, Kind, Verdict
from server.tests.test_conversation import DECK, EVERYDAY, conversation

FIRST = first_question("everyday", DECK)
REPLY = "That sounds fun. What did you do there?"


async def answer(browser, after=0):
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return ready


def test_the_first_question_fits_the_goal():
    assert first_question("nonsense", DECK) is None
    for goal, first in FIRST_QUESTIONS.items():
        assert first_question(goal, DECK).question == first.question


async def test_from_the_first_question_to_the_usual_chat():
    script = ["Yesterday I have went to college.", "Yesterday I went to college.", "I met my friends there."]
    async with conversation(script, first="everyday") as (browser, sarvam):
        starters = await browser.until(type="starters", texts=list(FIRST.starters))
        assert starters < await browser.until(type="coach", text=FIRST.opening)

        ready = await answer(browser)
        again = await browser.until(after=ready, type="again", question=FIRST.question)
        line = "It's better to say: Yesterday I went to college. Yesterday is finished, so it needs the simple past. Now say your whole answer again."
        await browser.until(after=again, type="coach", text=line)
        await browser.until(type="fix", number=1)

        await answer(browser, after=again)
        second = await browser.until(type="second_take", number=1, fixed=True, waiting=True)
        await browser.until(after=second, type="coach", text=f"That's it: Yesterday I went to college. {LISTEN}")

        ready = await browser.until(after=second, type="state", state="listening")
        assert not any(chat.get("stream") for chat in sarvam.chats)  # No next question until they have heard both.
        await browser.socket.send("heard_both")
        follow_up = await browser.until(after=ready, type="coach", text=REPLY)
        change = "The first time, you said: I have went. The second time, you said: I went."
        assert sarvam.speech[-1] == f"{change} {CARRY_ON} {REPLY}"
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
        await browser.until(type="coach", text=EVERYDAY)
        assert not [m for m in browser.log if m["type"] == "starters"]


def pauses(count: int) -> Delivery:
    return Delivery(words=20, seconds=12, long_pauses=count, longest_pause=1, words_between_pauses=5, fillers=0)


def test_what_the_coach_says():
    fuller = Fix(None, "I love cricket.")
    assert ask_for_second_take(fuller, None) == "You could say: I love cricket. Now say your answer that way."
    went = Fix("I have went", "I went", aloud="I went home.")
    assert ask_for_second_take(went, None) == "It's better to say: I went home. Now say your whole answer again."
    assert ask_for_second_take(went, None, "It is over.") == "It's better to say: I went home. It is over. Now say your whole answer again."
    assert ask_for_second_take(None, pauses(3)).endswith("try to pause less.")
    assert ask_for_second_take(None, pauses(0)).endswith("add one small detail.")


def test_what_the_coach_says_around_the_replay():
    went = Fix("I have went", "I went", aloud="I went home.")
    right, wrong = Verdict(Kind.RIGHT, went), Verdict(Kind.MISTAKE, went)
    assert before_listening("That's it: I went.", pauses(1), pauses(1)) == f"That's it: I went. {LISTEN}"
    assert before_listening("Thank you.", pauses(1), None) == "Thank you."  # Nothing will play.
    clear = Verdict(Kind.RIGHT, None)
    assert after_listening(clear, None, pauses(3), pauses(0)) == f"Your long pauses went from 3 to none. {CARRY_ON}"
    assert after_listening(clear, None, pauses(1), pauses(2)) == CARRY_ON
    assert after_listening(right, went, None, None) == f"The first time, you said: I have went. The second time, you said: I went. {CARRY_ON}"
    # Fewer pauses are no praise when the words were wrong.
    assert after_listening(wrong, went, pauses(3), pauses(0)) == f"{MOVE_ON} {CARRY_ON}"
    assert after_listening(Verdict(Kind.DIFFERENT, None), None, pauses(3), pauses(0)) == CARRY_ON


async def test_skipping_the_replay_goes_straight_to_the_question():
    script = ["Yesterday I have went to college.", "Yesterday I went to college."]
    async with conversation(script, first="everyday") as (browser, sarvam):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        await answer(browser, after=again)
        second = await browser.until(type="second_take")
        ready = await browser.until(after=second, type="state", state="listening")
        await browser.socket.send("skip")
        await browser.until(after=ready, type="coach", text=REPLY)
        await browser.until(after=ready, type="state", state="listening")
        assert sarvam.speech[-1] == REPLY
        await browser.socket.send("heard_both")  # Too late, so nothing happens.
        await browser.socket.send("skip")
        assert len([m for m in browser.log if m["type"] == "second_take"]) == 1
