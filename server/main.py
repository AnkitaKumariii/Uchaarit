"""Run with: uvicorn server.main:app"""

import asyncio
import logging
import os
from dataclasses import replace
from functools import cache, partial
from pathlib import Path

import certifi
from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sarvamai import AsyncSarvamAI

from . import chatlog, cowork, extras, guide, pronunciation, registration, resume, topics
from .azure import Azure, Ear
from .bring_back import WELCOMES, Phrase, read_phrase
from .challenge_session import ChallengeSession
from .chat_report import practice
from .coach import OPENINGS
from .config import SPEEDS, Settings
from .deep_interview import DeepInterview
from .first_win import first_question
from .guide import Agent
from .interview import ROLES, Interview
from .keyterms import keyterms
from .level import LEVELS, USUAL
from .limits import Limits, Refused, from_environment
from .openings import Deck, new_subjects, opening, read_deck
from .questions import write_first_questions, write_questions
from .registration import CHALLENGES_DONE, DAY_DONE, Registration, same_site
from .resume_session import ResumeSession
from .scene import SCENES, scene_for
from .scene_session import SceneSession
from .session import Session

ROOT = Path(__file__).resolve().parent.parent
WEB_BUILD = ROOT / "web" / "dist"
WAIT_FOR_PHRASE = 5  # Seconds.


