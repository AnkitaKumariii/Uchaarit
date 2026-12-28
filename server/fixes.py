"""Finds the exact words that changed between an answer and its corrected version.

This is plain code on purpose. When the model was asked to quote its own fix, it
sometimes quoted a mistake that was not there.
"""

import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher

from .delivery import is_filler

_LENGTH_OF_TIME = re.compile(
    r"\bsince ((?:the last |the past )?(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|many|several|a few|so many)"
    r" (?:minute|hour|day|week|month|year)s?)\b(?! ago)",
    re.IGNORECASE,
)

CLOSE_ENOUGH = 0.7  # How much of a fuller sentence they must repeat, from 0 to 1.
LONGEST_SPOKEN = 14  # Words. A longer sentence is hard to say back.
SOUNDS_LIKE_A_LETTER = {"and", "are", "be", "bee", "ex", "eye", "in", "jay", "kay", "oh", "sea", "see", "tea", "why", "you"}
LAUGHS = {"ha", "haha", "hahaha", "heh", "hehe"}
LONGEST_FIX = 10  # Words. Anything longer is a rewrite, not one fix.


@dataclass(frozen=True)
class Change:
    said: str
    better: str


# Before a sentence with a mistake put right, and before a fuller way to say a short answer.
CORRECTED = (
    "It's better to say",
    "Say it like this",
    "A better way",
    "Here is how to say it",
    "Let me put that right",
    "Next time, say",
    "Let me say that again for you",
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


# Before another way to say a whole sentence.
NATURAL = (
    "You could say",
    "A more natural way to say it",
    "Another way to say it",
    "Or you could say",
    "People often say it like this",
)


@dataclass(frozen=True)
class Fix:
    said: str | None  # None when nothing was wrong, and better is a fuller way to say it all.
    better: str
    why: str = ""
    chance: float = 1.0  # How sure Prism was that it is right.
    aloud: str = ""  # Their sentence put right. Empty if we are not sure that it is a good whole sentence.
    instead_of: str = ""  # Their own sentence, when better is another, more natural way to say all of it.
    guess: bool = False  # Their words were too broken to correct, so better is what they probably meant.
    big: bool = False  # The coach says a big one aloud. A small one is only shown under the chat.

    @property
    def sentence(self) -> str:
        """What to say instead: their sentence if there is one. A few words alone get no capital letter, because they are not one."""
        return self.aloud or (f"{self.better.rstrip('.?!')}." if self.said else ended(self.better))

    @property
    def sentence_before(self) -> str:
        """The same sentence with this one mistake in it. Any other mistakes are already put right, so that there is only
        one to find."""
        return swap(self.aloud, self.better, self.said).rstrip(".?!") if self.said and self.aloud else self.said or ""

    def spoken(self, way: int = 0) -> str:
        """The way is any number, so that the coach does not begin each one with the same words."""
        if self.said is None:
            ways = NATURAL if self.instead_of else FULLER
            return f"{ways[way % len(ways)]}: {ended(self.better)}"
        if not self.aloud:
            return f"You said: {self.said}. The right words are: {self.better}."
        return f"{CORRECTED[way % len(CORRECTED)]}: {self.aloud}"

    def as_dict(self) -> dict:
        return {
            "said": self.said,
            "better": self.better,
            "why": self.why,
            "aloud": self.aloud if self.said else ended(self.better),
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
            found.append(Change(" ".join(said), " ".join(better)))
    return found


def shorter(change: Change) -> list[Change]:
    """The change, and then without the word after it or before it. That word can be in the next sentence."""
    said, better = change.said.split(), change.better.split()
    found = [change]
    if min(len(said), len(better)) > 2:
        if said[-1] == better[-1]:
            found.append(Change(" ".join(said[:-1]), " ".join(better[:-1])))
        if said[0] == better[0]:
            found.append(Change(" ".join(said[1:]), " ".join(better[1:])))
    return found


def swap(text: str, words: str, others: str) -> str:
    """The text with the first of these words changed to the others. "To" is not found inside "together", and a comma or a
    capital letter makes no difference."""
    pattern = r"\W+".join(re.escape(word) for word in words.split())
    return re.sub(rf"(?<!\w){pattern}(?!\w)", lambda _: others, text, count=1, flags=re.IGNORECASE)


def has(sentence: str, words: str) -> bool:
    """Commas and capital letters make no difference."""
    return swap(sentence, words, "") != sentence


def without_question(text: str, answer: str) -> str:
    """105B sometimes writes the coach's question before the learner's sentence."""
    sentences = re.split(r"(?<=[.?!])\s+", text.strip())
    while len(sentences) > 1 and sentences[0].endswith("?") and "?" not in answer:
        sentences.pop(0)
    return " ".join(sentences)


def ended(text: str) -> str:
    """As a written sentence, with a capital letter and a full stop."""
    text = text.strip()
    return text[:1].upper() + text[1:] + ("" if text.endswith((".", "?", "!")) else ".")


def shares_a_word(text: str, answer: str) -> bool:
    """Or a form of one, such as "slept" for "sleep". A sentence without any is made up."""
    starts = {word[:3] for word in plain(answer).split() if word not in {"i", "a", "the", "to"}}
    return any(word[:3] in starts for word in plain(text).split())


def words_changed(fixes: list[Fix]) -> int:
    """How many words were wrong, missing or extra."""
    count = 0
    for fix in fixes:
        said, better = Counter(plain(fix.said or "").split()), Counter(plain(fix.better).split())
        count += max((said - better).total(), (better - said).total())
    return count


def closest(sentence: str, answer: str) -> str:
    """The part of the answer that the sentence is another way to say."""
    words = set(plain(sentence).split())
    return max(re.split(r"(?<=[.?!])\s+", without_fillers(answer)), key=lambda part: len(words.intersection(plain(part).split())))


def short_sentences(text: str) -> list[str]:
    """Those that are short enough to say."""
    found = re.split(r"(?<=[.?!])\s+", text.replace("’", "'").strip())
    return [ended(s) for s in found if 1 < len(s.split()) <= LONGEST_SPOKEN]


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
        (r"\bboth (?:of )?(you|us|them) (three|four|five|six|seven|eight|nine|ten|[3-9]|10)\b", r"all \2 of \1"),
        (r"\bstraight circle\b", "circle"),
        (r"\b(I|we) gave (?=(?:(?:my|our|the|an|a|one|final|last|first|entrance|board|semester) )*(?:exam|test)s?\b)", r"\1 took "),
    )
]


def standard(text: str) -> str:
    """Put the standard words in place of phrases that are surely not standard English."""
    for phrase, better in _NOT_STANDARD:
        text = phrase.sub(better, text)
    return text


def sound_alike(words: str, others: str) -> bool:
    """Such as "its" and "it's"."""
    return re.sub(r"[\W_]", "", words.lower()) == re.sub(r"[\W_]", "", others.lower())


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
