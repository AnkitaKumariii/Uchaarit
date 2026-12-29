"""The report at the end of a chat: what went best, every mistake we were sure of, and how the speaking went.

It holds counts and the learner's own words, never a score. web/src/Report.tsx shows it. For people who are signed in
it is also kept in their account, and later chats use it to choose what to practise.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field

from .bring_back import Phrase
from .fixes import Fix, plain, tidy

if TYPE_CHECKING:
    from .coach import Coach
    from .session import Answer

log = logging.getLogger(__name__)

WAIT_FOR_COACH = 8  # Seconds. After this, the report goes out without the parts that a model writes.
MOST_MISTAKES = 8
MOST_UNCLEAR = 10
FEWEST_WORDS = 8  # A shorter answer is not worth a stronger version.
MOST_WORDS = 150
MANY_PAUSES = 2

# The kinds of mistakes, and the questions that make someone use that grammar. The page names them in web/src/reports.ts.
TOPICS = {
    "past": "something that is finished, such as last weekend or their school days",
    "agreement": "a friend or relative, and what that person does",
    "articles": "a thing or a place, so that they describe it",
    "prepositions": "when, where or for how long something happens",
    "plurals": "several things or people, or how many there are",
    "verbs": "what they can, can't, want or have to do",
}
OTHER = "words"  # The last kind. No question brings it out.
Topic = Literal["past", "agreement", "articles", "prepositions", "plurals", "verbs", "words"]

RECENT = 5  # Reports that count when choosing what to practise.
A_HABIT = 2  # This many of them must have the same kind of mistake.

WHY_PROMPT = """
You explain corrections to someone who is learning to speak English. For each numbered correction, write one
line: its number, its kind and why it is right, with | between them.

The kind is one of these words:
past - a finished time needs the past tense
agreement - he, she, it or one person needs a different verb form, as in "he goes"
articles - a, an or the
prepositions - a small word such as in, at, on, to, for or since
plurals - one or many
verbs - any other verb form, as in "can't able to" or "I am having"
words - anything else, such as word choice or word order

The reason is one friendly sentence of at most 15 very simple words, with no grammar terms.
Write only these lines.

Example:
1. "I have went" to "I went"
2. "good in maths" to "good at maths"
Reply:
1 | past | Yesterday is finished, so we simply say "I went".
2 | prepositions | We say "good at" for something we do well.
""".strip()

STRONGER_PROMPT = """
You help someone who is learning to speak English. You get a question and their spoken answer, transcribed word
for word. {setting} Write how a confident speaker would give the same answer aloud.

- Use only what they said. Never add a fact, a name, a number, a reason, a result or a feeling.
- Go through their answer in order, one thought at a time. Keep each opinion or feeling with the thing they said it about.
- Leave out repeated words and false starts. If you are not sure what a part means, leave it out too.
- Put it into correct, standard English, but keep it simple and spoken. Keep their own words where they are good.
- At most 4 short sentences, and no longer than their answer.

