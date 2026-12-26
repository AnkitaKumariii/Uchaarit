"""The first 90 seconds: one easy question, one thing to say better, a second try, then both tries to hear.

A new visitor feels it work before anything else is asked of them. After it, the usual conversation goes on.
"""

from dataclasses import dataclass

from .delivery import Delivery
from .fixes import Fix

HELLO = "Hi, I'm your English coach. Take your time, I'll wait."
LISTEN = "Now listen to yourself, before and after."
CARRY_ON = "That is how we practise, one small step at a time. Let's keep talking."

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


def before_listening(reaction: str, first: Delivery | None, second: Delivery | None) -> str:
    """What the coach says before they hear both tries. With no word times there is no recording to play."""
    return f"{reaction or 'Thank you.'} {LISTEN if first and second else ''}".strip()


def after_listening(fix: Fix | None, fixed: bool | None, first: Delivery | None, second: Delivery | None) -> str:
    """What changed, then what happens next. Only what is true, so fewer pauses are counted."""
    said = []
    if fix and fixed:
        said.append(
            f"The first time, you said: {fix.said}. The second time, you said: {fix.better}."
            if fix.said
            else "Your second answer was a fuller one."
        )
    elif fix and fixed is False:
        said.append(f"The part to practise is: {fix.better}.")
    if first and second and second.long_pauses < first.long_pauses:
        said.append(f"Your long pauses went from {first.long_pauses} to {second.long_pauses or 'none'}.")
    return " ".join([*said, CARRY_ON])
