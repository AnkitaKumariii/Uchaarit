"""The New Year challenge: one 45-second talk a day. Those who finish get a certificate, and can ask for a shoutout.

It is only for people with an account, because the days are counted here and not in the browser. Days are in Indian time.
To see who wants a shoutout, open the table new_year in the database: "shoutout" has the name to use, or is empty.
"""

from dataclasses import dataclass
from datetime import date

# The page has the first four too, in web/src/remembered.ts, for before this server has answered.
LENGTH = 21  # Days with a talk.
MISSES = 3  # Days they can miss on the way.
BEGINS = date(2027, 1, 1)
LAST_START = date(2027, 1, 31)
WHOLE_TALK = 0.9  # A day counts if they go on for this much of the 45 seconds.
LONGEST_NAME = 60


@dataclass(frozen=True)
class Run:
    """One person's challenge."""

    started: date  # The first day that can count.
    days: tuple[date, ...] = ()  # The days they talked on, oldest first.
    shoutout: str | None = None  # The name that we may post.

    @property
    def finished(self) -> bool:
        return len(self.days) >= LENGTH and self.missed(self.days[-1]) <= MISSES

    def missed(self, today: date) -> int:
        """Days without a talk before today."""
        return max(0, (today - self.started).days - sum(day < today for day in self.days))

    def over(self, today: date) -> bool:
        return not self.finished and self.missed(today) > MISSES

    def describe(self, today: date) -> dict:
        """For the page, see web/src/NewYear.tsx."""
        return {
            "state": "finished" if self.finished else "over" if self.over(today) else "on",
            "days": len(self.days),
            "today": today in self.days,
            "can_miss": max(0, MISSES - self.missed(today)),
            "starts_in": max(0, (self.started - today).days),
            "first": self.days[0].isoformat() if self.days else None,
            "last": self.days[-1].isoformat() if self.days else None,
            "shoutout": self.shoutout,
        }


def can_start(today: date) -> bool:
    return today <= LAST_START


def first_day(today: date) -> date:
    return max(today, BEGINS)


def offer(today: date) -> dict:
    """What the challenge is, for everyone. The page shows it to people who have not joined while it is open."""
    return {
        "open": can_start(today),
        "length": LENGTH,
        "misses": MISSES,
        "starts": first_day(today).isoformat(),
        "starts_in": (first_day(today) - today).days,
        "last_start": LAST_START.isoformat(),
    }
