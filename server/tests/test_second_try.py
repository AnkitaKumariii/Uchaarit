"""The second try is judged on what was said, before anything about pauses."""

import pytest

from server.config import Settings
from server.fixes import Fix
from server.second_try import MOVE_ON, Kind, judge
from server.tests.test_conversation import conversation

FIRST = "Yesterday I have went to college."
WENT = Fix("I have went", "I went", aloud="Yesterday I went to college.")
FULLER = Fix(None, "I mostly slept today.")


class FakeCoach:
    def __init__(self, same=0.95, wrong=0.1, mistake=None, fails=False):
        self.chances, self.found, self.fails = (same, wrong), mistake, fails

    async def chances_of_second_try(self, *_):
        if self.fails:
            raise RuntimeError
        return self.chances

    async def mistake(self, *_):
        return self.found


async def verdict(second, coach=None, first=FIRST, fix=WENT):
    return await judge(coach or FakeCoach(), Settings(), "What did you do?", first, fix, second)


@pytest.mark.parametrize(
    ("second", "coach", "kind"),
    [
        ("Um, yesterday I went to college.", FakeCoach(fails=True), Kind.RIGHT),  # Word for word, so nobody is asked.
        ("I was at college yesterday.", FakeCoach(), Kind.RIGHT),
        ("Yesterday I have went to college.", FakeCoach(), Kind.MISTAKE),
        ("I like rice.", FakeCoach(same=0.1), Kind.DIFFERENT),
        ("Yesterday I goed to college.", FakeCoach(wrong=0.9), Kind.MISTAKE),  # Even if we can't say what is wrong.
        ("I was at college yesterday.", FakeCoach(fails=True), Kind.UNCHECKED),
    ],
)
async def test_what_was_said_comes_first(second, coach, kind):
    assert (await verdict(second, coach)).kind is kind


async def test_a_new_mistake_is_the_one_to_put_right():
    found = await verdict("Yesterday I goed to college.", FakeCoach(wrong=0.9, mistake=Fix("I goed to", "I went to")))
    assert found.spoken() == "Not yet. You said: I goed to. The right way is: Yesterday I went to college."
    own_way = Fix("I are studying", "I was studying", aloud="I was studying at college.")
    found = await verdict("All day long I are studying at college.", FakeCoach(wrong=0.9, mistake=own_way))
    assert found.fix is own_way


async def test_an_old_mistake_that_was_never_mentioned_is_not_held_against_them():
    first = "Yesterday I have went to college and my friend are happy."
    old = Fix("friend are happy", "friend is happy")
    assert (await verdict("Yesterday I went to college and my friend are happy.", FakeCoach(wrong=0.9, mistake=old), first)).right


@pytest.mark.parametrize(("said", "better", "right"), [("to collage", "to college", True), ("two year", "two years", False)])
async def test_a_word_that_was_misheard_is_not_held_against_them(said, better, right):
    second = f"Yesterday I went {said}."
    fix = Fix("I have went", "I went", aloud=f"Yesterday I went {better}.")
    assert (await verdict(second, FakeCoach(wrong=0.9, mistake=Fix(said, better)), fix=fix)).right is right


async def test_the_first_answer_again_is_not_the_better_way():
    assert (await verdict("I slept.", first="I slept.", fix=FULLER)).kind is Kind.UNCHANGED


async def test_with_nothing_to_fix_it_must_still_be_the_same_answer():
    assert (await verdict("I went home.", first="I went home.", fix=None)).right
    other = await verdict("I like rice.", FakeCoach(same=0.1), "I went home.", None)
    assert other.kind is Kind.DIFFERENT and not other.try_again


async def answer(browser, after=0):
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return ready


async def test_a_wrong_second_try_gets_another_one():
    script = [FIRST, "My brother plays cricket.", "Yesterday I went to college."]
    async with conversation(script, first="everyday") as (browser, _):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        await answer(browser, after=again)
        wrong = await browser.until(after=again, type="second_take", fixed=False, waiting=False)
        once_more = await browser.until(after=wrong, type="again", question="Yesterday I went to college.")
        line = "That was something different. The one to practise is: Yesterday I went to college. Say it once more."
        await browser.until(after=once_more, type="coach", text=line)
        await answer(browser, after=once_more)
        await browser.until(after=once_more, type="second_take", fixed=True, waiting=True)


async def test_after_two_wrong_tries_the_coach_moves_on_without_praise():
    script = [FIRST, "My brother plays cricket.", "The food was good."]
    async with conversation(script, first="everyday") as (browser, sarvam):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        await answer(browser, after=again)
        once_more = await browser.until(after=again + 1, type="again")
        await answer(browser, after=once_more)
        last = await browser.until(after=once_more, type="second_take", fixed=False, waiting=True)
        await browser.until(after=last, type="state", state="listening")
        await browser.socket.send("heard_both")
        await browser.until(after=last, type="again", question=None)
        ready = await browser.until(after=last, type="coach", text="That sounds fun. What did you do there?")
        await browser.until(after=ready, type="state", state="listening")
        assert sarvam.speech[-1].startswith(MOVE_ON) and "pauses" not in sarvam.speech[-1]


async def test_distress_in_a_second_try_gets_help():
    async with conversation([FIRST, "I want to die."], first="everyday") as (browser, _):
        ready = await answer(browser)
        again = await browser.until(after=ready, type="again")
        await answer(browser, after=again)
        await browser.until(after=again, type="answer", number=2)
        assert not [m for m in browser.log if m["type"] == "second_take"]
