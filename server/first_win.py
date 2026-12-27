"""The first 90 seconds: one easy question, one thing to say better, a second try, then both tries to hear.

A new visitor feels it work before anything else is asked of them. After it, the usual conversation goes on.
"""

from dataclasses import dataclass, replace

from .delivery import Delivery
from .fixes import Fix
from .openings import Deck
from .second_try import MOVE_ON, Verdict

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
    hello: str = HELLO

    @property
    def opening(self) -> str:
        return f"{self.hello} {self.question}"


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
}
# For everyday English, any easy question will do.
EASY_QUESTIONS = (
    FirstQuestion("What do you like to do when you are free?", ("When I'm free, I like to...", "I enjoy it because...")),
    FirstQuestion("What did you do last weekend?", ("Last weekend, I...", "The best part was...")),
    FirstQuestion("What is your favourite food, and why?", ("My favourite food is...", "I like it because...")),
    FirstQuestion("What do you like about your town?", ("I live in...", "The best thing here is...")),
    FirstQuestion("Tell me about your best friend.", ("My best friend is...", "We met when...")),
    FirstQuestion("Which film or show do you love?", ("I love...", "It is about...")),
    FirstQuestion("What does a normal morning look like for you?", ("I wake up at...", "After that, I...")),
    FirstQuestion("Which place would you love to visit?", ("I would love to visit...", "I want to go there because...")),
    FirstQuestion("What did you enjoy doing as a child?", ("As a child, I...", "I remember...")),
    FirstQuestion("What was the best part of your week?", ("The best part was...", "It made me happy because...")),
)
HELLOS = (
    HELLO,
    "Hello! I'm your English coach. Think first if you like, there's no hurry.",
    "Hey, welcome! I'm your English coach. Mistakes are fine here, so just talk.",
    "Hi there! I'm your English coach. Speak at your own speed, and I'll listen.",
    "Welcome! I'm your English coach. Pause whenever you need to, I won't cut in.",
)


def first_question(goal: str, deck: Deck) -> FirstQuestion | None:
    """None if it is not one of the goals on the page."""
    question = deck.deal(EASY_QUESTIONS) if goal == "everyday" else FIRST_QUESTIONS.get(goal)
    return question and replace(question, hello=deck.deal(HELLOS))


def ask_for_second_take(fix: Fix | None, delivery: Delivery | None, reason: str = "") -> str:
    if fix:
        again = "whole answer again" if fix.said else "answer that way"
        return " ".join(filter(None, (fix.spoken(), reason, f"Now say your {again}.")))
    if delivery and delivery.long_pauses >= MANY_PAUSES:
        return "That was clear. Say it once more, and try to pause less."
    return "That was clear. Say it once more, and add one small detail."


def before_listening(reaction: str, first: Delivery | None, second: Delivery | None) -> str:
    """What the coach says before they hear both tries. With no word times there is no recording to play."""
    return f"{reaction} {LISTEN if first and second else ''}".strip()


def after_listening(verdict: Verdict, before: Fix | None, first: Delivery | None, second: Delivery | None) -> str:
    """What changed, then what happens next. Fewer pauses only count when the words were right."""
    if verdict.try_again:
        return f"{MOVE_ON} {CARRY_ON}"
    said = []
    if verdict.right and before:
        now = "you said it right, in your own words" if verdict.own_words else f"you said: {before.better}"
        said.append(
            f"The first time, you said: {before.said}. The second time, {now}."
            if before.said
            else "Your second answer was a better way to say it."
        )
    if verdict.right and first and second and second.long_pauses < first.long_pauses:
        said.append(f"Your long pauses went from {first.long_pauses} to {second.long_pauses or 'none'}.")
    return " ".join([*said, CARRY_ON])
