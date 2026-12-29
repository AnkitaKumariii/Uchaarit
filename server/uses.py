"""Counts how often something that costs credits was used today, for everyone together."""

from collections.abc import Callable
from datetime import date

from .limits import today_in_india


class Uses:
    def __init__(self, today: Callable[[], date] = today_in_india):
        self._today = today
        self._day: date | None = None
        self._used: dict[str, int] = {}

    def take(self, what: str, most: int) -> bool:
        """One more of these today. False, and not counted, when there were already this many."""
        if self._day != (day := self._today()):
            self._day, self._used = day, {}
        if self._used.get(what, 0) >= most:
            return False
        self._used[what] = self._used.get(what, 0) + 1
        return True
