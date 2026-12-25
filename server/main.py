"""Run with: uvicorn server.main:app"""

import logging
import os
from dataclasses import replace
from functools import cache
from pathlib import Path
from urllib.parse import urlparse

import certifi
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from sarvamai import AsyncSarvamAI

from . import chatlog
from .coach import OPENINGS
from .config import Settings
from .limits import USED_UP, DailyLimit, from_environment
from .session import Session

ROOT = Path(__file__).resolve().parent.parent
WEB_BUILD = ROOT / "web" / "dist"


def create_app(client: AsyncSarvamAI, settings: Settings = Settings(), daily: DailyLimit | None = None) -> FastAPI:
    daily = daily or DailyLimit()
    app = FastAPI(title="Uchaarit", docs_url=None, redoc_url=None, openapi_url=None)

    @app.websocket("/talk/{mode}")
    async def talk(browser: WebSocket, mode: str) -> None:
        # Other websites must not be able to open a session with your key.
        same_site = urlparse(browser.headers.get("origin", "")).netloc == browser.headers.get("host")
        if not same_site or mode not in OPENINGS:
            await browser.close(code=1008)
            return
        await browser.accept()
        async with daily.chat(settings.max_session_seconds) as seconds:
            if not seconds:
                await browser.send_json({"type": "ended", "message": USED_UP})
                await browser.close()
                return
            await Session(browser, client, replace(settings, max_session_seconds=seconds), mode).run()

    if WEB_BUILD.exists():
        app.mount("/", StaticFiles(directory=WEB_BUILD, html=True))
    return app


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
    return create_app(load_client(), *from_environment())


def __getattr__(name: str):
    """Build the app only when uvicorn asks for it, so tests need no key."""
    if name == "app":
        return _app()
    raise AttributeError(name)
