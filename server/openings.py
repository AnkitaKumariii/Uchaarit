"""Picks how a chat starts, so that it is not the same each time.

The page remembers only two numbers: how its cards were shuffled, and how many it has used. See web/src/deck.ts. So each
learner hears every question once before any comes back, and nothing about them is kept for it.
"""

import random
import re
from dataclasses import dataclass, field
from typing import TypeVar

from .opening_list import EVERYDAY, GETTING_QUESTIONS, HELLOS, INTERVIEW_HELLOS, INTRODUCE_YOURSELF, NO_WAIT

Card = TypeVar("Card")

HOW_MANY_OTHERS = 3

_NEW_SUBJECTS = """
Stay with the subject they are talking about. Only if they do not want it, or clearly have nothing more to say about it,
move on to one of these: {questions}
""".strip()


@dataclass(frozen=True)
class Deck:
    shuffle: int = field(default_factory=lambda: random.randrange(1_000_000))
    used: int = 0

    def deal(self, cards: tuple[Card, ...]) -> Card:
        """The next one. All the others have their turn before it comes back."""
        shuffled = random.Random(self.shuffle).sample(cards, len(cards))
        return shuffled[self.used % len(cards)]


def read_deck(sent: str) -> Deck:
    """What the page sent, such as "4821.17". A page that sent nothing usable gets a new one."""
    numbers = re.fullmatch(r"([0-9]{1,6})\.([0-9]{1,6})", sent)
    return Deck(int(numbers[1]), int(numbers[2])) if numbers else Deck()


def opening(mode: str, deck: Deck, getting_questions: bool = False) -> str:
    if mode == "interview":
        before = deck.deal(GETTING_QUESTIONS if getting_questions else NO_WAIT)
        return f"{deck.deal(INTERVIEW_HELLOS)} {before} {deck.deal(INTRODUCE_YOURSELF)}"
    return f"{deck.deal(HELLOS)} {deck.deal(EVERYDAY)}"


def new_subjects(deck: Deck) -> str:
    """For the chat model, which asks about the same few things when it has to find a subject itself."""
    others = [question for question in EVERYDAY if question != deck.deal(EVERYDAY)]
    return _NEW_SUBJECTS.format(questions=" ".join(random.sample(others, HOW_MANY_OTHERS)))