def create_app(
    client: AsyncSarvamAI,
    settings: Settings = Settings(),
    limits: Limits | None = None,
    people: Registration | None = None,
    gemini_key: str = "",
    azure: Azure | None = None,
    agent: Agent | None = None,
) -> FastAPI:
    limits = limits or Limits()
    ear = Ear(azure, settings) if azure else None
    app = FastAPI(title="Uchaarit", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(registration.routes(people))
    app.include_router(topics.routes(client, settings, gemini_key))
    app.include_router(pronunciation.routes(client, settings, ear))
    app.include_router(resume.routes(client, settings))
    app.include_router(extras.routes(client, settings))
    app.include_router(guide.routes(agent, settings))
    app.include_router(cowork.routes(client, settings))

    @app.websocket("/talk/{mode}")
    async def talk(browser: WebSocket, mode: str) -> None:
        # Other websites must not be able to open a session with your key.
        if not same_site(browser) or mode not in {*OPENINGS, *SCENES}:
            await browser.close(code=1008)
            return
        await browser.accept()
        account = await people.for_chat(browser) if people else None
        count = partial(people.count_chat, account) if account else None
        keep_report = partial(people.keep_report, account) if account else None  # Visitors only see theirs.
        try:
            if account and not account.chats_left:
                raise Refused(DAY_DONE)
            deep = mode == "interview" and "resume" in browser.query_params
            async with limits.chat(settings.resume_seconds if deep else settings.max_session_seconds) as seconds:
                deck = read_deck(browser.query_params.get("deck", ""))
                if mode in SCENES:
                    timed = replace(settings, max_session_seconds=seconds)
                    scene = scene_for(mode, deck, timed.last_question_at, browser.query_params.get("listener", ""))
                    terms = keyterms(account.name if account else "")
                    await SceneSession(
                        browser,
                        client,
                        timed,
                        scene,
                        on_first_answer=count,
                        keep_report=keep_report,
                        keyterms=terms,
                        level=chosen(browser, "level", LEVELS, USUAL),
                        speed=chosen(browser, "speed", SPEEDS, "normal"),
                        ear=ear,
                        sounds=browser.query_params.get("sounds", ""),
                    ).run()
                    return
                phrase = await phrase_from(browser, deck)
                theirs = await resume_from(browser)  # Always after the phrase.
                first = first_question(browser.query_params.get("first", ""), deck)
                subjects = new_subjects(deck) if mode == "everyday" else ""
                if not theirs:
                    seconds = min(seconds, settings.max_session_seconds)
                timed = replace(settings, max_session_seconds=seconds)
                needs = practice(await people.recent_reports(account), mode) if account else ""
                job = browser.query_params.get("role", "") if mode == "interview" else ""
                role = ROLES.get(job)
                level = chosen(browser, "level", LEVELS, USUAL)
                interview = None
                if role:
                    also = LEVELS[level].questions
                    # Google allows Gemini only for adults. People with an account said so when they signed in.
                    key = gemini_key if account or "adult" in browser.query_params else ""
                    if theirs:
                        asked = {"job": role.job, "subjects": role.subjects, "client": client, "settings": timed}
                        write = partial(write_first_questions, **asked, gemini_key=key, also=also)
                        await ResumeSession(
                            browser,
                            client,
                            timed,
                            DeepInterview(role, theirs, write, seconds),
                            on_first_answer=count,
                            keep_report=keep_report,
                            keyterms=keyterms(account.name if account else "", job, theirs.names),
                            level=level,
                            speed=chosen(browser, "speed", SPEEDS, "normal"),
                            ear=ear,
                            sounds=browser.query_params.get("sounds", ""),
                        ).run()
                        return
                    write = partial(write_questions, role.job, role.field, role.subjects, client, timed, key, also=also)
                    interview = Interview(role, write, timed.last_question_at)
                await Session(
                    browser,
                    client,
                    timed,
                    mode,
                    opening(mode, deck, getting_questions=interview is not None),
                    phrase=phrase,
                    first=first,
                    on_first_answer=count,
                    interview=interview,
                    way=deck.used * 3,  # A few further on than in the last chat.
                    about=" ".join(filter(None, (needs, subjects))),
                    keep_report=keep_report,
                    keyterms=keyterms(account.name if account else "", job),
                    level=level,
                    speed=chosen(browser, "speed", SPEEDS, "normal"),
                    ear=ear,
                    sounds=browser.query_params.get("sounds", ""),
                ).run()
        except WebSocketDisconnect:
            pass  # They left before the chat began.
        except Refused as refused:
            await browser.send_json({"type": "ended", "message": str(refused)})
            await browser.close()

    @app.websocket("/challenge")
    async def challenge(browser: WebSocket) -> None:
        if not same_site(browser):
            await browser.close(code=1008)
            return
        await browser.accept()
        account = await people.for_chat(browser) if people else None
        count = partial(people.count_challenge, account) if account else None
        keep_report = partial(people.keep_report, account) if account else None
        try:
            if account and not account.challenges_left:
                await browser.send_json({"type": "problem", "text": CHALLENGES_DONE})
            else:
                whole_talk = partial(people.count_whole_talk, account) if account else None
                name = account.name if account else ""
                await ChallengeSession(browser, client, settings, limits, count, keep_report, name, whole_talk).run()
            await browser.close()
        except (WebSocketDisconnect, RuntimeError):
            pass  # They left.

    if WEB_BUILD.exists():
        app.mount("/", StaticFiles(directory=WEB_BUILD, html=True))
    return app


def moved_app(address: str) -> FastAPI:
    """Only sends visitors on to the website's new address, so that links to the old one keep working."""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.api_route("/{path:path}", methods=["GET", "HEAD"])
    async def moved(request: Request) -> RedirectResponse:
        return RedirectResponse(address.rstrip("/") + request.url.path)

    return app


def chosen(browser: WebSocket, setting: str, choices: dict, usual: str) -> str:
    choice = browser.query_params.get(setting, "")
    return choice if choice in choices else usual


async def phrase_from(browser: WebSocket, deck: Deck) -> Phrase | None:
    """A page with a phrase to practise says so in its address, then sends it first. The phrase itself is not
    in the address, because servers keep addresses in their logs."""
    sent = await sent_first(browser, "phrase")
    phrase = read_phrase(sent) if sent else None
    return phrase and replace(phrase, hello=deck.deal(WELCOMES))


async def resume_from(browser: WebSocket) -> resume.Resume | None:
    """The same for what we found in their resume."""
    sent = await sent_first(browser, "resume")
    return resume.read_resume(sent) if sent else None


async def sent_first(browser: WebSocket, name: str) -> str | None:
    if name not in browser.query_params:
        return None
    try:
        return await asyncio.wait_for(browser.receive_text(), WAIT_FOR_PHRASE)
    except (asyncio.TimeoutError, KeyError):  # Nothing came, or it was sound.
        return None


def load_client() -> AsyncSarvamAI:
    load_dotenv(ROOT / ".env")
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        raise SystemExit("No Sarvam key found. Copy .env.example to .env and paste your key in it.")
    # Python from python.org on a Mac has no list of trusted certificates, so secure
    # live connections fail. Point it at certifi's list. Checking stays on.
    if not os.getenv("SSL_CERT_FILE"):
        os.environ["SSL_CERT_FILE"] = certifi.where()
    return AsyncSarvamAI(api_subscription_key=key)


@cache  # uvicorn asks for the app more than once.
def _app() -> FastAPI:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    if os.getenv("CHAT_LOG"):
        print(f"Saving this log in {chatlog.turn_on().relative_to(ROOT)}")
    if address := os.getenv("MOVED_TO", "").strip():
        return moved_app(address)
    client = load_client()  # It also reads the .env file.
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    return create_app(
        client,
        *from_environment(),
        registration.from_environment(),
        gemini_key,
        pronunciation.from_environment(),
        guide.from_environment(),
    )


def __getattr__(name: str):
    """Build the app only when uvicorn asks for it, so tests need no key."""
    if name == "app":
        return _app()
    raise AttributeError(name)
