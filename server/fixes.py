"""Finds the exact words that changed between an answer and its corrected version.

This is plain code on purpose. When the model was asked to quote its own fix, it
sometimes quoted a mistake that was not there.
"""

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from .delivery import is_filler

CLOSE_ENOUGH = 0.7  # How much of a fuller sentence they must repeat, from 0 to 1.
LONGEST_SPOKEN = 12  # Words. In a longer answer, the coach says only the part that changed.
LINKS = {"and", "but", "so", "because", "then"}  # A phrase said aloud should not start or end on these.
LONGEST_FIX = 10  # Words. Anything longer is a rewrite, not one fix.


@dataclass(frozen=True)
class Change:
    said: str
    better: str
    phrase: str = field(default="", compare=False)  # The better words with more around them, to say aloud.


@dataclass(frozen=True)
class Fix:
    said: str | None  # None when nothing was wrong, and better is a fuller way to say it all.
    better: str
    why: str = ""
    aloud: str = ""  # What the coach says: the whole answer put right, or the part that changed.

    def spoken(self) -> str:
        if self.said is None:
            return f"You could say: {self.better.rstrip(' .')}."
        return f"Small fix: {self.aloud or self.better}."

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
    for i, (a1, a2, b1, b2) in enumerate(spans):
        # Stop before the next change: that one may be wrong, or a second mistake to leave for later.
        starts = max(b1 - 3, spans[i - 1][3] if i else 0)
        ends = min(b2 + 3, spans[i + 1][2] if i + 1 < len(spans) else len(after))
        said = before[max(0, a1 - 1) : a2 + 1]
        better = after[max(0, b1 - 1) : b2 + 1]
        if len(said) <= LONGEST_FIX and len(better) <= LONGEST_FIX:
            phrase = after[starts:ends]
            while phrase and phrase[0].lower() in LINKS:
                phrase.pop(0)
            while phrase and phrase[-1].lower() in LINKS:
                phrase.pop()
            found.append(Change(" ".join(said), " ".join(better), " ".join(phrase)))
    return found


def used(fix: Fix, answer: str) -> bool | None:
    """Did they say it the better way this time? None if they said something else."""
    if fix.said is None:
        close = SequenceMatcher(None, plain(fix.better).split(), plain(answer).split()).ratio()
        return True if close >= CLOSE_ENOUGH else None
    if contains(answer, fix.better):
        return True
    return False if contains(answer, fix.said) else None


def contains(text: str, words: str) -> bool:
    return f" {plain(words)} " in f" {plain(text)} "


def plain(text: str) -> str:
    """For comparing. Saaras often writes "did not" when someone says "didn't"."""
    text = tidy(text).lower().replace("can't", "cannot").replace("won't", "will not")
    return text.replace("n't", " not").replace("'m", " am").replace("'re", " are").replace("'ve", " have")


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
