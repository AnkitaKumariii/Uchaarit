"""Finds the exact words that changed between an answer and its corrected version.

This is plain code on purpose. When the model was asked to quote its own fix, it
sometimes quoted a mistake that was not there.
"""

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from .delivery import is_filler

_LENGTH_OF_TIME = re.compile(
    r"\bsince ((?:the last |the past )?(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|many|several|a few|so many)"
    r" (?:minute|hour|day|week|month|year)s?)\b(?! ago)",
    re.IGNORECASE,
)

CLOSE_ENOUGH = 0.7  # How much of a fuller sentence they must repeat, from 0 to 1.
LONGEST_SPOKEN = 14  # Words. In a longer answer, the coach says only the part that changed.
LINKS = {"and", "but", "so", "because", "then"}  # Where one part of a long answer ends and the next begins.
SOUNDS_LIKE_A_LETTER = {"and", "are", "be", "bee", "ex", "eye", "in", "jay", "kay", "oh", "sea", "see", "tea", "why", "you"}
LAUGHS = {"ha", "haha", "hahaha", "heh", "hehe"}
LONGEST_FIX = 10  # Words. Anything longer is a rewrite, not one fix.


@dataclass(frozen=True)
class Change:
    said: str
    better: str
    phrase: str = field(default="", compare=False)  # The better words with more around them, to say aloud.


# Before a sentence with a mistake put right, and before a fuller way to say a short answer.
CORRECTED = (
    "Small fix",
    "It's better to say",
    "One thing to change",
    "Say it like this",
    "A better way",
    "Here is how to say it",
    "Let me polish that",
    "Next time, say",
    "Just one change",
    "The usual way to say it",
)
FULLER = (
    "You could say",
    "In a full sentence",
    "Try a longer answer",
    "Another way to say it",
    "Here is a fuller way to say it",
    "Or you could say",
    "A fuller answer",
    "You can also put it like this",
    "Let's make it longer",
    "As a whole sentence",
)


@dataclass(frozen=True)
class Fix:
    said: str | None  # None when nothing was wrong, and better is a fuller way to say it all.
    better: str
    why: str = ""
    chance: float = 1.0  # How sure Prism was that it is right.
    aloud: str = ""  # What the coach says: the whole answer put right, or the part that changed.
    instead_of: str = ""  # Their correct answer, when better is a more natural way to say it.
    guess: bool = False  # Their words were too broken to correct, so better is what they probably meant.

    @property
    def sentence(self) -> str:
        """The better words in their sentence, because a few words alone make little sense. Only the better words if the
        sentence is too long to say."""
        return self.aloud if self._fits else self.better

    @property
    def sentence_before(self) -> str:
        """The same sentence with this one mistake in it. Any other mistakes are already put right, so that there is only
        one to find."""
        return swap(self.aloud, self.better, self.said) if self._fits else self.said or ""

    @property
    def _fits(self) -> bool:
        return bool(self.said) and contains(self.aloud, self.better) and len(self.aloud.split()) <= LONGEST_SPOKEN

    def spoken(self, way: int = 0) -> str:
        """The way is any number, so that the coach does not begin each one with the same words."""
        if self.said is None:
            return f"{FULLER[way % len(FULLER)]}: {self.better.rstrip(' .')}."
        return f"{CORRECTED[way % len(CORRECTED)]}: {self.aloud or self.better}."

    def as_dict(self) -> dict:
        return {
            "said": self.said,
            "better": self.better,
            "why": self.why,
            "aloud": self.aloud or self.better,
            "instead_of": self.instead_of,
            "guess": self.guess,
        }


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
            found.append(Change(" ".join(said), " ".join(better), _clause(after, b1, b2)))
    return found


def swap(text: str, words: str, others: str) -> str:
    """The text with the first of these words changed to the others. "To" is not found inside "together"."""
    return re.sub(rf"(?<!\w){re.escape(words)}(?!\w)", lambda _: others, text, count=1)


