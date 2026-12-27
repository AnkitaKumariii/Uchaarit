"""Checks the pronunciation of what someone says in a chat, if they switched that on.

After each answer, its sound goes to Azure with the words that Saaras heard. Azure tells which sounds each word was like, and
swaps.py finds the ones that were swapped. The chat never waits for this. The sound is kept in memory for a few minutes at most,
and only while the switch is on.
"""

import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .azure import Ear
from .chatlog import note
from .config import Settings
from .delivery import Word
from .pronunciation import describe
from .pronunciation_list import PAIRS
from .sound_alikes import SOUND_ALIKES
from .swaps import Swap, places, plain, swaps

log = logging.getLogger(__name__)

KEPT = 200  # Seconds of sound.
BEFORE, AFTER = 0.2, 0.3  # Seconds around a piece, because word times are not exact.
MOST_ASKED = 5  # Sound-alikes in one answer.
FEWEST_HEARD = 0.6  # If Azure missed more of the words than this leaves, it did not follow them, so its sounds mean little.

Judge = Callable[[dict, dict[str, tuple[str, str, str]]], Awaitable[dict[str, float]]]


@dataclass(frozen=True)
class SaidWrong:
    word: str  # The one that they meant.
    swap: Swap

    def as_dict(self) -> dict:
        return {"word": self.word, **self.swap.as_dict()}


@dataclass(frozen=True)
class Checked:
    wrong: tuple[SaidWrong, ...]  # The clearest first, and each word once.
    clear: frozenset[str]  # The words that had no swap.


class CloseListener:
    def __init__(self, ear: Ear, settings: Settings, judge: Judge):
        self._ear = ear
        self._settings = settings
        self._judge = judge
        self._sound = bytearray()
        self._ends = 0  # Where the sound ends, in bytes since the chat began.

    @property
    def used_up(self) -> bool:
        return self._ear.used_up(1.0, in_chat=True)

    def add(self, audio: bytes, ends: int) -> None:
        self._sound += audio
        self._ends = ends
        most = KEPT * self._settings.mic_rate * 2
        if len(self._sound) > most * 1.1:  # Not at every block, because it moves all that is left.
            del self._sound[: len(self._sound) - most]

    async def check(self, words: list[Word]) -> Checked | None:
        """None if none of it could be checked."""
        words = [word for word in words if word.start is not None and word.end is not None]
        pieces = [(piece, self._cut(piece)) for piece in split(words, self._settings.longest_piece)]
        meant = await self._meant(words) if any(sound for _, sound in pieces) else {}
        wrong: dict[str, Swap] = {}
        clear, checked, first = set(), False, 0
        for piece, sound in pieces:
            texts = [meant.get(place, word.text) for place, word in enumerate(piece, first)]
            first += len(piece)
            if not sound:
                continue
            said = await self._ear.hears(" ".join(texts), sound, in_chat=True)
            note("SOUNDS", "; ".join(map(describe, said)))
            names = [plain(text) for text in texts]
            found = {place: one for place, one in places(names, said).items() if names[place] and not one.missed}
            if len(found) < len(names) * FEWEST_HEARD:
                continue
            checked = True
            off = swaps(found, PAIRS, lead=self._settings.sure_of_swap)
            for swap in off:
                before = wrong.get(names[swap.place])
                wrong[names[swap.place]] = max(before or swap, swap, key=lambda one: one.lead)
            clear |= {names[place] for place in found} - {names[swap.place] for swap in off}
        if not checked:
            return None
        clearest = sorted(wrong.items(), key=lambda item: -item[1].lead)
        return Checked(tuple(SaidWrong(word, swap) for word, swap in clearest), frozenset(clear - wrong.keys()))

    def _cut(self, piece: list[Word]) -> bytes:
        """Empty if we no longer have all of it, or never had, because they had just switched this on."""
        begins = self._ends - len(self._sound)
        first, start, end = (
            int(seconds * self._settings.mic_rate) * 2 - begins
            for seconds in (piece[0].start, piece[0].start - BEFORE, piece[-1].end + AFTER)
        )
        return bytes(self._sound[max(0, start) : end]) if first >= 0 else b""

    async def _meant(self, words: list[Word]) -> dict[int, str]:
        """The words that they probably said for another one, such as "leave" for "live". Azure then has to hear that too."""
        asked = [
            (place, other)
            for place, word in enumerate(words)
            for other in SOUND_ALIKES.get(plain(word.text), ())
        ][:MOST_ASKED]
        if not asked:
            return {}
        questions = {f"q{n}": they_meant(plain(words[place].text), other) for n, (place, other) in enumerate(asked)}
        try:
            chances = await self._judge({"answer": " ".join(word.text for word in words)}, questions)
        except Exception as error:
            log.warning("Could not ask which word they meant (%s).", type(error).__name__)
            return {}
        sure = [(chances[f"q{n}"], place, other) for n, (place, other) in enumerate(asked)]
        return {
            place: re.sub(r"[A-Za-z']+", other, words[place].text, count=1)
            for chance, place, other in sorted(sure)  # The surest last, if one word has two others.
            if chance >= self._settings.sure_they_meant
        }


def they_meant(word: str, other: str) -> tuple[str, str, str]:
    return (
        f'A learner\'s speech was transcribed. Did they probably mean "{other}" where it says "{word}"?',
        f'the sentence only makes sense with "{other}", which sounds almost the same',
        f'the sentence makes sense with "{word}", even with bad grammar',
    )


def split(words: list[Word], longest: float) -> list[list[Word]]:
    """Pieces that are short enough for Azure, cut at the longest pauses. All the words must have times."""
    if len(words) < 2 or words[-1].end - words[0].start <= longest:
        return [words] if words else []
    gaps = [after.start - before.end for before, after in zip(words, words[1:])]
    # Of pauses that are as long, the one nearest the middle, so that no piece is needlessly short.
    cut = max(range(len(gaps)), key=lambda n: (round(gaps[n], 1), -abs(n + 1 - len(words) / 2))) + 1
    return split(words[:cut], longest) + split(words[cut:], longest)
