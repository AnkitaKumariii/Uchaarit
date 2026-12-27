"""An interview about a resume: it stays with one project, moves on in time, and reports only what was said."""

import json

import pytest

from server.config import Settings
from server.deep_interview import CLOSING, REPORT_NEXT, DeepInterview, _with_a_new_start, read_findings, topics
from server.interview import GOODBYE, ROLES
from server.resume import Resume
from server.session import INTERVIEW_OVER
from server.tests.test_conversation import SETTINGS, conversation
from server.tests.test_interview import answer
from server.tests.test_resume import ASKS, FOUND

PROBES = ["Okay, a booking page. Why did you use React for it?", "Got it. What went wrong with it? And who found it?"]
SAID = "We made the booking page and I have wrote the form."
FINDINGS = f"""own_part | clear | I have wrote the form | -
reasons | missing | - | Say why you picked React.
result | partly | it won a prize | Say who used it.
steps | clear | {SAID} | -"""


def interview(found=FOUND, seconds=600.0) -> DeepInterview:
    async def write(plan):
        return ASKS[: len(plan) - 1] + ASKS[-1:]

    return DeepInterview(ROLES["software"], Resume.model_validate(found), write, seconds)


async def test_from_start_to_end():
    script = ["I am from Nagpur and I like making apps.", *[SAID] * 9]
    chat = conversation(script, mode="interview", role="software", resume=json.dumps(FOUND), questions=ASKS, probes=PROBES, findings=FINDINGS)
    async with chat as (browser, sarvam):
        opening = browser.log[await browser.until(type="coach")]["text"]
        assert "about 10 minutes" in opening and "Web Intern" in opening and "Smart Parking Finder" in opening
        at = 0
        for said in (
            f"Okay, thank you. Let's begin. {ASKS[0]}",
            "Okay. Why did you use React for it?",
            "Got it. What went wrong with it?",  # Only one question at a time.
            f"Okay, thank you. Let's move on. {ASKS[1]}",
            "Okay. Which part of that did you do yourself?",  # The model wanted to go on after one answer.
        ):
            at = await browser.until(after=await answer(browser, after=at), type="coach", text=said)
        at = await answer(browser, after=at)
        at = await browser.until(after=at, type="scene", about="Part 3 of 3: A situation from the job")
        assert ASKS[2] in browser.log[at - 1]["text"]
        for said in ("Okay. What would you do first, and what would you do after that?", f"Okay, thank you. {CLOSING}"):
            at = await browser.until(after=await answer(browser, after=at), type="coach", text=said)
        await answer(browser, after=at)
        await browser.until(after=at, type="coach", text=f"I work for no company, but teams are often small. {REPORT_NEXT} {GOODBYE}")
        report = browser.log[await browser.until(after=at, type="report")]["report"]
        await browser.until(after=at, type="ended", message=INTERVIEW_OVER)

    assert [section["title"] for section in report["sections"]] == ["Web Intern", "Smart Parking Finder", "A situation from the job"]
    assert [(f["name"], f["level"]) for f in report["sections"][0]["findings"]] == [("own_part", "clear"), ("reasons", "missing")]
    assert not any(m["type"] in ("nudge", "advice") for m in browser.log)  # Nobody stopped them.
    assert any(m["type"] == "fix" for m in browser.log)
    assert "98765" not in json.dumps(sarvam.chats)


async def test_after_distress_the_interview_is_over():
    script = ["I want to kill myself.", "Thank you."]
    async with conversation(script, mode="interview", role="software", resume=json.dumps(FOUND), questions=ASKS) as (browser, _):
        ready = await answer(browser)
        ready = await browser.until(after=ready, type="coach")
        ready = await answer(browser, after=ready)
        await browser.until(after=ready, type="answer")
        assert not any(question in m.get("text", "") for m in browser.log for question in ASKS)


async def test_the_resume_makes_the_chat_longer_only_if_there_is_one():
    short = Settings(silence_ms=200, patience=SETTINGS.patience, max_session_seconds=120)
    async with conversation([], short, mode="interview", role="software", resume=json.dumps(FOUND)) as (browser, _):
        assert "about 10 minutes" in browser.log[await browser.until(type="coach")]["text"]


