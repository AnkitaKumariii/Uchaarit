"""A mock interview: where the questions come from, and which one comes next."""

import json

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from server import questions
from server.config import Settings
from server.interview import GOODBYE, LAST_ONE, ROLES, WAIT, Interview
from server.main import create_app
from server.questions import ENOUGH, usable, write_questions
from server.session import INTERVIEW_OVER
from server.tests.fake_sarvam import QUESTIONS
from server.tests.test_conversation import SETTINGS, conversation, serve

SALES = ROLES["sales"]
FOLLOW_UP = "That sounds fun. What did you do there?"


async def answer(browser, after=0):
    ready = await browser.until(after=after, type="state", state="listening")
    await browser.speak()
    return ready


async def test_a_whole_interview():
    script = ["I finished my degree in Pune."] + ["I helped my uncle in his shop for two months."] * 6
    async with conversation(script, mode="interview", role="sales") as (browser, sarvam):
        ready = await answer(browser)
        ready = await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        for question in QUESTIONS[:-1]:
            ready = await answer(browser, after=ready)
            ready = await browser.until(after=ready, type="coach", text=f"I see. {question}")
            ready = await answer(browser, after=ready)
            ready = await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        ready = await answer(browser, after=ready)
        ready = await browser.until(after=ready, type="coach", text=f"I see. {LAST_ONE} {QUESTIONS[-1]}")
        assert len(talks(sarvam)) == len(QUESTIONS)  # The model only asks the follow-ups.
        assert all(SALES.job in talk for talk in talks(sarvam))
        await answer(browser, after=ready)
        goodbye = await browser.until(after=ready, type="coach", text=f"I see. {GOODBYE}")
        await browser.until(after=goodbye, type="ended", message=INTERVIEW_OVER)


async def test_the_coach_asks_for_a_moment_when_the_questions_are_late():
    script = ["I finished my degree in Pune.", "I liked the maths part of it."]
    async with conversation(script, mode="interview", role="sales", questions_delay=3.0) as (browser, _):
        ready = await answer(browser)
        ready = await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        await answer(browser, after=ready)
        await browser.until(after=ready, type="coach", text=f"{WAIT} I see. {QUESTIONS[0]}")


async def test_a_short_interview_goes_straight_to_the_last_question():
    settings = Settings(silence_ms=200, patience=SETTINGS.patience, max_session_seconds=60)
    async with conversation(["I am from Pune."], settings, mode="interview", role="sales") as (browser, _):
        ready = await answer(browser)
        await browser.until(after=ready, type="coach", text=f"I see. {LAST_ONE} {QUESTIONS[0]}")


@pytest.mark.parametrize("mode, role", [("interview", "astronaut"), ("everyday", "sales"), ("interview", None)])
async def test_without_a_known_job_it_is_the_usual_chat(mode, role):
    async with conversation(["I am from Pune."], mode=mode, role=role) as (browser, sarvam):
        ready = await answer(browser)
        await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        assert SALES.job not in talks(sarvam)[-1]
        assert not any(c["messages"][0]["content"].startswith("You prepare") for c in sarvam.chats)


def talks(sarvam) -> list[str]:
    return [chat["messages"][0]["content"] for chat in sarvam.chats if chat.get("stream")]


async def test_a_reply_that_was_thrown_away_changes_nothing():
    async def write():
        return QUESTIONS

    interview = Interview(SALES, write, last_question_at=100)
    await interview.prepare(300)
    history = [{"role": "assistant", "content": "Tell me about yourself."}]
    first = await interview.next_move(history)
    assert first == await interview.next_move(history)
    history += [{"role": "user", "content": "I am from Pune."}, {"role": "assistant", "content": FOLLOW_UP}]
    asked = await interview.next_move(history)
    assert asked.says == QUESTIONS[0] and asked == await interview.next_move(history)
    assert first == await interview.next_move(history[:1])  # The answer was not over, so it was taken back.


# --- Where the questions come from -----------------------------------------


@pytest.fixture
def gemini(monkeypatch):
    """A stand-in, with what it was sent."""
    app = FastAPI()
    app.state.asked, app.state.status = [], 200
    app.state.questions = ["What makes a customer trust a seller?", *QUESTIONS]

    @app.post("/interactions")
    async def interactions(request: Request):
        app.state.asked.append((request.headers["x-goog-api-key"], await request.json()))
        text = json.dumps({"questions": app.state.questions})
        steps = [{"type": "thought"}, {"type": "model_output", "content": [{"type": "text", "text": text}]}]
        return JSONResponse({"status": "completed", "steps": steps}, status_code=app.state.status)

    async def use():
        server = serve(app)
        port = await server.__aenter__()
        monkeypatch.setattr(questions, "GEMINI", f"http://127.0.0.1:{port}/interactions")
        return app.state, server

    return use


class NoSarvam:
    class chat:
        @staticmethod
        async def completions(**_):
            raise RuntimeError("down")


async def ask(key: str) -> list[str]:
    return await write_questions(SALES.job, SALES.field, SALES.subjects, NoSarvam(), Settings(), key)


async def test_gemini_gets_only_the_job(gemini):
    state, server = await gemini()
    try:
        assert await ask("key") == state.questions
        (key, sent), = state.asked
        assert key == "key" and SALES.job in sent["input"] and sent["store"] is False
        assert "key" not in json.dumps(sent)
    finally:
        await server.__aexit__(None, None, None)


@pytest.mark.parametrize("status, written", [(429, QUESTIONS), (200, ["Too short?"])])
async def test_there_are_always_questions(gemini, status, written, caplog):
    state, server = await gemini()
    state.status, state.questions = status, written
    try:
        found = await ask("secret-key")
    finally:
        await server.__aexit__(None, None, None)
    assert found[0] == "Why do you want to work in sales?" and len(usable(found)) >= ENOUGH
    assert "secret-key" not in caplog.text


@pytest.mark.parametrize("adult", [True, False])
async def test_gemini_is_only_for_adults(gemini, adult):
    """In the interview, and for a subject they type for the 45-second challenge."""
    state, server = await gemini()
    try:
        async with conversation(["I am from Pune."], mode="interview", role="sales", adult=adult, gemini_key="key") as (browser, _):
            ready = await answer(browser)
            await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        assert bool(state.asked) == adult

        state.asked.clear()
        transport = httpx.ASGITransport(create_app(None, Settings(), gemini_key="key"))
        async with httpx.AsyncClient(transport=transport, base_url="https://coach.test", headers={"Origin": "https://coach.test"}) as page:
            wanted = {"area": "nursing", "level": "easy", "adult": adult}
            assert (await page.post("/topics", json=wanted)).status_code == 200
        assert bool(state.asked) == adult
    finally:
        await server.__aexit__(None, None, None)


async def test_without_a_key_gemini_is_not_asked(gemini):
    state, server = await gemini()
    try:
        await ask("")
        assert not state.asked
    finally:
        await server.__aexit__(None, None, None)


def test_only_questions_that_sound_right_are_kept():
    written = ["Here are the questions:", "1. **What would you do if a customer shouted?**", "Why?", "", "- Tell me about a time you"]
    assert usable(written) == ["What would you do if a customer shouted?"]


def test_every_job_has_enough_subjects():
    assert all(len(role.subjects) >= 5 for role in ROLES.values())