def _clause(words: list[str], start: int, end: int) -> str:
    """The part of a sentence around words[start:end], from one linking word to the next."""
    while start > 0 and words[start - 1].lower() not in LINKS:
        start -= 1
    while end < len(words) and words[end].lower() not in LINKS:
        end += 1
    return " ".join(words[start:end])


def since_to_for(text: str) -> str:
    """The model often leaves "since five years" alone. A length of time always takes "for"."""
    return _LENGTH_OF_TIME.sub(r"for \1", text)


_YEAR = r"(?:(?:in|since) (?:19|20|twenty|nineteen)|(?:last|this|that) year|two years ago)"
_SCHOOL = r"(?:my |the )?(?:college|school|university|engineering|degree)"
# Phrases that people in other countries would not understand, or would take to mean something else. The model often
# left them alone. Each entry is as narrow as it needs to be: "I passed out" alone means "I fainted".
_NOT_STANDARD = [
    (re.compile(pattern, re.IGNORECASE), better)
    for pattern, better in (
        (r"\bcousin (?:brother|sister)(s?)\b", r"cousin\1"),
        (rf"\bpassed out (?:of|from) (?={_SCHOOL}\b)", "graduated from "),
        (rf"\bpassed out (?={_YEAR})", "graduated "),
        (r"\b(doing|did|completed|finished|complete|finish) (my|his|her|their) graduation\b(?! (?:day|ceremony|party))", r"\1 \2 degree"),
        (r"\bout of station\b", "out of town"),
        (r"\b(today|tomorrow|yesterday|now) itself\b", r"\1"),
        (r"\bpreponed (it|them|this|that)\b", r"brought \1 forward"),
        (r"\bprepone (it|them|this|that)\b", r"bring \1 forward"),
        (r"\bpreponed\b", "brought forward"),
        (r"\bprepone\b", "bring forward"),
        (r"\b(do|does|did|doing) the needful\b", r"\1 what is needed"),
        (r"\brevert(?: back)? to (you|me|us|him|her|them)\b", r"get back to \1"),
        (r"\breverted(?: back)? to (you|me|us|him|her|them)\b", r"got back to \1"),
        (r"\byour good name\b", "your name"),
        (r"\b(I|we) gave (?=(?:(?:my|our|the|an|a|one|final|last|first|entrance|board|semester) )*(?:exam|test)s?\b)", r"\1 took "),
    )
]


def standard(text: str) -> str:
    """Put the standard words in place of phrases that are surely not standard English."""
    for phrase, better in _NOT_STANDARD:
        text = phrase.sub(better, text)
    return text


def spelled_out(question: str, answer: str) -> bool:
    """Did they say single letters? Saaras writes some of them as words, such as "and" for N and "why" for Y."""
    about_spelling = "spell" in f"{question} {answer}".lower()
    needed = 3 if about_spelling else 4
    row = 0
    for word in re.findall(r"[\w']+", answer.lower()):
        is_letter = len(word) == 1 and word.isalpha() or about_spelling and word in SOUNDS_LIKE_A_LETTER
        row = row + 1 if is_letter else 0
        if row >= needed:
            return True
    return False


def used(fix: Fix, answer: str) -> bool | None:
    """Did they say it the better way this time? None if they said something else."""
    if fix.said is None:
        close = SequenceMatcher(None, plain(fix.better).split(), plain(answer).split()).ratio()
        return True if close >= CLOSE_ENOUGH else None
    return said_better(fix.said, fix.better, answer)


def said_better(said: str, better: str, answer: str) -> bool | None:
    """None if they said neither."""
    if contains(said, better) and contains(answer, said):  # "Discuss about it" also has "discuss" in it.
        return False
    if contains(answer, better):
        return True
    return False if contains(answer, said) else None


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
    return " ".join(w for w in text.split() if not is_filler(w) and w.lower().strip(".,!") not in LAUGHS)


def _words(text: str) -> list[str]:
    """The words alone, without punctuation, fillers or stutters."""
    words = [w for w in re.findall(r"[\w']+", text.replace("’", "'")) if not is_filler(w)]
    return [w for i, w in enumerate(words) if i == 0 or w.lower() != words[i - 1].lower() or w.lower() in {"very", "really"}]
