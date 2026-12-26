"""The first 90 seconds: one easy question, one thing to say better, a second take, then both takes to hear.

A new visitor feels it work before anything else is asked of them. After it, the usual conversation goes on.
"""

from dataclasses import dataclass

from .delivery import Delivery
from .fixes import Fix

HELLO = "Hi, I'm your English coach. Take your time, I'll wait."
BOTH_TAKES = "Here are both of your takes."

ENOUGH_WORDS = 4  # A shorter answer with nothing to say better is not worth repeating.
MANY_PAUSES = 2


@dataclass(frozen=True)
class FirstQuestion:
    question: str
    starters: tuple[str, str]  # On screen from the start, so that nobody has to begin from nothing.
    about: str = ""  # For the questions that follow.

    @property
    def opening(self) -> str:
        return f"{HELLO} {self.question}"


# What they are preparing for. The page has a button for each, in web/src/Welcome.tsx.
FIRST_QUESTIONS = {
    "campus": FirstQuestion(
        "Tell me a little about yourself.",
        ("I'm studying...", "One thing I enjoy is..."),
        "They are in college and preparing for campus placements.",
    ),
    "first-job": FirstQuestion(
        "Tell me a little about yourself.",
        ("I finished my degree in...", "I'm good at..."),
        "They have finished studying and are looking for their first job.",
    ),
    "job-switch": FirstQuestion(
        "Tell me a little about yourself.",
        ("I work as...", "I'm looking for..."),
        "They are not new to work. They already have a job and want a new one, so ask about their work.",
    ),
    "everyday": FirstQuestion(
        "What do you like to do when you are free?",
        ("When I'm free, I like to...", "I enjoy it because..."),
    ),
}


def ask_for_second_take(fix: Fix | None, delivery: Delivery | None, reason: str = "") -> str:
    if fix:
        again = "whole answer again" if fix.said else "answer that way"
        return " ".join(filter(None, (fix.spoken(), reason, f"Now say your {again}.")))
    if delivery and delivery.long_pauses >= MANY_PAUSES:
        return "That was clear. Say it once more, and try to pause less."
    return "That was clear. Say it once more, and add one small detail."


def compare(reaction: str, first: Delivery | None, second: Delivery | None) -> str:
    """What the coach says before they hear both takes. Only what is true, so fewer pauses are counted."""
    fewer = ""
    if first and second and second.long_pauses < first.long_pauses:
        fewer = f"Your long pauses went from {first.long_pauses} to {second.long_pauses or 'none'}. "
    return f"{reaction or 'Thank you.'} {fewer}{BOTH_TAKES}"
