"""Situations with other people: who speaks, in which voice, and how each one ends."""

from dataclasses import replace

import pytest

from server import scene_list as words
from server.care import MESSAGE
from server.coach import WAIT_FOR_LINE, Coach
from server.config import SPEEDS
from server.level import LEVELS
from server.openings import Deck
from server.scene import (
    DEV, ISHITA, LISTENERS, NEHA, ROHAN, ROUNDS_WITHOUT_THEM, SCENES, TURNS_EACH, Discussion, Project, Standup, exchanges, said, scene_for,
)
from server.scene_session import SCENE_OVER
from server.tests.test_conversation import DECK, SETTINGS, conversation

LAST_AT = SETTINGS.last_question_at
QUIET_ROOM = replace(SETTINGS, patience=replace(SETTINGS.patience, hint_before_answer=0.3))


async def answer(browser, after=0) -> int:
    """Speak when it is their turn. Returns where the log was."""
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return await browser.until(after=ready, type="answer")


def spoken(browser, after=0) -> list[tuple[str, str]]:
    """Who said what. Each line is sent twice, so only once here."""
    lines = [(m["name"], m["text"]) for m in browser.log[after:] if m["type"] == "coach"]
    return list(dict.fromkeys(lines))


def report_of(browser) -> dict:
    return next(m["report"] for m in browser.log if m["type"] == "report")


async def test_a_whole_standup():
    script = ["Yesterday I have went to the client.", "Today I will write the report.", "By noon, I think.", "I would call the client."]
    async with conversation(script, mode="standup") as (browser, sarvam):
        sarvam.missing = {"next", "in_the_way", "in_the_way_or_not"}
        at = await answer(browser)
        assert [name for name, _ in spoken(browser)][:3] == ["Neha", "Rohan", "Neha"]
        assert sarvam.voices[:3] == [NEHA.voice, ROHAN.voice, NEHA.voice]
        at = await browser.until(after=at, type="state", state="listening")
        assert spoken(browser, at - 5)[-1][1].endswith(Standup.asks["next"])

        sarvam.missing = set()
        at = await answer(browser, at)
        at = await browser.until(after=at, type="coach", name="Rohan", text="Good to hear. When can I use it?")
        at = await answer(browser, at)
        at = await browser.until(after=at, type="state", state="listening")
        assert any(spoken(browser)[-1][1].endswith(question) for question in words.HARD_QUESTIONS)
        at = await answer(browser, at)
        await browser.until(after=at, type="coach", name="Neha", text=words.STANDUP_OVER)
        await browser.until(type="ended", message=SCENE_OVER)

        name, last = spoken(browser)[-1]
        assert name == "Coach" and last.startswith("I liked how you gave a reason. Here is one thing to improve.")
        assert "I have went" in last and sarvam.voices[-1] == SETTINGS.voice
        report = report_of(browser)
        assert report["mode"] == "standup" and not any(m["mentioned"] for m in report["mistakes"]) and report["mistakes"]
        assert {p["name"] for p in report["situation"]["parts"]} == set(Standup.asks)


async def test_the_level_and_the_speed_count_for_everyone():
    async with conversation(["I agree, it helps people."], mode="discussion", level="beginner", speed="slow") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        slow = sarvam.voice_options["pace"]
        at = await answer(browser)
        await browser.until(after=at, type="state", state="listening")
        assert slow == pytest.approx(SPEEDS["slow"][0] * DEV.pace)
        prompts = [c["messages"][0]["content"] for c in sarvam.chats if "practice group discussion" in c["messages"][0]["content"]]
        assert prompts and all(prompt.endswith(LEVELS["beginner"].others) for prompt in prompts)


async def test_nobody_stops_them_to_correct_a_mistake():
    settings = replace(SETTINGS, ask_first=True)
    async with conversation(["Yesterday I have went to the client."], settings, mode="standup") as (browser, _):
        at = await answer(browser)
        await browser.until(after=at, type="fix")  # On the page.
        await browser.until(after=at, type="state", state="listening")
        assert not any(m["type"] == "nudge" for m in browser.log)
        assert "I went" not in " ".join(text for _, text in spoken(browser, at))


async def test_a_whole_discussion():
    script = ["I agree, because it saves time."] * (TURNS_EACH + 1)
    async with conversation(script, mode="discussion") as (browser, sarvam):
        await browser.until(type="scene", about=DECK.deal(words.DISCUSSION_TOPICS))
        at = 0
        for turn in range(1, TURNS_EACH):
            at = await answer(browser, at)
            start, at = at, await browser.until(after=at, type="state", state="listening")
            names = [name for name, _ in spoken(browser, start) if name]
            assert len(names) == (2 if turn % 2 == 0 else 1) == len(set(names)), names
            assert set(names) <= {"Rohan", "Ishita"}
        at = await answer(browser, at)
        at = await browser.until(after=at, type="coach", name="Dev", text=words.SUM_UP)
        at = await answer(browser, at)
        await browser.until(after=at, type="coach", text=words.DISCUSSION_OVER)
        await browser.until(type="ended", message=SCENE_OVER)
        parts = {p["name"]: p["there"] for p in report_of(browser)["situation"]["parts"]}
        assert parts["started"] and parts["summed_up"]
        assert {DEV.voice, ROHAN.voice, ISHITA.voice, SETTINGS.voice} == set(sarvam.voices)


