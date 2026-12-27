"""The report at the end of a chat, and what later chats learn from it."""

import asyncio
from datetime import datetime, timezone

import pytest

from server.chat_report import OTHER, TOPICS, Advice, Best, Mistake, Report, explained, habit, practice, write
from server.config import Settings
from server.delivery import Delivery
from server.fixes import Fix
from server.session import INTERVIEW_OVER, Answer
from server.tests.test_conversation import SETTINGS, conversation

WENT = Fix("I have went", "I went", aloud="I went home")
GOOD_AT = Fix("good in maths", "good at maths")


def delivery(words=20, long_pauses=1, fillers=2) -> Delivery:
    return Delivery(words, 10.0, long_pauses, 1.0, 0.0, fillers)


def answer(number=1, text="I have went home", fix=None, mistakes=(), **more) -> Answer:
    return Answer(number, "Nice. What did you do?", text, fix, delivery=more.pop("delivery", delivery()), mistakes=list(mistakes), **more)


def report(*topics: str, mode="everyday", advice="") -> Report:
    mistakes = [Mistake(said="a", better="b", aloud="b", topic=t, mentioned=True, fixed=False) for t in topics]
    given = [Advice(question="Why?", advice=advice)] if advice else []
    return Report(made=datetime.now(timezone.utc), mode=mode, answers=3, speech=None, best=None, mistakes=mistakes, advice=given)


class SilentCoach:
    """Every part that a model writes fails."""

    async def explain_all(self, mistakes):
        raise RuntimeError

    async def stronger(self, question, text):
        raise RuntimeError


async def of(*answers: Answer) -> Report:
    return await write(SilentCoach(), list(answers), "everyday")


async def test_the_counts_come_from_the_first_takes():
    made = await of(answer(second=delivery(words=99)), answer(2, delivery=delivery(10, 0, 0)), answer(3, delivery=None))
    assert made.answers == 3
    assert made.speech.model_dump() == {"words": 30, "stretches": 3, "long_pauses": 1, "fillers": 2}
    assert (await of(answer(delivery=None))).speech is None


async def test_mistakes_the_coach_did_not_mention_come_first():
    made = await of(answer(fix=WENT, mistakes=[WENT, GOOD_AT], used_fix=True), answer(2, fix=WENT, mistakes=[WENT]))
    assert [(m.better, m.mentioned, m.fixed) for m in made.mistakes] == [
        ("good at maths", False, False),
        ("I went", True, True),
    ]


async def test_with_advice_the_coach_did_not_mention_the_mistake():
    made = await of(answer(fix=WENT, mistakes=[WENT], advice="Say what you did."))
    assert made.mistakes[0].mentioned is False
    assert made.advice == [Advice(question="What did you do?", advice="Say what you did.")]


async def test_the_best_moment_is_only_something_that_happened():
    assert (await of(answer(fix=WENT, mistakes=[WENT]))).best is None
    assert (await of(answer(fix=WENT, used_fix=True), answer(2, fix=GOOD_AT, self_fixed=True))).best == Best(
        kind="self_fixed", said="good in maths", better="good at maths", aloud=GOOD_AT.aloud
    )
    assert (await of(answer(fix=WENT, chose_fix=True))).best == Best(kind="chose_fix", said="I have went", better="I went", aloud=WENT.aloud)
    calmer = answer(delivery=delivery(long_pauses=4), second=delivery(long_pauses=1))
    assert (await of(calmer)).best == Best(kind="fewer_pauses", first=4, second=1)
    assert (await of(answer(second=delivery(long_pauses=0)))).best is None  # One pause less is not news.


def test_odd_explanations_are_left_out():
    mistakes = report("words", "words", "words").mistakes
    one, two, three = explained(mistakes, "Here you go:\n2. | Past | Because.\n3 | poetry | It rhymes.\n9 | past | No.\n1 past")
    assert (one.topic, one.why) == (OTHER, "")
    assert (two.topic, two.why) == ("past", "Because.")
    assert (three.topic, three.why) == (OTHER, "It rhymes.")


def test_a_habit_is_a_kind_of_mistake_in_two_recent_chats():
    assert habit([]) is None
    assert habit([report("past", "past", "past")]) is None
    assert habit([report("words"), report("words")]) is None
    assert habit([report("articles"), report("past", "articles"), report("past", "past")]) == "past"
    assert habit([report("past"), *[report()] * 4, report("past")]) is None  # The older one is long ago.


def test_the_next_chat_practises_what_they_need():
    told = report("past", mode="interview", advice="Give one example.")
    assert practice([], "everyday") == ""
    assert TOPICS["past"] in practice([told, report("past")], "everyday")
    assert "Give one example." not in practice([told], "everyday")
    assert "Give one example." in practice([told], "interview")


async def test_ending_a_chat_shows_the_report():
    async with conversation(["Yesterday I have went to college and I met all my friends."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        answered = await browser.until(type="answer")
        await browser.socket.send("end")  # While the coach is talking.
        await browser.until(after=answered, type="state", state="reporting")
        shown = await browser.until(type="report")
        await browser.until(after=shown, type="ended", message="")
        assert browser.log[shown]["kept"] is False
        made = browser.log[shown]["report"]
        assert (made["answers"], made["speech"]["words"], made["best"]) == (1, 12, None)
        assert [(m["better"], m["topic"], m["mentioned"]) for m in made["mistakes"]] == [("I went", "past", True)]
        assert made["stronger"]["better"] == "I went to college and met my friends."


async def test_the_time_limit_also_ends_with_a_report():
    async with conversation(["I like cricket."], Settings(silence_ms=200, max_session_seconds=3, patience=SETTINGS.patience)) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        shown = await browser.until(type="report")
        ended = await browser.until(after=shown, type="ended")
        assert browser.log[ended]["message"].startswith("That's")
        assert browser.log[shown]["report"]["mistakes"] == []


async def test_the_report_comes_even_if_sarvam_fails():
    async with conversation(["I like cricket and I play it with my friends every Sunday."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="answer")
        sarvam.fail_chat = True
        await browser.socket.send("end")
        made = browser.log[await browser.until(type="report")]["report"]
        assert (made["answers"], made["stronger"]) == (1, None)


@pytest.mark.parametrize("line", [None, "There is no point in living."])
async def test_no_report_without_an_answer_or_after_distress(line):
    async with conversation([line] if line else []) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        if line:
            await browser.speak()
            await browser.until(type="answer")
        await browser.socket.send("end")
        await browser.until(type="ended")
        await asyncio.sleep(0.05)
        assert not [m for m in browser.log if m["type"] == "report"]


async def test_a_finished_interview_ends_with_its_report():
    script = ["I am a student from Pune and I like to code."] + ["I built a small app for my college and fixed its bugs."] * 9
    quick = Settings(silence_ms=200, patience=SETTINGS.patience, last_question_at=10_000)  # The next question is the last.
    async with conversation(script, quick, mode="interview", role="software") as (browser, _):
        seen = 0
        while not any(m["type"] == "report" for m in browser.log):
            seen = await browser.until(after=seen, type="state", state="listening")
            await browser.speak()
            seen = await browser.until(after=seen + 1, type="audio_end")
            await asyncio.sleep(0.3)
        shown = await browser.until(type="report")
        assert browser.log[shown]["report"]["role"] == "Software developer"
        await browser.until(after=shown, type="ended", message=INTERVIEW_OVER)
