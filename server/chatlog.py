"""The live log. `bash start.sh logs` prints every step of a chat and saves it in the results folder.

It is off otherwise, because it writes down what people say.
"""

import logging
import time
from array import array
from datetime import datetime
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"

_log = logging.getLogger("server.chat")


def turn_on(folder: Path = RESULTS) -> Path:
    folder.mkdir(exist_ok=True)
    path = folder / f"chat-{datetime.now():%d%b-%H%M%S}.log"
    logger = logging.getLogger("server")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in (logging.StreamHandler(), logging.FileHandler(path, encoding="utf-8")):
        handler.setFormatter(_Line())
        logger.addHandler(handler)
    return path


def is_on() -> bool:
    return _log.isEnabledFor(logging.INFO)


def note(who: str, what: str) -> None:
    _log.info("%-7s %s", who, " ".join(what.split()))


class _Line(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        now = datetime.fromtimestamp(record.created)
        text = record.getMessage()
        if record.levelno >= logging.WARNING:
            text = f"{'PROBLEM':<7} {text}"
        return f"{now:%H:%M:%S}.{now.microsecond // 100_000}  {text}"


class MicMeter:
    """Notes how loud the microphone is, and when its sound stops arriving."""

    EVERY = 5.0
    LATE = 0.5

    def __init__(self) -> None:
        self._loudest = 0
        self._last_block = self._last_note = time.monotonic()

    def add(self, audio: bytes) -> None:
        if not is_on():
            return
        now = time.monotonic()
        if now - self._last_block > self.LATE:
            note("MIC", f"no sound arrived from the browser for {now - self._last_block:.1f}s")
        self._last_block = now
        self._loudest = max(self._loudest, max(map(abs, array("h", audio)), default=0))
        if now - self._last_note >= self.EVERY:
            note("MIC", f"loudest in the last {now - self._last_note:.0f}s: {self._loudest / 327.68:.0f}%")
            self._loudest, self._last_note = 0, now
