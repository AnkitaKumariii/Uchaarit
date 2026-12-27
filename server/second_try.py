"""Did the second try say what it was meant to say? This comes before anything about pauses.

The learner may use other words, and Saaras may mishear one or two. What counts is that the meaning is there, in good
English.
"""

import logging
import re
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from enum import Enum

from .coach import Coach
from .config import Settings
from .fixes import CLOSE_ENOUGH, Fix, contains, ended, plain, used

log = logging.getLogger(__name__)

TRIES = 2  # After this many the coach moves on, so that nobody is stuck on one sentence.
ONCE_MORE = "Say it once more."
MOVE_ON = "That one takes practice, and that is fine."


class Kind(Enum):
    RIGHT = "right"
    MISTAKE = "mistake"
    DIFFERENT = "different"  # They said something else.
    UNCHANGED = "unchanged"  # The first answer again, without the better way.
    UNCHECKED = "unchecked"


@dataclass(frozen=True)
class Verdict:
    kind: Kind
    fix: Fix | None  # What to say instead. After a new mistake, it is the fix for that one.
    own_words: bool = False  # Right, but not in the words the coach gave.

    @property
    def right(self) -> bool | None:
        """None if we don't know."""
        return None if self.kind is Kind.UNCHECKED else self.kind is Kind.RIGHT

    @property
    def try_again(self) -> bool:
        return self.right is False and self.fix is not None

    def spoken(self) -> str:
        """Short and true. Praise is only for a second try that was right."""
        fix = self.fix
        match self.kind:
            case Kind.RIGHT if not fix:
                return "Good, that was clear again."
            case Kind.RIGHT if self.own_words:
                return "Yes, that is right, and in your own words."
            case Kind.RIGHT:
                return f"That's it: {fix.sentence}" if fix.said else "Yes, that sounds natural."
            case Kind.DIFFERENT if not fix:
                return "That was a different answer from your first one."
            case Kind.DIFFERENT:
                return f"That was something different. The one to practise is: {fix.sentence}"
            case Kind.UNCHANGED:
                return f"That was your first answer again. The better way is: {fix.sentence}"
            case Kind.MISTAKE:
                heard = f"You said: {fix.said}. " if fix.said else ""
                return f"Not yet. {heard}The right way is: {fix.sentence}"
        return "Thank you. I could not check that one."


async def judge(coach: Coach, settings: Settings, question: str, first: str, fix: Fix | None, second: str) -> Verdict:
    """Fix is what they were asked to say better in the first try, if there was anything."""
    said_it = used(fix, second) if fix else None
    if fix and plain(second) == plain(fix.sentence):
        return Verdict(Kind.RIGHT, fix)
    if fix and said_it is False:
        return Verdict(Kind.MISTAKE, fix)
    if fix and plain(second) == plain(first):
        return Verdict(Kind.UNCHANGED, fix)

    # A few corrected words alone have no meaning to compare, so their first answer stands in for them.
    whole = fix is not None and bool(fix.aloud or not fix.said)
    target = fix.sentence if whole else ended(first)
    right = Verdict(Kind.RIGHT, fix, own_words=fix is not None and not said_it)
    try:
        same, wrong = await coach.chances_of_second_try(question, target, second)
        if same < settings.sure_it_says_the_same:
            return Verdict(Kind.DIFFERENT, fix)
        if wrong < settings.sure_of_mistake:
            return right
        mistake = await coach.mistake(question, second)
    except Exception as error:
        log.warning("Could not check the second try (%s).", type(error).__name__)
        return Verdict(Kind.RIGHT if said_it else Kind.UNCHECKED, fix)

    if mistake and said_it and _misheard(mistake):
        return right
    if mistake:
        # One that was in the first answer, and that the coach did not mention, is not held against them.
        ours = whole and contains(target, mistake.better)
        if not ours and contains(first, mistake.said or ""):
            return right
        # Give them the sentence they were trying to say, unless they went another way and there is a good one for that.
        close = SequenceMatcher(None, plain(target).split(), plain(second).split()).ratio() >= CLOSE_ENOUGH
        return Verdict(Kind.MISTAKE, replace(mistake, aloud=target) if whole and (close or not mistake.aloud) else mistake)
    if said_it:
        return right
    # Something is wrong, but we can't say what.
    return Verdict(Kind.MISTAKE, Fix(None, fix.sentence)) if fix else Verdict(Kind.UNCHECKED, None)


def _misheard(mistake: Fix) -> bool:
    """Do the words differ only in the vowels of a longer word, as "collage" and "college" do? Then Saaras may have heard it wrong."""
    said, better = plain(mistake.said or "").split(), plain(mistake.better).split()
    pairs = [(a, b) for a, b in zip(said, better) if a != b]
    return len(said) == len(better) and all(min(len(a), len(b)) >= 5 and _consonants(a) == _consonants(b) for a, b in pairs)


def _consonants(word: str) -> str:
    return re.sub("[aeiou]", "", word)
