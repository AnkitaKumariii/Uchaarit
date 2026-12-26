"""Situations to practise in: a daily standup, a group discussion, and explaining a project.

Other people take part here, each with a voice of their own. What happens next is worked out from what has been said so
far, and not counted here, because an answer is sometimes taken back. As in interview.py, the app itself says every
planned question and the goodbye. The model only writes what depends on the learner's words.

Nobody corrects the learner's English in the middle. The corrections are on the page, and the coach says one at the end.
"""

from __future__ import annotations

import logging
import random
import re
import time
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from . import scene_list as words
from .openings import Deck

if TYPE_CHECKING:
    from .coach import Coach

log = logging.getLogger(__name__)

Question = tuple[str, str, str]  # For Prism: the question, when it is yes, and when it is no.
LEARNER = "Learner"


@dataclass(frozen=True)
class Person:
    name: str
    voice: str = ""  # Empty for the coach's own.
    pace: float = 0.95  # Next to the speed that the learner chose for the coach.


# Four of Bulbul's voices, two of men and two of women, so that nobody sounds like the coach or like each other.
ROHAN = Person("Rohan", "rohan_en_recovery")
ISHITA = Person("Ishita", "ishita_en_social")
DEV = Person("Dev", "dev_en_conversational", pace=0.9)
NEHA = Person("Neha", "neha_en_customer")
COACH = Person("Coach")


@dataclass(frozen=True)
class Line:
    who: Person
    text: str
    is_last: bool = False  # The chat ends after it.


