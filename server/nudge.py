"""Learners put a mistake right themselves before they hear the answer, because people learn more that way.

The coach says back what they said and asks for a better way. If that does not work, it offers a choice of two.
Only then does it give the answer. The words are fixed, so the coach cannot give the answer away by accident.
"""

import re
from dataclasses import dataclass

from .fixes import Fix, plain

FIXED = "That's it"
CHOSEN = "Yes, that's right"

_ORDER = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "last": 1}
_ENOUGH_NEW_WORDS = 6  # This many words that were not in the answer, and they are talking about something else.


@dataclass
class Nudge:
    """A mistake they are putting right now."""

    fix: Fix
    answer: str  # All of what they said.
    number: int
    choosing: bool = False  # They have been offered the choice of two.

    @property
    def words(self) -> str:
        return self._choice if self.choosing else f"Let's fix one thing. You said: {self.fix.said}. How would you say that better?"

    @property
    def options(self) -> list[str]:
        """The right one is not always in the same place."""
        both = [self.fix.better, self.fix.said]
        return both if self.number % 2 else both[::-1]

    @property
    def _choice(self) -> str:
        first, second = self.options
        return f"Which one sounds right? First: {first}. Or second: {second}."

    def picked(self, attempt: str) -> bool | None:
        """Did they say "the second one", and was it right? None if they said something else."""
        places = {_ORDER[word] for word in plain(attempt).split() if word in _ORDER}
        if not self.choosing or len(places) != 1 or len(attempt.split()) > 5:
            return None
        return self.options[places.pop()] == self.fix.better

    def talks_on(self, attempt: str) -> bool:
        """Did they leave the mistake and go on with something new?"""
        known = set(plain(f"{self.answer} {self.fix.better} {self.fix.aloud}").split())
        new = [word for word in plain(attempt).split() if word not in known]
        return len(new) >= _ENOUGH_NEW_WORDS

    def praise(self) -> str:
        return f"{CHOSEN if self.choosing else FIXED}: {self.fix.better}."

    def tell(self) -> str:
        return f"The better way is: {self.fix.aloud or self.fix.better}."


def worth_asking(fix: Fix | None) -> bool:
    """Only a mistake that can be heard. "Its" and "it's", or "everyday" and "every day", sound the same."""
    return bool(fix and fix.said) and _sound(fix.said) != _sound(fix.better)


def _sound(words: str) -> str:
    return re.sub(r"[\W_]", "", words.lower())
