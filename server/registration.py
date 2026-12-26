"""Registering with Google, for people who want more than the free chats or want to keep their progress.

It is off unless these are set:
  GOOGLE_CLIENT_ID  from Google Cloud, says which website people sign in to
  DATABASE_URL      the address of the Postgres database, with its password
Set REGISTRATION=off to turn it off again. Everything is then open to everyone, with the limits in limits.py.

If the database is down, the website behaves as if registration were off, so people can still talk.
"""

import asyncio
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests
from google.oauth2 import id_token
from pydantic import BaseModel, Field, StringConstraints
from starlette.requests import HTTPConnection

from .accounts import CHALLENGES_A_DAY, CHATS_A_DAY, SIGNED_IN_DAYS, Account, Accounts, Unavailable
from .chat_report import RECENT, Report
from .new_year import LONGEST_NAME, offer

log = logging.getLogger(__name__)

FREE_CHATS = FREE_CHALLENGES = 3  # The page counts these, in web/src/freeChats.ts.
COOKIE = "session"
DAY_DONE = f"That's your {CHATS_A_DAY} chats for today. Please come back tomorrow!"
CHALLENGES_DONE = f"That's your {CHALLENGES_A_DAY} challenges for today. Please come back tomorrow!"
TRY_AGAIN = "That did not work. Please try again in a minute."


@dataclass(frozen=True)
class Person:
    google_id: str
    name: str
    email: str


@dataclass(frozen=True)
class Registration:
    client_id: str
    accounts: Accounts
    who: Callable[[str], Person]  # Reads Google's proof of who someone is, or raises ValueError.

    async def account(self, connection: HTTPConnection) -> Account | None:
        token = connection.cookies.get(COOKIE)
        return await self.accounts.find(token) if token else None

    async def for_chat(self, connection: HTTPConnection) -> Account | None:
        """Whose chat this is, or None for a visitor. Nobody is kept from talking because the database is down."""
        try:
            return await self.account(connection)
        except Unavailable as error:
            log.error("Could not look up the account: %s", error)
            return None

    async def count_chat(self, account: Account) -> None:
        try:
            await self.accounts.count_chat(account.google_id)
        except Unavailable as error:
            log.error("Could not count the chat: %s", error)

    async def count_challenge(self, account: Account) -> None:
        try:
            await self.accounts.count_challenge(account.google_id)
        except Unavailable as error:
            log.error("Could not count the challenge: %s", error)

    async def count_whole_talk(self, account: Account) -> dict | None:
        """For the New Year challenge. Returns how it is going, or None if they are not in it."""
        try:
            run = await self.accounts.add_new_year_day(account.google_id)
            return run and run.describe(self.accounts.today())
        except Unavailable as error:
            log.error("Could not count the day: %s", error)
            return None

    async def recent_reports(self, account: Account) -> list[Report]:
        try:
            return await self.accounts.reports(account.google_id, RECENT)
        except Unavailable as error:
            log.error("Could not read the reports: %s", error)
            return []

    async def keep_report(self, account: Account, report: Report) -> bool:
        try:
            await self.accounts.save_report(account.google_id, report)
            return True
        except Unavailable as error:
            log.error("Could not save the report: %s", error)
            return False


def google_says(client_id: str) -> Callable[[str], Person]:
    def who(credential: str) -> Person:
        try:
            claims = id_token.verify_oauth2_token(credential, requests.Request(), client_id, clock_skew_in_seconds=10)
        except GoogleAuthError as error:
            raise ValueError(str(error)) from error
        return Person(claims["sub"], claims.get("name") or claims["email"], claims["email"])

    return who


def from_environment() -> Registration | None:
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    database = os.getenv("DATABASE_URL", "").strip()
    if not client_id or not database or os.getenv("REGISTRATION", "").strip().lower() == "off":
        return None
    return Registration(client_id, Accounts(database), google_says(client_id))


def same_site(connection: HTTPConnection) -> bool:
    return urlparse(connection.headers.get("origin", "")).netloc == connection.headers.get("host")


Text = Annotated[str, Field(max_length=2000)]
Count = Annotated[int, Field(ge=0, le=1_000_000)]


class SavedPhrase(BaseModel):
    said: Text
    better: Text
    aloud: Text
    mode: Literal["everyday", "interview"]
    due: Count
    recalled: Count


class Progress(BaseModel):
    """What web/src/memory.ts remembers."""

    phrases: Annotated[list[SavedPhrase], Field(max_length=20)]
    streak: Count
    lastDay: Count
    days: Annotated[list[Count], Field(max_length=8)] = []


class Shoutout(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LONGEST_NAME)] | None  # None takes it back.


class SignIn(BaseModel):
    credential: str
    adult: Literal[True]