async def test_it_moves_on_when_the_time_for_a_topic_is_over():
    deep = interview()
    await deep.prepare(600)
    history = [{"role": "assistant", "content": ASKS[0]}, {"role": "user", "content": SAID}]

    class Coach:
        level = None

        async def help(self, _):
            return ""

        async def line(self, *_):
            return "Okay. Why React?"

    async def says(used: float) -> str:
        deep._began -= used * 600
        return "".join([piece async for piece in deep.reply(Coach(), history)])

    assert await says(0.2) == "Got it. Why React?"
    assert ASKS[1] in await says(0.4)  # 0.6 of the time has gone.
    last = await says(0.2)
    assert ASKS[2] in last and "about 2 minutes left" in last
    assert CLOSING in await says(0.15)


@pytest.mark.parametrize(
    "found, titles",
    [
        ({"studies": "B.Com"}, ["Your studies"]),
        ({"projects": [{"name": "A"}, {"name": "B", "details": "More to say"}, {"name": "C"}]}, ["B", "A"]),
        (FOUND, ["Web Intern", "Smart Parking Finder"]),
    ],
)
def test_what_it_talks_about(found, titles):
    assert [topic.title for topic in topics(Resume.model_validate(found))] == [*titles, "A situation from the job"]


def test_a_long_name_is_not_said_aloud():
    name = "A Very Long Name For A Small Final Year Project"
    assert name not in interview({"projects": [{"name": name}]}).opening


def test_findings_need_their_own_words():
    found = read_findings(FINDINGS + "\nnonsense\nown_part | missing | - | Twice.", ["own_part", "reasons", "result"], [SAID])
    assert [(f.name, f.level, f.quote) for f in found] == [("own_part", "clear", "I have wrote the form"), ("reasons", "missing", "")]
    assert read_findings("own_part | clear | wrote the for | -", ["own_part"], [SAID]) == []  # Not whole words.


@pytest.mark.parametrize(
    "probe, said",
    [
        ("Okay, so you used JSON. Why not plain text?", "All right. Why not plain text?"),
        ("Why not plain text?", "All right. Why not plain text?"),
        ("That's fine. Which part did you do?", "That's fine. Which part did you do?"),
    ],
)
def test_questions_do_not_all_start_the_same_way(probe, said):
    assert _with_a_new_start(probe, 3) == said


async def test_it_asks_about_a_problem_and_a_result_before_it_moves_on():
    deep = interview()
    await deep.prepare(600)
    told = []

    class Coach:
        async def help(self, _):
            return ""

        async def line(self, instructions, *_):
            told.append(instructions.rpartition("This time, ask about this: ")[2] if "This time" in instructions else "")
            return f"Why did you pick number {len(told)}?"

    history = [{"role": "assistant", "content": ASKS[0]}, {"role": "user", "content": SAID}]
    for _ in range(4):
        said = "".join([piece async for piece in deep.reply(Coach(), history)])
        history += [{"role": "assistant", "content": said}, {"role": "user", "content": SAID}]
    assert told[:2] == ["", ""] and told[2].startswith("something that went wrong")


def test_advice_that_only_repeats_them_is_replaced():
    found = read_findings(f"steps | partly | {SAID} | {SAID}\nresult | partly | {SAID} | -", ["steps", "result"], [SAID])
    assert [f.add for f in found] == ["Say what you would do first, next and last.", "Say what changed in the end, and how you know."]


async def test_it_asks_nothing_more_after_their_own_question():
    class Coach:
        async def line(self, *_):
            return "Teams are often small. What else would you like to know?"

    history = [{"role": "assistant", "content": CLOSING}, {"role": "user", "content": "How big is the team?"}]
    said = "".join([piece async for piece in interview().reply(Coach(), history)])
    assert said == f"Teams are often small. {REPORT_NEXT} {GOODBYE}"
