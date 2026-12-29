"""When a learner asks about their own English, as in "Was that right?".

The chat model does not correct anyone, so on its own it does not know what was wrong, and it told people "well done" for
sentences that had a mistake. This tells it what the app found in their last answers.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .chat_report import wrong_in

if TYPE_CHECKING:
    from .session import Answer

LONGEST = 15  # Words. In a longer answer, "mistake" is nearly always part of a story.
MOST = 2  # Answers.

_RIGHT = r"(?:right|correct|okay|ok|good|fine|clear|proper|wrong|bad)"
_ASKS = re.compile(
    r"\b(?:mistakes?|correct(?:ly|ed|ion|ions)?|grammar|errors?|wrong|properly|sahi|galat)\b|सही|गलत|ग़लत"
    r"|\bmy (?:english|speaking|sentences?)\b"
    rf"|\b(?:was|is) (?:it|that|this|my \w+) {_RIGHT}\b"
    r"|\b(?:say|said|saying|speak|speaking|spoke)(?: \w+)? (?:right|well|okay|ok|good)\b",
    re.IGNORECASE,
)

_NOTES = """
They may be asking about their own English. If they are not, ignore this part. This is what the app found in what they
said before. The last one is the newest.
{found}
If they ask about their English, these rules matter more than all the rules above:
- Answer that first, in place of the reaction, and only from these notes. Be honest and kind, in one or two short sentences.
- If an answer had a mistake, say so, and then say the right sentence exactly as it is here. Never call that answer right,
  good or clear.
- If they ask about one sentence, talk about the newest one only.
- The words that they have just said are not checked yet, so never say that those are right.
- Then ask one short question about what you were talking about.
""".strip()


def asks_about_english(text: str) -> bool:
    return len(text.split()) <= LONGEST and bool(_ASKS.search(text))


def notes(answers: list[Answer], asked: str) -> str:
    """For the chat model's instructions. Empty if they are not asking."""
    if not asks_about_english(asked):
        return ""
    checked = [answer for answer in answers if not asks_about_english(answer.text)][-MOST:]
    return _NOTES.format(found="\n".join(map(_found_in, checked)) or "- Nothing has been checked yet. Say so.")


def _found_in(answer: Answer) -> str:
    said = f'- They said: "{answer.text}" '
    if wrong := wrong_in(answer):
        fix = next((fix for fix in wrong if fix.aloud), wrong[0])
        right = f'The right sentence is: "{fix.aloud}"' if fix.aloud else f'The right words for "{fix.said}" are: "{fix.better}".'
        return f"{said}It had a mistake. {right} {fix.why}".strip()
    if answer.doubt:
        return f"{said}It could not be checked, so you do not know if it was right. Say that."
    if answer.fix:
        return f'{said}It was correct. Another way to say it is: "{answer.fix.sentence}"'
    return f"{said}The app found no mistake in it."
