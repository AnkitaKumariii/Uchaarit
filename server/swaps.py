"""Finds sounds that were swapped for others in what Azure heard. See pronunciation_list.py for the pairs of sounds.

Only the two sounds of a pair are compared, so an accent does not matter. When we can't be sure, a word is let through: telling
someone that a right word is wrong does more harm than missing a mistake.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from .azure import Said
from .pronunciation_list import Pair

# These are said in two right ways, such as "been" with a short I or a long EE, "issue" with S or SH,
# or "catch" with the vowel of bed.
TWO_WAYS = set("been issue issues tissue tissues associate association appreciate negotiate schedule catch".split())

# In a sentence, everyone says these so quickly that their vowel could be either one.
SAID_QUICKLY = set(
    "the he she we me be is it its it's he's she's in if this these did him his will with which as to do you your and "
    "a an at of for or can could would should have has had was were are am do does from but them then than that".split()
)
_VOWEL = re.compile(r"[aeiouæɑɔəɛɜɝɚɪʊʌɒ]")
_BLENDS_WITH = ("j", "ʃ", "tʃ", "dʒ", "ʒ")  # Before these, an S or Z turns into SH, as in "this year" or "question".


@dataclass(frozen=True)
class Swap:
    lead: float  # How much more it was like the wrong sound than the right one. Azure's scores go from 0 to 100.
    place: int  # Which of the words.
    wanted: str
    heard: str
    pair: Pair

    def as_dict(self) -> dict:
        return {"wanted": self.pair.names[self.wanted], "heard": self.pair.names[self.heard], "tip": self.pair.tip}


def plain(word: str) -> str:
    return re.sub(r"[^a-z']", "", word.lower().replace("’", "'"))


def places(words: list[str], said: list[Said]) -> dict[int, Said]:
    """Which of our plain words each of Azure's words is."""
    found, start = {}, 0
    for one in said:
        for place in range(start, len(words)):
            if words[place] == plain(one.word):
                found[place], start = one, place + 1
                break
    return found


def swaps(found: dict[int, Said], pairs: Iterable[Pair], among: Iterable[int] | None = None, lead: float = 0.0) -> list[Swap]:
    """The clearest one of each word, clearest word first. The lead must be more than this. At 0 a tie is let through,
    because Azure once gave 100 to both sounds for a right "feel"."""
    result = []
    for place in sorted(found if among is None else set(among) & set(found)):
        after = found.get(place + 1)
        of_word = [swap for swap in _of_word(place, found[place], after, pairs) if swap.lead > lead]
        result += [max(of_word, key=lambda swap: swap.lead)] if of_word else []
    return sorted(result, key=lambda swap: -swap.lead)


def _of_word(place: int, one: Said, after: Said | None, pairs: Iterable[Pair]) -> Iterable[Swap]:
    word = plain(one.word)
    if word in TWO_WAYS:
        return
    one_syllable = sum(bool(_VOWEL.match(sound.wanted)) for sound in one.sounds) == 1
    wanted = [sound.wanted for sound in one.sounds]
    following = [*wanted[1:], after.sounds[0].wanted if after and after.sounds else ""]
    for number, sound in enumerate(one.sounds):
        for pair in pairs:
            if sound.wanted not in pair.names:
                continue
            if pair.vowels and (not one_syllable or word in SAID_QUICKLY):
                continue
            if sound.wanted in ("s", "z") and following[number] in _BLENDS_WITH:
                continue
            if sound.wanted == "tʃ" and wanted[max(0, number - 1)] == "n":  # "Lunch" is also right with SH.
                continue
            [other] = pair.names.keys() - {sound.wanted}
            if (instead := sound.heard.get(other)) is not None:
                yield Swap(instead - sound.heard.get(sound.wanted, 0.0), place, sound.wanted, other, pair)
