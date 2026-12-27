"""Learners put a mistake right themselves before they hear the answer, because people learn more that way.

The coach says back what they said and asks for a better way. If that does not work, it offers a choice of two.
Only then does it give the answer. The words are fixed, so the coach cannot give the answer away by accident.
"""

import re
from dataclasses import dataclass

from .fixes import Fix, plain

# Ways to say each thing, because learners hear these more often than anything else. {said} is their sentence with the mistake in it.
ASKS = (
    "Let's fix one thing. You said: {said}. How would you say that better?",
    "Before we go on, look at this part: {said}. What would you change?",
    "One part needs a little work: {said}. How should you say it?",
    "I noticed something. You said: {said}. What is a better way to say it?",
    "Let's stop here for a moment: {said}. How would you correct that?",
    "Quick challenge. There is a mistake in this: {said}. Can you fix it?",
    "Your turn to be the teacher. A student says: {said}. What should they say?",
    "Think about this part again: {said}. What is the right way?",
    "There is one thing to change here: {said}. Try it again.",
    "Can you spot the mistake? You said: {said}. Say it the right way.",
)
CHOICES = (
    "Which one sounds right?",
    "Here are two ways. Which is correct?",
    "Let me help. Which of these is right?",
    "Pick the better one.",
    "Listen to both, then choose.",
)
FIXED = (
    "That's it",
    "Exactly",
    "Yes, well done",
    "You got it",
    "Perfect",
    "Right, you found it yourself",
    "Spot on",
    "Good ear",
    "Yes, much better",
    "Correct",
)
CHOSEN = ("Yes, that's right", "Good choice", "Correct", "Yes, that's the one", "Well chosen")
TELLS = (
    "The better way is",
    "Here is the answer",
    "This is how to say it",
    "It should be",
    "The right words are",
)

_ORDER = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "last": 1}
_TOO_MANY_MISSING = 2  # Words.
_ENOUGH_NEW_WORDS = 6  # This many words that were not in the answer, and they are talking about something else.


@dataclass
class Nudge:
    """A mistake they are putting right now."""

    fix: Fix
    answer: str  # All of what they said.
    number: int
    choosing: bool = False  # They have been offered the choice of two.
    way: int = 0  # Which of the ways above to use. Any number.

    @property
    def words(self) -> str:
        return self._choice if self.choosing else self._one_of(ASKS).format(said=self.fix.sentence_before)

    @property
    def options(self) -> list[str]:
        """The right one is not always in the same place."""
        both = [self.fix.sentence, f"{self.fix.sentence_before}."]
        return both if self.number % 2 else both[::-1]

    @property
    def _choice(self) -> str:
        first, second = self.options
        return f"{self._one_of(CHOICES)} First: {first} Or second: {second}"

    def _one_of(self, ways: tuple[str, ...]) -> str:
        return ways[self.way % len(ways)]

    def picked(self, attempt: str) -> bool | None:
        """Did they say "the second one", and was it right? None if they said something else."""
        places = {_ORDER[word] for word in plain(attempt).split() if word in _ORDER}
        if not self.choosing or len(places) != 1 or len(attempt.split()) > 5:
            return None
        return self.options[places.pop()] == self.fix.sentence

    def talks_on(self, attempt: str) -> bool:
        """Did they leave the mistake and go on with something new?"""
        known = set(plain(f"{self.answer} {self.fix.better} {self.fix.aloud}").split())
        new = [word for word in plain(attempt).split() if word not in known]
        return len(new) >= _ENOUGH_NEW_WORDS

    def praise(self) -> str:
        return f"{self._one_of(CHOSEN if self.choosing else FIXED)}: {self.fix.sentence}"

    def tell(self) -> str:
        return f"{self._one_of(TELLS)}: {self.fix.sentence}"


def worth_asking(fix: Fix | None) -> bool:
    """Only a mistake with a good sentence to say, and one that can be heard. "Its" and "it's", or "everyday" and "every day", sound the same.

    When several words are missing, as in "yesterday market vegetable", they need the sentence and not a question."""
    if not fix or not fix.said or not fix.aloud or len(fix.better.split()) - len(fix.said.split()) >= _TOO_MANY_MISSING:
        return False
    return _sound(fix.said) != _sound(fix.better)


def _sound(words: str) -> str:
    return re.sub(r"[\W_]", "", words.lower())