Reply with the answer alone.
""".strip()

# For Prism: the question, when it is yes, and when it is no.
SAME_FACTS = (
    "A teacher put a learner's spoken answer into better English. Does better say only what the learner said?",
    "every fact, reason and feeling in better is also in answer, about the same thing",
    "better adds something, changes who did what, or puts a feeling or an opinion on a different thing",
)

Text = Annotated[str, Field(max_length=2000)]
Count = Annotated[int, Field(ge=0, le=100_000)]


class Speech(BaseModel):
    """Counts from the first take of each answer."""

    words: Count
    stretches: Count  # Pieces of speech with no long pause inside.
    long_pauses: Count
    fillers: Count


class Best(BaseModel):
    """The best thing that really happened. The numbers are long pauses in the two takes."""

    kind: Literal["self_fixed", "used_fix", "chose_fix", "recalled", "fewer_pauses"]
    said: Text = ""
    better: Text = ""
    aloud: Text = ""  # The better words in their sentence.
    first: Count = 0
    second: Count = 0


class Mistake(BaseModel):
    said: Text
    better: Text
    aloud: Text  # The better words in their sentence. Empty if there is no good one.
    why: Text = ""
    topic: Topic = OTHER
    mentioned: bool  # Did the coach talk about it in the chat?
    fixed: bool  # Did they say it the better way before the chat ended?


class Natural(BaseModel):
    """A correct sentence, and a more natural way to say it."""

    said: Text
    better: Text


class Stronger(BaseModel):
    question: Text
    said: Text
    better: Text


class Advice(BaseModel):
    question: Text
    advice: Text


class Unclear(BaseModel):
    """A word in which one sound was swapped for another."""

    word: Annotated[str, Field(max_length=50)]
    wanted: Annotated[str, Field(max_length=30)]  # The sound, such as SH.
    heard: Annotated[str, Field(max_length=30)]
    clear_later: bool  # They said it clearly in a later answer.


Part = Literal["point", "reason", "example", "ending"]


class ChallengeTake(BaseModel):
    """One time they spoke for 45 seconds. See challenge.py."""

    seconds: Count  # From the first word to the last.
    speech: Speech | None
    parts: Annotated[list[Part], Field(max_length=4)] | None  # The ones it had. None if it could not be checked.
    covered: Annotated[list[Count], Field(max_length=3)] | None  # Which of the points below, counted from 0.


class Challenge(BaseModel):
    topic: Text
    area: Text
    points: Annotated[list[Text], Field(max_length=3)]
    first: ChallengeTake
    second: ChallengeTake | None = None
    best_sentence: Text = ""  # Their own words.


class Part(BaseModel):
    """One thing that a good answer has in this situation, such as what is in the way at a standup."""

    name: Annotated[str, Field(max_length=30)]
    there: bool


class Situation(BaseModel):
    """What was practised with other people. See scene.py."""

    about: Text  # The topic of a group discussion.
    parts: Annotated[list[Part], Field(max_length=8)]  # Empty if they could not be checked.


class Finding(BaseModel):
    """One thing that a good answer shows, such as their own part, and how clearly it came across."""

    name: Annotated[str, Field(max_length=30)]
    level: Literal["clear", "partly", "missing"]
    quote: Text = ""  # Their own words that show it. Empty if it was missing.
    add: Text = ""  # What to add next time.


class Section(BaseModel):
    """One part of an interview about a resume. See deep_interview.py."""

    title: Text
    findings: Annotated[list[Finding], Field(max_length=8)]


class Report(BaseModel):
    made: AwareDatetime
    mode: Literal["everyday", "interview", "challenge", "standup", "discussion", "project"]
    role: Annotated[str, Field(max_length=100)] = ""  # The job, in a mock interview.
    answers: Count
    speech: Speech | None
    best: Best | None
    mistakes: Annotated[list[Mistake], Field(max_length=MOST_MISTAKES)]
    natural: Annotated[list[Natural], Field(max_length=20)] = []
    stronger: Stronger | None = None
    advice: Annotated[list[Advice], Field(max_length=20)] = []
    unclear: Annotated[list[Unclear], Field(max_length=MOST_UNCLEAR)] | None = None  # None if it was not checked.
    unchecked: Count = 0  # Answers that may have had a mistake, but we could not check them, or not put them right.
    recalled: Text = ""  # The phrase from an earlier chat that they got right.
    challenge: Challenge | None = None  # Only after the 45-second challenge.
    situation: Situation | None = None
    sections: Annotated[list[Section], Field(max_length=5)] = []


def asked_in(coach_words: str) -> str:
    """The question alone, without the reaction before it."""
    sentences = re.findall(r"[^.!?]+[.!?]", coach_words)
    questions = [s for s in sentences if s.endswith("?")]
    return (questions or sentences or [""])[-1].strip()


async def write(coach: Coach, answers: list[Answer], mode: str, role: str = "", phrase: Phrase | None = None) -> Report:
    recalled = (phrase.sentence or phrase.better) if phrase and any(a.recalled for a in answers) else ""
    report = Report(
        made=datetime.now(timezone.utc),
        mode=mode,
        role=role[:100],
        answers=len(answers),
        speech=add_up(answers),
        best=best_of(answers, recalled),
        mistakes=mistakes_in(answers),
        natural=natural_in(answers),
        unchecked=sum(bool(answer.doubt) and not answer.fix for answer in answers),
        unclear=unclear_in(answers),
        advice=[Advice(question=asked_in(a.question)[:2000], advice=a.advice[:500]) for a in answers if a.advice][:20],
        recalled=recalled,
    )
    # Each part can fail alone, and the rest of the report is still true.
    explained, stronger = await asyncio.gather(
        or_nothing(coach.explain_all(report.mistakes)), or_nothing(make_stronger(coach, answers))
    )
    return report.model_copy(update={"mistakes": explained or report.mistakes, "stronger": stronger})


async def or_nothing(work):
    try:
        return await asyncio.wait_for(work, WAIT_FOR_COACH)
    except Exception as error:
        log.warning("The report is missing a part (%s).", type(error).__name__)
        return None


def add_up(answers: list[Answer]) -> Speech | None:
    takes = [a.delivery for a in answers if a.delivery]
    if not takes:
        return None
    pauses = sum(d.long_pauses for d in takes)
    return Speech(
        words=sum(d.words for d in takes),
        stretches=pauses + len(takes),
        long_pauses=pauses,
        fillers=sum(d.fillers for d in takes),
    )


def best_of(answers: list[Answer], recalled: str) -> Best | None:
    """Putting your own mistake right teaches the most, so it comes first. None if nothing stood out."""
    for kind in ("self_fixed", "used_fix", "chose_fix"):
        for a in reversed(answers):
            if getattr(a, kind) and a.fix and a.fix.said:
                return Best(kind=kind, said=a.fix.said, better=a.fix.better, aloud=a.fix.aloud)
    if recalled:
        return Best(kind="recalled", better=recalled, aloud=recalled)
    for a in reversed(answers):
        first, second = a.delivery, a.second
        if first and second and first.long_pauses >= MANY_PAUSES and second.long_pauses < first.long_pauses:
            return Best(kind="fewer_pauses", first=first.long_pauses, second=second.long_pauses)
    return None


def wrong_in(answer: Answer) -> list[Fix]:
    """Every mistake in it. If the English was so broken that the sentence was written again, that comes first, and pieces
    without a sentence of their own are left out."""
    fix = answer.fix
    if not fix or not (fix.wrong or fix.guess):
        return answer.mistakes
    said = fix.instead_of or answer.text
    return [replace(fix, said=said, aloud=fix.better), *(mistake for mistake in answer.mistakes if mistake.aloud)]


def mistakes_in(answers: list[Answer]) -> list[Mistake]:
    """Each mistake once. The ones the coach did not mention come first, because they are news."""
    found: dict[tuple[str, str], Mistake] = {}
    for answer in answers:
        for fix in wrong_in(answer):
            told = _same(fix, answer.fix) and not answer.advice  # With advice, the coach leaves the grammar for later.
            right = _same(fix, answer.fix) and bool(answer.self_fixed or answer.used_fix)
            key = (plain(fix.said), plain(fix.better))
            before = found.get(key)
            found[key] = Mistake(
                said=fix.said,
                better=fix.better,
                aloud=fix.aloud,
                mentioned=told or bool(before and before.mentioned),
                fixed=right or bool(before and before.fixed),
            )
    return sorted(found.values(), key=lambda m: m.mentioned)[:MOST_MISTAKES]


def natural_in(answers: list[Answer]) -> list[Natural]:
    """Each better way once."""
    found = {plain(a.fix.better): a.fix for a in answers if a.fix and a.fix.instead_of and not a.fix.wrong}
    return [Natural(said=fix.instead_of, better=fix.better) for fix in found.values()][:20]


def unclear_in(answers: list[Answer]) -> list[Unclear] | None:
    """Each word once. The ones they still have to practise come first."""
    checked = [answer.sounds for answer in answers if answer.sounds]
    if not checked:
        return None
    found: dict[str, Unclear] = {}
    for sounds in checked:
        for word in sounds.clear & found.keys():
            found[word] = found[word].model_copy(update={"clear_later": True})
        for one in sounds.wrong:
            swap = one.as_dict()
            found[one.word] = Unclear(word=one.word[:50], wanted=swap["wanted"], heard=swap["heard"], clear_later=False)
    return sorted(found.values(), key=lambda one: one.clear_later)[:MOST_UNCLEAR]


def _same(fix: Fix, other: Fix | None) -> bool:
    return bool(other) and fix.better == other.better and other.said in (fix.said, None)


def explained(mistakes: list[Mistake], reply: str) -> list[Mistake]:
    """Read the lines that WHY_PROMPT asks for. A mistake whose line is missing or odd stays as it was."""
    lines = {}
    for line in reply.splitlines():
        number, *rest = (part.strip() for part in line.split("|", 2))
        if len(rest) == 2 and number.rstrip(".").isdecimal():
            lines[int(number.rstrip("."))] = rest
    result = []
    for number, mistake in enumerate(mistakes, 1):
        topic, why = lines.get(number, ("", ""))
        known = topic.lower() if topic.lower() in TOPICS else OTHER
        result.append(mistake.model_copy(update={"topic": known, "why": why[:300]}))
    return result


async def make_stronger(coach: Coach, answers: list[Answer]) -> Stronger | None:
    """One answer, said better. The answer that got advice, or else the longest one."""
    enough = [a for a in answers if FEWEST_WORDS <= len(tidy(a.text).split()) <= MOST_WORDS]
    if not enough:
        return None
    answer = max(enough, key=lambda a: (bool(a.advice), len(a.text.split())))
    better = await coach.stronger(answer.question, answer.text)
    return Stronger(question=asked_in(answer.question)[:2000], said=answer.text[:2000], better=better) if better else None


# --- What to practise next -------------------------------------------------


def habit(reports: Iterable[Report]) -> str | None:
    """The kind of mistake that comes back most in the last few chats. Newest report first."""
    chats, times = Counter(), Counter()
    for report in list(reports)[:RECENT]:
        kinds = [m.topic for m in report.mistakes if m.topic in TOPICS]
        times.update(kinds)
        chats.update(set(kinds))
    habits = [topic for topic in chats if chats[topic] >= A_HABIT]
    return max(habits, key=lambda topic: (chats[topic], times[topic]), default=None)


def practice(reports: list[Report], mode: str) -> str:
    """For the coach's instructions: what this learner needs, from their own earlier chats. Empty if we can't tell."""
    lines = []
    if topic := habit(reports):
        lines.append(
            f"In about every second question, ask about {TOPICS[topic]}, if it fits what they just said. "
            "They need that practice. Never tell them so."
        )
    if mode == "interview":
        given = next((a.advice for report in reports if report.mode == mode for a in report.advice), "")
        if given:
            lines.append(f'After an earlier interview they were told: "{given}" If an answer misses that again, ask for it.')
    return " ".join(lines)
