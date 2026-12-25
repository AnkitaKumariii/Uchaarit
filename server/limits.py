"""Limits for the public website, so that visitors cannot use up the Sarvam credits.

Both are off unless these are set (deploy.sh sets them online):
  CHAT_MINUTES   the longest one chat can be
  DAILY_MINUTES  how long everyone together can talk in one day, in Indian time
  USAGE_FILE     where today's total is kept, so that a restart does not reset it
"""

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .config import Settings

log = logging.getLogger(__name__)

INDIA = timezone(timedelta(hours=5, minutes=30))
SHORTEST_CHAT = 2 * 60  # With less time than this left today, a chat is not worth starting.

USED_UP = "That's all the practice time for today. Please come back tomorrow!"


def today_in_india() -> date:
    return datetime.now(INDIA).date()


class DailyLimit:
    """Shares out each day's talking time. Without a limit it lets every chat through."""

    def __init__(self, seconds: int | None = None, file: Path | None = None, today: Callable[[], date] = today_in_india):
        self._limit = seconds
        self._file = file
        self._today = today
        self._saving = asyncio.Lock()
        self._day = today()
        self._used = self._load()

    @asynccontextmanager
    async def chat(self, seconds: int) -> AsyncIterator[int]:
        """Gives the seconds this chat may last, 0 if today's time is used up.

        The whole time is taken at the start and the rest is given back at the end, so chats that
        run together cannot go over the limit, and neither can a crash.
        """
        if self._limit is None:
            yield seconds
            return
        self._start_new_day()
        day = self._day
        allowed = min(seconds, int(self._limit - self._used))
        if allowed < min(SHORTEST_CHAT, seconds):
            yield 0
            return
        self._used += allowed
        clock = asyncio.get_running_loop().time
        started = clock()
        try:
            await self._save()
            yield allowed
        finally:
            if self._day == day:
                self._used -= max(0.0, allowed - (clock() - started))
                await self._save()

    def _start_new_day(self) -> None:
        if self._day != self._today():
            self._day, self._used = self._today(), 0.0

    def _load(self) -> float:
        if not self._file or not self._file.exists():
            return 0.0
        saved = json.loads(self._file.read_text())
        return saved["seconds"] if saved["day"] == self._day.isoformat() else 0.0

    async def _save(self) -> None:
        if not self._file:
            return
        async with self._saving:
            text = json.dumps({"day": self._day.isoformat(), "seconds": round(self._used, 1)})
            try:  # In a thread, because online the file is in a storage bucket, which is slow.
                await asyncio.to_thread(self._file.write_text, text)
            except OSError as error:
                log.error("Could not save today's total: %s", error)


def from_environment() -> tuple[Settings, DailyLimit]:
    settings = Settings()
    if minutes := os.getenv("CHAT_MINUTES"):
        settings = replace(settings, max_session_seconds=int(minutes) * 60)
    daily = os.getenv("DAILY_MINUTES")
    file = os.getenv("USAGE_FILE")
    return settings, DailyLimit(int(daily) * 60 if daily else None, Path(file) if file else None)
