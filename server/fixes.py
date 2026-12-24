"""Finds the exact words that changed between an answer and its corrected version.

This is plain code on purpose. When the model was asked to quote its own fix, it
sometimes quoted a mistake that was not there.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .delivery import is_filler

CLOSE_ENOUGH = 0.7  # How much of a fuller sentence they must repeat, from 0 to 1.
LONGEST_SPOKEN = 12  # Words. In a longer answer, the coach says only the part that changed.
LONGEST_FIX = 10  # Words. Anything longer is a rewrite, not one fix.


@dataclass(frozen=True)
class Change:
    said: str
    better: str


@dataclass(frozen=True)
class Fix:
    said: str | None  # None when nothing was wrong, and better is a fuller way to say it all.
    better: str
    why: str = ""
    sentence: str = ""  # The whole answer put right, if this was its only mistake.

    def spoken(self) -> str:
        if self.said is None:
            return f"You could say: {self.better.rstrip(' .')}."
        if self.sentence and len(self.sentence.split()) <= LONGEST_SPOKEN:
            return f"Small fix: {self.sentence}."
        return f"Small fix: {self.better}, not {self.said}."

    def as_dict(self) -> dict:
        return {"said": self.said, "better": self.better, "why": self.why}


def changes(answer: str, corrected: str) -> list[Change]:
    """Each change comes with one word on either side, so it makes sense alone."""
    before, after = _words(answer), _words(corrected)
    matcher = SequenceMatcher(None, [w.lower() for w in before], [w.lower() for w in after], autojunk=False)

    spans: list[list[int]] = []
    for kind, a1, a2, b1, b2 in matcher.get_opcodes():
        if kind == "equal":
            continue
        if spans and a1 - spans[-1][1] <= 1:  # Close enough to be the same mistake.
            spans[-1][1], spans[-1][3] = a2, b2
        else:
            spans.append([a1, a2, b1, b2])

    found = []
    for a1, a2, b1, b2 in spans:
        said = before[max(0, a1 - 1) : a2 + 1]
        better = after[max(0, b1 - 1) : b2 + 1]
        if len(said) <= LONGEST_FIX and len(better) <= LONGEST_FIX:
            found.append(Change(" ".join(said), " ".join(better)))
    return found


def used(fix: Fix, answer: str) -> bool | None:
    """Did they say it the better way this time? None if they said something else."""
    if fix.said is None:
        close = SequenceMatcher(None, tidy(fix.better).lower().split(), tidy(answer).lower().split()).ratio()
        return True if close >= CLOSE_ENOUGH else None
    answer = f" {tidy(answer).lower()} "
    if f" {fix.better.lower()} " in answer:
        return True
    return False if f" {fix.said.lower()} " in answer else None


def tidy(text: str) -> str:
    """The answer as the changes see it, so that a change can be put back into it."""
    return " ".join(_words(text))


def without_fillers(text: str) -> str:
    """Take out "um" and "uh", and leave the rest as it was heard."""
    return " ".join(w for w in text.split() if not is_filler(w))


def _words(text: str) -> list[str]:
    """The words alone, without punctuation, fillers or stutters."""
    words = [w for w in re.findall(r"[\w']+", text.replace("’", "'")) if not is_filler(w)]
    return [w for i, w in enumerate(words) if i == 0 or w.lower() != words[i - 1].lower() or w.lower() in {"very", "really"}]