class Scene(ABC):
    mode: str
    setting: str  # For the coach's own prompts, such as the one for the report.
    about: str = ""  # Shown on the page the whole time, and in the report.
    over: str  # The last words of the situation itself. The coach speaks after them.
    parts: dict[str, Question]  # What a good one has. The page names them in web/src/situations.ts.
    opening: tuple[Line, ...]

    def __init__(self, last_question_at: float):
        self._last_question_at = last_question_at
        self._ends = float("inf")

    def begin(self, seconds: float) -> None:
        self._ends = time.monotonic() + seconds

    @property
    def ending(self) -> bool:
        return self._ends - time.monotonic() < self._last_question_at

    @abstractmethod
    def next_lines(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        """What the others say, now that the learner has spoken. The history ends with the learner's words."""

    def goes_on(self, history: list[dict]) -> bool:
        """Do the others talk on when the learner stays silent?"""
        return False

    async def lines_without_them(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        return
        yield

    async def done(self, coach: Coach, history: list[dict]) -> dict[str, bool]:
        """Which parts of a good one the learner had, for the report."""
        chances = await coach.chances(self.state(exchanges(history)), self.parts)
        words = " ".join(m["content"] for m in history if m["role"] == "user")
        return self.there(chances, coach.sure_it_is_there, words)

    def state(self, conversation: str) -> dict[str, str]:
        """For Prism. Without the topic, it could not tell which side "I think it is good" is on."""
        return {"conversation": conversation} | ({"topic": self.about} if self.about else {})

    def there(self, chances: dict[str, float], enough: float, learner_said: str) -> dict[str, bool]:
        return {part: chance >= enough for part, chance in chances.items()}

    async def _missing(self, coach: Coach, history: list[dict]) -> list[str]:
        try:
            found = await self.done(coach, history)
        except Exception as error:  # Better to ask nothing extra than to ask for what they have said.
            log.warning("Could not check what is missing (%s).", type(error).__name__)
            return []
        return [part for part, there in found.items() if not there]


# --- Daily standup ----------------------------------------------------------

_TEAMMATE = """
You are Rohan, in a short daily standup at work. You get the standup so far. The learner is your teammate and has just
spoken. Write only what you say to them next, aloud.

- First react to one thing they said, in at most 6 words. Then ask one short question about that same thing: something a
  teammate needs to know, such as when you can use it, what they need, or how you can help.
- At most 22 words in all, in simple, standard spoken English.
- Never invent facts about their work, and never ask what they have already said.
- Do not correct their English or talk about it. Do not praise them.

Reply with your words alone, without your name.
""".strip()


class Standup(Scene):
    mode = "standup"
    setting = "Setting: a daily standup, where each person at work tells the team how their work is going"
    over = words.STANDUP_OVER
    parts = {
        "finished": (
            "In conversation, does the learner say what work they have done?",
            "the learner names something they did, finished or worked on",
            "the learner names no work that is already done",
        ),
        "next": (
            "In conversation, does the learner say what they will do next?",
            "the learner names something they are doing today or will do",
            "the learner only talks about what is already done, or about problems",
        ),
        "in_the_way": (
            "In conversation, does the learner mention a problem with their work?",
            "something is missing, late, broken or not working, someone does not answer, or the learner waits or needs help",
            "the learner mentions no problem, and nothing that they wait for",
        ),
        # Asked apart, because Prism was unsure about one question that had both.
        "in_the_way_or_not": (
            "In conversation, does the learner say that they have no problem?",
            "the learner says that nothing is in their way, or answers no when asked about problems",
            "the learner does not say that all is fine",
        ),
    }
    asks = {
        "finished": "What have you finished since yesterday?",
        "next": "And what are you doing today?",
        "in_the_way": "What could get in your way?",
    }

    def __init__(self, last_question_at: float, deck: Deck):
        super().__init__(last_question_at)
        self.opening = (
            Line(NEHA, f"{deck.deal(words.STANDUP_HELLOS)} Rohan, you first."),
            Line(ROHAN, deck.deal(words.UPDATES)),
            Line(NEHA, deck.deal(words.YOUR_TURN)),
        )
        self._hard_question = deck.deal(words.HARD_QUESTIONS)
        self._deck = deck

    def there(self, chances: dict[str, float], enough: float, learner_said: str) -> dict[str, bool]:
        found = super().there(chances, enough, learner_said)
        nothing_is = found.pop("in_the_way_or_not")
        return found | {"in_the_way": found["in_the_way"] or nothing_is}

    async def next_lines(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        got_it = _next(words.GOT_IT, self._deck, history)
        if said(self.over, history) or said(self._hard_question, history):
            yield Line(NEHA, self.over)
            return
        if not self.ending:
            for part in await self._missing(coach, history):
                if not said(self.asks[part], history):
                    yield Line(NEHA, f"{got_it} {self.asks[part]}")
                    return
            if not any(m.get("name") == ROHAN.name for m in after_first_answer(history)):
                if line := await coach.line(_TEAMMATE, transcript(history), ROHAN.name):
                    yield Line(ROHAN, line)
                    return
        yield Line(NEHA, f"{got_it} {self._hard_question}")


# --- Group discussion --------------------------------------------------------

_STUDENT = """
You are {name}, one of three students in a practice group discussion. The topic is: {topic}
You {side} with the topic, and you keep to that side the whole time. You get the discussion so far. Write only what you
say next, aloud.

{task}
This time, look for a point about {angle}. If none truly helps your side, use another.

- One or two whole, correct sentences, at most 28 words in all, in simple, standard spoken English.
- Your point must be a new one. Look at what everyone has already said, and never say any of it again.
- Never begin with "you said", "you make", "I agree" or "that's". Never say that someone said a thing they did not say.
- Talk to the person you answer, not about them. Be polite, above all when you disagree.
- Never give a number, a study, a news story, or the name of a company or a famous person.
- Do not talk about anyone's English. Do not lead the discussion or sum it up.

Reply with your words alone, without your name.
""".strip()
_START = "Nobody has spoken yet, so you start. Say which side you are on, and give one reason."
_ANSWER = (
    "The learner has just spoken. If what they said goes against your side, say why you see it differently. If it helps "
    "your side, add to it."
)
_ANSWER_AND_ASK = (
    "The learner has just spoken. Answer them in one sentence, from your side. Then end with one short question that asks "
    "what they think about the point you have just made. The question starts with what, how or why, and comes last."
)
_REPLY_TO_OTHER = "{other} has just spoken, and is on the other side. Answer {other} from your side. Do not ask a question."
# One for each thing that Rohan and Ishita say, in a new order each time. Without them, the two said the same few points.
ANGLES = (
    "money", "time", "health", "families", "friends", "finding a job", "what is fair to everyone", "people in small towns", "people who are shy",
    "making mistakes", "what happens years later", "a normal day", "people who need more help", "having fun", "being responsible",
)
_CAN_ONLY_NOD = "I see it a little differently, but that is a fair point."  # When the model does not answer.
_CAN_ONLY_START = "Let me start, then. I can see good reasons on both sides here."

TURNS_EACH = 5  # After this many of the learner's turns, they are asked to sum up.
ROUNDS_WITHOUT_THEM = 2


class Discussion(Scene):
    mode = "discussion"
    setting = "Setting: a group discussion with other students, as colleges and companies hold them before interviews"
    over = words.DISCUSSION_OVER
    parts = {
        "side": (
            "In conversation, does the learner take a clear side on the topic?",
            "it is clear whether the learner agrees or disagrees with the topic, or when each side is right",
            "the learner never says what they think about the topic",
        ),
        "reason": (
            "In conversation, does the learner back a view with a reason or an example?",
            "the learner gives a reason, or an example from life, for something they think",
            "the learner only says that they agree or disagree, or states a view with nothing behind it",
        ),
        "answered": (
            "In conversation, does the learner respond to another student's own argument?",
            "another student gave a reason or an opinion, and the learner agrees with it, disagrees with it or adds to it",
            "the learner only agrees or disagrees with the topic itself, or only gives their own points",
        ),
    }
    SUMMED_UP: Question = (
        "The learner was asked to sum up a group discussion. Does their summary include what other people said?",
        "summary names at least one point or side that is not only the learner's own view",
        "summary only repeats the learner's own view, or is not a summary",
    )

    def __init__(self, last_question_at: float, deck: Deck):
        super().__init__(last_question_at)
        self.about = deck.deal(words.DISCUSSION_TOPICS)
        self._deck = deck
        self._angles = random.sample(ANGLES, len(ANGLES))
        self._sides = dict(zip((ROHAN, ISHITA), random.sample(("agree", "disagree"), 2)))
        self.opening = (
            Line(DEV, f"{deck.deal(words.DISCUSSION_HELLOS)} Here is our topic. {self.about} {words.RULES}"),
        )

    async def next_lines(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        if said(words.SUM_UP, history):
            yield Line(DEV, self.over)
            return
        turns = sum(m["role"] == "user" for m in history)
        if turns >= TURNS_EACH or self.ending:
            yield Line(DEV, words.SUM_UP)
            return
        first, second = self._next_to_speak(history)
        # One of them answers and asks, or both talk and the learner has to come in, as in a real discussion.
        both = turns % 2 == 0
        line = await self._speaks(coach, first, history, _ANSWER if both else _ANSWER_AND_ASK)
        yield line
        if both:
            so_far = [*history, remembered(line)]
            yield await self._speaks(coach, second, so_far, _REPLY_TO_OTHER.format(other=first.name))

    def goes_on(self, history: list[dict]) -> bool:
        """A discussion does not wait for anyone. After two rounds, Dev asks the learner by name, and then it waits."""
        return not said(words.SUM_UP, history) and not any(said(invite, since_learner(history)) for invite in words.INVITES)

    async def lines_without_them(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        others = [m for m in since_learner(history) if m.get("name") in (ROHAN.name, ISHITA.name)]
        if self.ending:
            yield Line(DEV, words.SUM_UP)
        elif len(others) >= ROUNDS_WITHOUT_THEM:
            yield Line(DEV, _next(words.INVITES, self._deck, history))
        else:
            speaker, other = self._next_to_speak(history)
            started = any(m.get("name") == other.name for m in history)
            yield await self._speaks(coach, speaker, history, _REPLY_TO_OTHER.format(other=other.name) if started else _START)

    async def done(self, coach: Coach, history: list[dict]) -> dict[str, bool]:
        before = [m for m in history if m.get("name") in (ROHAN.name, ISHITA.name) or m["role"] == "user"]
        found = {"started": bool(before) and before[0]["role"] == "user", **await super().done(coach, history)}
        asked = next((i for i, m in enumerate(history) if words.SUM_UP in m["content"]), None)
        if asked is not None and (summary := " ".join(m["content"] for m in history[asked:] if m["role"] == "user")):
            state = {"discussion": transcript(history[:asked]), "summary": summary}
            chances = await coach.chances(state, {"summed_up": self.SUMMED_UP})
            found["summed_up"] = chances["summed_up"] >= coach.sure_it_is_there
        return found

    def _next_to_speak(self, history: list[dict]) -> tuple[Person, Person]:
        """The one who has been quiet for longer goes first."""
        last = next((m["name"] for m in reversed(history) if m.get("name") in (ROHAN.name, ISHITA.name)), "")
        both = tuple(self._sides)
        return both if last != both[0].name else both[::-1]

    async def _speaks(self, coach: Coach, who: Person, history: list[dict], task: str) -> Line:
        points = sum(m.get("name") in (ROHAN.name, ISHITA.name) for m in history)
        angle = self._angles[points % len(self._angles)]
        prompt = _STUDENT.format(name=who.name, topic=self.about, side=self._sides[who], task=task, angle=angle)
        line = await coach.line(prompt, transcript(history), who.name)
        return Line(who, line or (_CAN_ONLY_START if task == _START else _CAN_ONLY_NOD))


# --- Explaining a project ----------------------------------------------------


@dataclass(frozen=True)
class Listener:
    who: Person
    hellos: tuple[str, ...]
    manner: str
    if_no_model: str


# The page has a button for each, in web/src/situations.ts.
LISTENERS = {
    "newcomer": Listener(
        ISHITA,
        words.NEWCOMER_HELLOS,
        "You know nothing about their field. If they used a word that only people in the field know, ask what it means in "
        "simple words. If not, ask about something that you still cannot imagine.",
        "Which part of that would you explain with an example from daily life?",
    ),
    "expert": Listener(
        DEV,
        words.EXPERT_HELLOS,
        "You know their field well. Ask why they chose to do something this way, what was hard about it, or what they would "
        "change now.",
        "What was the hardest decision you had to make there?",
    ),
    "manager": Listener(
        NEHA,
        words.MANAGER_HELLOS,
        "You are a busy manager. Ask what it changes for the people who use it, what it needs, or what happens next.",
        "What does that change for the people who use it?",
    ),
}

_LISTENER = """
You are {name}, and the learner is explaining a project to you, aloud. {manner}
You get the conversation so far. Write only what you say next.

- First react to what they just said in at most 6 words. Then ask one short question about it.
- At most 22 words in all, in simple, standard spoken English.
- Never ask what they have already told you. Never say anything about their project that they did not tell you.
- Do not correct their English or talk about it. Do not praise them.

Reply with your words alone, without your name.
""".strip()
_SAY_IT_BACK = """
Someone explained a project. You get the conversation. Say the project back to them, so that they can hear what a
listener understood.

- One or two sentences, at most 35 words in all, starting with: So, you
- Only what the learner said. Never add, guess or improve anything. If something was not clear, leave it out.
- Simple, standard spoken English. Do not ask anything, and do not praise them.

Reply with these sentences alone.
""".strip()

ANSWERS_BEFORE_CHECK = 4


class Project(Scene):
    mode = "project"
    setting = "Setting: explaining a project of their own to someone who has not seen it"
    over = words.PROJECT_OVER
    parts = {
        "purpose": (
            "In conversation, does the learner say what the project is for?",
            "the learner says who the project is for, what problem it solves or why it was done",
            "the learner only says what it is or how it was made",
        ),
        "own_part": (
            "In conversation, does the learner say what they did personally?",
            "the learner names something that I did, such as I built, I wrote, I called or my part was",
            "the learner only says what we or the team did, such as we made it, or only describes the project",
        ),
        "how": (
            "In conversation, does the learner explain how the project works?",
            "the learner tells what happens in it, one step after another, or what its parts do",
            "the learner only says what it is, what it is for, who worked on which part, or how it ended",
        ),
        "result": (
            "In conversation, does the learner say how the project turned out?",
            "the learner says what came of it, such as it works, people use it, we won, it failed or what they learned",
            "the learner says nothing about what came of it",
        ),
    }
    asks = {
        "purpose": "Who is it for, and what problem does it solve?",
        "own_part": "What was your own part in it?",
        "how": "How does it work, step by step?",
        "result": "How did it turn out in the end?",
    }

    def __init__(self, last_question_at: float, deck: Deck, listener: str = ""):
        super().__init__(last_question_at)
        self._listener = LISTENERS.get(listener) or deck.deal(tuple(LISTENERS.values()))
        self._deck = deck
        self.opening = (Line(self._listener.who, deck.deal(self._listener.hellos)),)

    def there(self, chances: dict[str, float], enough: float, learner_said: str) -> dict[str, bool]:
        """Prism often took "we made it" for something that they did themselves."""
        found = super().there(chances, enough, learner_said)
        return found | {"own_part": found["own_part"] and bool(re.search(r"\b(I|my|me|myself)\b", learner_said))}

    async def next_lines(self, coach: Coach, history: list[dict]) -> AsyncIterator[Line]:
        who = self._listener.who
        if said(words.THIRTY_SECONDS, history):
            yield Line(who, self.over)
            return
        if said(words.WHAT_IS_WRONG, history) or self.ending:
            yield Line(who, words.THIRTY_SECONDS)
            return
        if sum(m["role"] == "user" for m in history) >= ANSWERS_BEFORE_CHECK:
            back = await coach.line(_SAY_IT_BACK, transcript(history), who.name)
            yield Line(who, f"{words.UNDERSTOOD} {back} {words.WHAT_IS_WRONG}" if back else words.THIRTY_SECONDS)
            return
        # Every second question is about what is still missing. The others follow what the learner just said.
        if sum(m["role"] == "user" for m in history) % 2 == 0:
            for part in await self._missing(coach, history):
                if not said(self.asks[part], history):
                    yield Line(who, f"{_next(words.GOT_IT, self._deck, history)} {self.asks[part]}")
                    return
        prompt = _LISTENER.format(name=who.name, manner=self._listener.manner)
        yield Line(who, await coach.line(prompt, transcript(history), who.name) or self._listener.if_no_model)


SCENES = {scene.mode: scene for scene in (Standup, Discussion, Project)}


def scene_for(mode: str, deck: Deck, last_question_at: float, listener: str = "") -> Scene:
    if mode == Project.mode:
        return Project(last_question_at, deck, listener)
    return SCENES[mode](last_question_at, deck)


# --- What has been said so far -----------------------------------------------


def remembered(line: Line) -> dict:
    return {"role": "assistant", "content": line.text, "name": line.who.name}


def said(text: str, history: list[dict]) -> bool:
    return any(m["role"] == "assistant" and text in m["content"] for m in history)


def since_learner(history: list[dict]) -> list[dict]:
    """What the others have said since the learner last spoke."""
    last = max((i for i, m in enumerate(history) if m["role"] == "user"), default=-1)
    return history[last + 1 :]


def after_first_answer(history: list[dict]) -> list[dict]:
    first = next((i for i, m in enumerate(history) if m["role"] == "user"), len(history))
    return history[first:]


def transcript(history: list[dict]) -> str:
    """With names, for the model."""
    lines = (f"{LEARNER if m['role'] == 'user' else m.get('name') or COACH.name}: {m['content']}" for m in history)
    return "\n".join(lines) or "(nobody has spoken yet)"


def exchanges(history: list[dict]) -> str:
    """Only what the learner said, each time with the line before it. The others' own updates could mislead Prism."""
    pairs = (history[max(0, i - 1) : i + 1] for i, m in enumerate(history) if m["role"] == "user")
    return "\n".join(map(transcript, pairs))


def _next(choices: tuple[str, ...], deck: Deck, history: list[dict]) -> str:
    """A different one each time in the same chat."""
    turns = sum(m["role"] == "user" for m in history)
    return Deck(deck.shuffle, deck.used + turns).deal(choices)
