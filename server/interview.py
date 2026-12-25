"""A mock interview for one job: planned questions, one follow-up on each answer, and a proper ending.

Which question comes next is worked out from what has been said so far, and not counted here. The app sometimes
prepares a reply and throws it away, or takes an answer back, and a count would then be wrong.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .fixes import tidy

SAME_QUESTION = 0.6  # How many of its words the coach must have said for a question to count as asked.

WAIT = "Give me a moment while I get your next question ready."


@dataclass(frozen=True)
class Role:
    name: str
    job: str  # As in "an interview for ...".
    field: str  # As in "Why do you want to work in ...".
    subjects: tuple[str, ...]  # Three are picked for each interview, so that no two are the same.


# The page has a button for each, in web/src/Role.tsx.
ROLES = {
    "software": Role(
        "Software developer",
        "a software developer job",
        "software",
        ("finding a bug", "testing", "a project they built", "learning a new tool", "databases", "how a website loads",
         "working on code with others", "explaining something technical", "keeping users' data safe"),
    ),
    "data": Role(
        "Data analyst",
        "a data analyst job",
        "data",
        ("messy or missing data", "choosing a chart", "spreadsheets", "a number that looks wrong", "averages that mislead",
         "explaining a result to a manager", "a decision made with data", "SQL in plain words"),
    ),
    "sales": Role(
        "Sales",
        "a sales job",
        "sales",
        ("persuading someone", "a customer who says it costs too much", "missing a target", "hearing no many times",
         "finding new customers", "knowing a product well", "keeping a customer", "listening to what a customer needs"),
    ),
    "bank": Role(
        "Banking",
        "a job at a bank branch",
        "banking",
        ("a worried customer", "being careful with money", "KYC and why banks ask for it", "a suspicious payment",
         "a long queue", "savings and current accounts", "explaining a loan simply", "keeping a customer's details private"),
    ),
    "support": Role(
        "Customer support",
        "a customer support job",
        "customer support",
        ("an angry caller", "a problem they cannot solve", "staying calm", "explaining steps clearly", "several customers at once",
         "a customer who doesn't understand", "saying no politely", "a promise that was not kept"),
    ),
    "marketing": Role(
        "Marketing",
        "a marketing job",
        "marketing",
        ("a campaign they noticed", "social media", "knowing the audience", "a small budget", "a post that goes wrong",
         "measuring whether an idea worked", "writing for young people", "making a product stand out"),
    ),
    "hr": Role(
        "Human resources",
        "a human resources job",
        "human resources",
        ("two people who don't get along", "keeping a secret", "choosing between two candidates", "giving bad news",
         "welcoming someone new", "a complaint about a manager", "organising an event", "listening"),
    ),
    "accounts": Role(
        "Accounts and finance",
        "an accounts and finance job",
        "finance",
        ("accounts that do not match", "a tight deadline", "GST in plain words", "checking for mistakes", "profit and cash",
         "a bill that looks wrong", "being asked to hide something", "Excel or Tally"),
    ),
    "teacher": Role(
        "Teaching",
        "a school teaching job",
        "teaching",
        ("a student who is falling behind", "a noisy class", "explaining a hard idea simply", "a worried parent",
         "planning a lesson", "a shy student", "a lesson that did not work", "using a phone or computer in class"),
    ),
    "any": Role(
        "Any job",
        "a first job in an office, in any field",
        "an office",
        ("teamwork", "a mistake they learned from", "too much work", "learning something new", "a disagreement",
         "taking the lead", "helping someone", "being told they are wrong", "planning their time"),
    ),
}

_ABOUT = "The interview is for {job}."
_FOLLOW_UP = """
Now react in a few words, then ask one follow-up question about what they just said, as an interviewer for {job}
would: how they did it, what they did themselves, what came of it, or why. Do not start a new subject.
""".strip()
_NEXT = """
Now react in a few words, then {move}, in the same words:
{question}
Ask nothing else. The question may take you over 20 words. If they asked you something, answer that first in a few words.
""".strip()
_GOODBYE = """
The interview is over now. Thank them, name one thing they said that came across well, and wish them luck. Use at most
30 words. Praise only what they really said. If they asked you something, answer it briefly. Ask nothing.
""".strip()


class Interview:
    def __init__(self, role: Role, write: Callable[[], Awaitable[list[str]]], last_question_at: float):
        self.role = role
        self.about = _ABOUT.format(job=role.job)
        self.opening = (
            "Hello, thanks for coming in. Give me a moment to get your questions ready. "
            "While I do that, tell me a little about yourself."
        )
        self.finished = False  # The reply being prepared says goodbye.
        self._write = write
        self._last_question_at = last_question_at
        self._ends = float("inf")
        self._questions: list[str] = []
        self._ready = asyncio.Event()
        self._last = ""  # The question that was chosen to be the last.

    async def prepare(self, seconds: float) -> None:
        """Get the questions, while the learner answers the first one. The interview may last this many seconds."""
        self._ends = time.monotonic() + seconds
        try:
            self._questions = await self._write()
        finally:
            self._ready.set()

    def must_wait(self, history: list[dict]) -> bool:
        return not self._ready.is_set() and (self._ending or self._answered_since(history) > 0)

    @property
    def _ending(self) -> bool:
        return self._ends - time.monotonic() < self._last_question_at

    async def next_move(self, history: list[dict]) -> str:
        """What the coach should do about the answer it just got, which is not in the history yet."""
        self.finished = False
        since = self._answered_since(history)
        ending = self._ending
        if self._last and self._asked(self._last, history):
            self.finished = True
            return _GOODBYE
        if since == 0 and not ending:
            return _FOLLOW_UP.format(job=self.role.job)

        await self._ready.wait()
        left = [q for q in self._questions if not self._asked(q, history)]
        if not left:
            if ending:
                self.finished = True
                return _GOODBYE
            return _FOLLOW_UP.format(job=self.role.job)
        self._last = left[0] if ending or len(left) == 1 else ""
        move = "say that this is the last question, and ask it" if self._last else "ask this question"
        return _NEXT.format(move=move, question=left[0])

    def _answered_since(self, history: list[dict]) -> int:
        """How many answers they have given since the opening or the last planned question."""
        answers = 0
        for message in reversed(history):
            if message["role"] == "user":
                answers += 1
            elif any(_says(message["content"], question) for question in self._questions):
                break
        return answers

    @staticmethod
    def _asked(question: str, history: list[dict]) -> bool:
        return any(m["role"] == "assistant" and _says(m["content"], question) for m in history)


def _says(text: str, question: str) -> bool:
    """The model may change a word or two."""
    said, words = set(tidy(text).lower().split()), set(tidy(question).lower().split())
    return len(words & said) >= SAME_QUESTION * len(words)