async def test_a_discussion_goes_on_without_them_and_then_asks_them():
    async with conversation(["I think so too."], QUIET_ROOM, mode="discussion") as (browser, _):
        invited = None
        for _ in range(ROUNDS_WITHOUT_THEM + 1):
            invited = await browser.until(after=(invited or 0) + 1, type="state", state="listening")
        await browser.until(after=invited + 1, type="hint")  # Now it waits for them.
        said_so_far = spoken(browser)
        assert [name for name, _ in said_so_far][:4] == ["Dev", *[n for n, _ in said_so_far[1:3]], "Dev"]
        assert {n for n, _ in said_so_far[1:3]} == {"Rohan", "Ishita"} and said_so_far[3][1] in words.INVITES
        assert len(said_so_far) == 4


async def test_they_can_cut_in_between_two_speakers():
    async with conversation(["I agree with that.", "It helps people.", "Wait, that is not true."], mode="discussion") as (browser, _):
        at = await answer(browser)
        at = await answer(browser, at)
        browser.playback = 1.0
        at = await browser.until(after=at, type="coach")
        await browser.speak()
        await browser.until(after=at, type="interrupted")
        await browser.until(after=at, type="answer")


async def test_a_whole_project():
    script = ["I made a game."] * 7
    async with conversation(script, mode="project", listener="manager") as (browser, sarvam):
        sarvam.missing = {"result"}
        at = 0
        for wanted in (
            "A game, nice. Who plays it?",
            None,  # What is missing.
            "A game, nice. Who plays it?",
            f"{words.UNDERSTOOD} So, you made a game. {words.WHAT_IS_WRONG}",
            words.THIRTY_SECONDS,
        ):
            at = await answer(browser, at)
            start, at = at, await browser.until(after=at, type="state", state="listening")
            (line,) = spoken(browser, start)
            assert line[0] == "Neha" and (line[1] == wanted or not wanted and line[1].endswith(Project.asks["result"])), line
        at = await answer(browser, at)
        await browser.until(after=at, type="ended", message=SCENE_OVER)
        parts = {p["name"]: p["there"] for p in report_of(browser)["situation"]["parts"]}
        assert not parts["result"] and parts["own_part"]


async def test_after_distress_only_the_coach_is_there():
    async with conversation(["I want to end my life.", "Okay, I will call them."], mode="discussion") as (browser, sarvam):
        at = await answer(browser)
        at = await browser.until(after=at, type="coach", text=MESSAGE, name="")
        voices = len(sarvam.voices)
        at = await answer(browser, at)
        await browser.until(after=at, type="state", state="listening")
        assert set(sarvam.voices[voices:]) == {SETTINGS.voice}
        await browser.socket.send("end")
        await browser.until(type="ended")
        assert not any(m["type"] == "report" for m in browser.log)


async def test_when_the_models_are_down_it_still_goes_on():
    async with conversation(["I agree with that point."], mode="discussion", fail_chat=True) as (browser, _):
        at = await answer(browser)
        await browser.until(after=at, type="state", state="listening")
        assert spoken(browser, at)[-1][1]


async def test_a_short_chat_goes_to_the_end():
    settings = replace(SETTINGS, max_session_seconds=60)
    async with conversation(["I disagree with that.", "We all agree."], settings, mode="discussion") as (browser, _):
        at = await answer(browser)
        await browser.until(after=at, type="coach", text=words.SUM_UP)


async def test_an_answer_that_was_not_over_is_taken_back():
    settings = replace(SETTINGS, still_answering=5.0)
    async with conversation(["I disagree with that.", "Because it costs too much."], settings, mode="discussion") as (browser, _):
        at = await browser.until(type="state", state="listening")
        browser.playback = 1.0
        await browser.speak()
        at = await browser.until(after=at, type="coach")
        await browser.speak()
        await browser.until(after=at, type="interrupted", number=1)
        both = "I disagree with that. Because it costs too much."
        at = await browser.until(after=at, type="answer", number=1)
        assert browser.log[at]["take"]["text"] == both


def test_prism_does_not_see_what_the_others_did():
    history = [
        {"role": "assistant", "content": "Yesterday I finished the search page.", "name": "Rohan"},
        {"role": "assistant", "content": "Your turn.", "name": "Neha"},
        {"role": "user", "content": "I am waiting for the icons."},
    ]
    assert exchanges(history) == "Neha: Your turn.\nLearner: I am waiting for the icons."


def test_the_word_lists():
    assert len(set(words.DISCUSSION_TOPICS)) >= 40
    assert all(topic.endswith(".") and len(topic.split()) <= 15 for topic in words.DISCUSSION_TOPICS)
    assert all(hello.count("Rohan") <= 1 for hello in words.STANDUP_HELLOS)
    asked = (*words.HARD_QUESTIONS, *Standup.asks.values(), *Project.asks.values(), *(l.if_no_model for l in LISTENERS.values()))
    assert all(question.endswith("?") for question in asked)
    assert WAIT_FOR_LINE < 10


@pytest.mark.parametrize("mode", SCENES)
def test_every_scene_starts_differently(mode):
    openings = {tuple(line.text for line in scene_for(mode, Deck(3, used), LAST_AT, "expert").opening) for used in range(4)}
    assert len(openings) == 4


def test_an_unknown_listener_is_still_someone():
    assert scene_for("project", DECK, LAST_AT, "astronaut").opening[0].who in {l.who for l in LISTENERS.values()}
