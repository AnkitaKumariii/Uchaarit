"""How an answer was delivered, worked out from word times. No AI involved."""

import re
from dataclasses import asdict, dataclass

LONG_PAUSE_SECONDS = 0.7
FILLERS = {"um", "umm", "uh", "uhh", "uhm", "er", "erm", "hmm", "hm", "ah", "aa"}


@dataclass(frozen=True)
class Word:
    text: str
    start: float | None
    end: float | None


@dataclass(frozen=True)
class Delivery:
    words: int
    seconds: float
    long_pauses: int
    longest_pause: float
    words_between_pauses: float
    fillers: int

    def as_dict(self) -> dict:
        return asdict(self)


def clip(words: list[Word], padding: float = 0.3) -> dict | None:
    """Where the answer sits in the microphone stream, in seconds."""
    timed = [w for w in words if w.start is not None and w.end is not None]
    if not timed:
        return None
    return {"start": round(max(0.0, timed[0].start - padding), 2), "end": round(timed[-1].end + padding, 2)}


def is_filler(text: str) -> bool:
    return re.sub(r"[^a-z]", "", text.lower()) in FILLERS


def measure(words: list[Word]) -> Delivery | None:
    """Return None when Sarvam gave no usable word times."""
    timed = [w for w in words if w.start is not None and w.end is not None]
    if not timed:
        return None

    gaps = [max(0.0, after.start - before.end) for before, after in zip(timed, timed[1:])]
    long_pauses = [gap for gap in gaps if gap >= LONG_PAUSE_SECONDS]
    fillers = sum(is_filler(w.text) for w in words)

    return Delivery(
        words=len(words) - fillers,
        seconds=round(timed[-1].end - timed[0].start, 1),
        long_pauses=len(long_pauses),
        longest_pause=round(max(gaps, default=0.0), 1),
        words_between_pauses=round((len(words) - fillers) / (len(long_pauses) + 1), 1),
        fillers=fillers,
    )
