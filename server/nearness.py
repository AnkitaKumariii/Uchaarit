"""Tells the learner's voice from people further away, by how loud each is.

This can only leave out a voice that is much fainter than the learner's own. Someone just as loud sounds the same to it.
"""

import math
from array import array
from collections import deque
from statistics import median

from .delivery import Word

BLOCKS = 5  # The loudness is the middle one of this many blocks, so that a slammed door does not count.
HALVES_AFTER = 10.0  # Seconds without them until we expect a voice half as loud. They may have leaned back.


class Nearness:
    def __init__(self, faint: float, hold: float, rate: int):
        self._faint = faint  # Below this part of their loudness, it is somebody else.
        self._hold = hold  # Seconds let through after their last loud sound, for the soft end of a word.
        self._rate = rate
        self._recent: deque[float] = deque(maxlen=BLOCKS)
        self._heard: list[tuple[float, float]] = []  # When each block ended, and how loud it was.
        self._now = 0.0  # Seconds of sound.
        self._quiet_for = 0.0
        self._turn = 0.0  # How loud they are in this turn. 0 before they speak.
        self._usual = 0.0  # How loud they were in their last answer.

    def add(self, audio: bytes, speaking: bool, their_turn: bool) -> bool:
        """Takes the next block, and says whether to listen to it.

        Speaking is whether Saaras hears a voice. At the start of their turn everything is let through, so that a soft
        speaker is never shut out.
        """
        seconds = len(audio) / 2 / self._rate
        loudness = _loudness(audio)
        self._now += seconds
        self._heard.append((self._now, loudness))
        self._recent.append(loudness)
        steady = median(self._recent) if len(self._recent) == BLOCKS else 0.0
        if their_turn and speaking:
            self._turn = max(self._turn, steady)
        known = self._turn or (0.0 if their_turn else self._usual)
        if loudness >= known * self._faint:
            self._quiet_for = 0.0
            return True
        self._quiet_for += seconds
        if their_turn:
            self._turn *= 0.5 ** (seconds / HALVES_AFTER)
        return self._quiet_for <= self._hold

    def new_turn(self) -> None:
        self._turn = 0.0
        self._recent.clear()

    def answered(self) -> None:
        """What was heard in this turn was the learner."""
        self._usual = self._turn or self._usual

    def far_away(self, words: list[Word]) -> bool:
        """Were all these words much fainter than their last answer?"""
        timed = [w for w in words if w.start is not None and w.end is not None]
        if not timed or not self._usual:
            return False
        return max(map(self._loudest_in, timed)) < self._usual * self._faint

    def _loudest_in(self, word: Word) -> float:
        """Generous, because word times are not exact."""
        near = [loudness for ended, loudness in self._heard if word.start - 0.1 <= ended <= word.end + 0.2]
        return max(near, default=math.inf)


def _loudness(audio: bytes) -> float:
    samples = array("h", audio)
    return math.sqrt(sum(s * s for s in samples) / len(samples)) if samples else 0.0
