"""Learners can take an answer back and say it again before the coach replies.

They press "Retake", or say it: "let me start again". Saaras may be halfway through a piece of speech at that moment, and
they often go straight on, so the piece is cut at the time of the tap and only the words after it are kept.
"""

import re
from dataclasses import dataclass

from .delivery import Word

GRACE = 0.2  # Seconds. Word times are not exact, and people stop before they tap, so a word this close to it is a new one.

_AGAIN = (
    r"(?:let me|can i|could i|may i) (?:just |please )?"
    r"(?:start (?:it |that |this )?(?:again|over|from the (?:start|beginning))|(?:say|do) (?:it|that|this) again"
    r"|try (?:it|that|this) again|(?:repeat|rephrase|retake|redo) (?:it|that|this)|retake|restart)"
    r"|scratch that|retake(?= *(?:[.,!?]|$))"
)
# It only counts at the start of a sentence or after a word like "sorry", so "he let me start again" is left alone.
_START_AGAIN = re.compile(
    r"(?:^|[.,!?…]|\b(?:sorry|no|wait|oh|okay|actually|um+|uh+|hmm+))"
    rf"\s*\b(?:{_AGAIN})\b(?: please)?[\s.,!?…]*",
    re.IGNORECASE,
)
_QUOTES = re.compile(r"\b(?:said|says|say|told \w+|asked(?: \w+)?|replied)$", re.IGNORECASE)


@dataclass(frozen=True)
class Cut:
    """Where they pressed "Retake"."""

    at: float  # Seconds of sound from the microphone.
    piece: int  # The last piece of speech that had begun.
    shown: int  # How many of its words had come.

    def partial(self, piece: int, text: str) -> str:
        """The new words. There are no word times yet, so this goes by their number."""
        return " ".join(text.split()[self.shown :]) if piece <= self.piece else text

    def final(self, piece: int, text: str, words: list[Word]) -> tuple[str, list[Word]]:
        if not any(word.start is not None for word in words):
            return ("", []) if piece <= self.piece else (text, words)
        kept = next((i for i, w in enumerate(words) if w.start is not None and w.start >= self.at - GRACE), len(words))
        return _last(len(words) - kept, text, words)


def after_starting_again(text: str, words: list[Word]) -> tuple[str, list[Word]] | None:
    """What they said after "let me start again". None if they did not say that."""
    said = [m for m in _START_AGAIN.finditer(text) if not _QUOTES.search(text[: m.start()])]
    return _last(len(text[said[-1].end() :].split()), text, words) if said else None


def _last(count: int, text: str, words: list[Word]) -> tuple[str, list[Word]]:
    """The last words, as they stand in the text, because that has the full stops."""
    if not count:
        return "", []
    kept = words[-count:]
    in_text = text.split()
    return " ".join(in_text[-count:] if not words or len(in_text) == len(words) else [w.text for w in kept]), kept