def routes(registration: Registration | None) -> APIRouter:
    router = APIRouter(prefix="/account")

    def describe(account: Account | None) -> dict:
        return {
            "registration": {
                "client_id": registration.client_id,
                "free_chats": FREE_CHATS,
                "free_challenges": FREE_CHALLENGES,
                "chats_a_day": CHATS_A_DAY,
                "challenges_a_day": CHALLENGES_A_DAY,
                "new_year": offer(registration.accounts.today()),
            },
            "account": account
            and {
                "name": account.name,
                "email": account.email,
                "chats_left": account.chats_left,
                "challenges_left": account.challenges_left,
                "progress": account.progress,
                "new_year": account.new_year and account.new_year.describe(registration.accounts.today()),
            },
        }

    @router.get("")
    async def look(request: Request, response: Response) -> dict:
        response.headers["Cache-Control"] = "no-store"
        off = {"registration": None, "account": None}
        if not registration:
            return off
        try:
            # Visitors need the database too, before we ask them to register.
            return describe(await registration.accounts.find(request.cookies.get(COOKIE, "")))
        except Unavailable as error:
            log.error("Registration is off, because the database is down: %s", error)
            return off

    if not registration:
        return router
    accounts = registration.accounts

    def from_our_page(request: Request) -> None:
        if not same_site(request):
            raise HTTPException(403)

    async def signed_in(request: Request) -> Account:
        try:
            account = await registration.account(request)
        except Unavailable as error:
            raise failed(error)
        if not account:
            raise HTTPException(401)
        return account

    def failed(error: Unavailable) -> HTTPException:
        log.error("The database is down: %s", error)
        return HTTPException(503, TRY_AGAIN)

    ours = [Depends(from_our_page)]
    SignedIn = Annotated[Account, Depends(signed_in)]

    @router.post("", dependencies=ours)
    async def sign_in(sent: SignIn, response: Response) -> dict:
        try:  # In a thread, because it asks Google for its current keys.
            person = await asyncio.to_thread(registration.who, sent.credential)
        except ValueError as error:
            log.warning("Google sign-in refused: %s", error)
            raise HTTPException(401, TRY_AGAIN)
        try:
            token = await accounts.sign_in(person.google_id, person.name, person.email)
            account = await accounts.find(token)
        except Unavailable as error:
            raise failed(error)
        response.set_cookie(
            COOKIE, token, max_age=SIGNED_IN_DAYS * 86_400, httponly=True, secure=True, samesite="lax"
        )
        return describe(account)

    @router.put("/progress", dependencies=ours, status_code=204)
    async def save_progress(progress: Progress, account: SignedIn) -> None:
        try:
            await accounts.save_progress(account.google_id, progress.model_dump())
        except Unavailable as error:
            raise failed(error)

    @router.post("/new-year", dependencies=ours, status_code=204)
    async def join_new_year(account: SignedIn) -> None:
        try:
            await accounts.join_new_year(account.google_id)
        except Unavailable as error:
            raise failed(error)

    @router.put("/new-year/shoutout", dependencies=ours, status_code=204)
    async def shoutout(sent: Shoutout, account: SignedIn) -> None:
        """Only for those who finished, and only with the name they chose. They can take it back."""
        if not account.new_year or not account.new_year.finished:
            raise HTTPException(409)
        try:
            await accounts.set_shoutout(account.google_id, sent.name)
        except Unavailable as error:
            raise failed(error)

    @router.get("/reports")
    async def reports(account: SignedIn, response: Response) -> list[Report]:
        response.headers["Cache-Control"] = "no-store"
        try:
            return await accounts.reports(account.google_id)
        except Unavailable as error:
            raise failed(error)

    @router.post("/reports", dependencies=ours, status_code=204)
    async def keep_report(report: Report, account: SignedIn) -> None:
        """A visitor's report, when they sign in to keep it. The server saves the later ones itself."""
        try:
            await accounts.save_report(account.google_id, report)
        except Unavailable as error:
            raise failed(error)

    @router.delete("/reports", dependencies=ours, status_code=204)
    async def delete_reports(account: SignedIn) -> None:
        try:
            await accounts.delete_reports(account.google_id)
        except Unavailable as error:
            raise failed(error)

    @router.post("/sign-out", dependencies=ours, status_code=204)
    async def sign_out(request: Request, response: Response) -> None:
        try:
            await accounts.sign_out(request.cookies.get(COOKIE, ""))
        except Unavailable as error:
            raise failed(error)
        response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")

    @router.delete("", dependencies=ours, status_code=204)
    async def delete(account: SignedIn, response: Response) -> None:
        try:
            await accounts.delete(account.google_id)
        except Unavailable as error:
            raise failed(error)
        response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")

    return router
