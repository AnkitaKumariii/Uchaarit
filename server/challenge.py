"""What makes a good 45-second talk, and how it is checked. challenge_session.py runs one."""

from __future__ import annotations

import re

from .fixes import Fix, contains, tidy, without_fillers

# For Prism: the question, when it is yes, and when it is no. The page names them in web/src/topics.ts.
PARTS = {
    "point": (
        "Does the speaker give a clear answer to the topic?",
        "talk says what the speaker thinks, likes or would do, such as I think, yes, my favourite is, or first I would",
        "talk never answers the topic, or only repeats it",
    ),
    "reason": (
        "Does the speaker give a reason?",
        "talk says why, for example with because, so or that is why, or by naming something good or bad about it",
        "talk only states things, and never says why",
    ),
    "example": (
        "Does the speaker give an example?",
        "talk has a particular case, event, person or place, such as last year in my college, or my uncle's shop",
        "talk only has general statements",
    ),
    "ending": (
        "Does the talk have an ending?",
        "the last sentence of talk sums up or closes it, such as so that is why I think so, in short, or thank you",
        "talk stops partway through a thought, or right after one more reason, detail or example",
    ),
}

BEST_SENTENCE = """
You get numbered sentences from a short talk by someone who is learning to speak English. Which one is the
strongest: clear, specific and about the topic? Reply with its number alone.
""".strip()
SHORTEST_BEST, LONGEST_BEST = 5, 35  # Words.


# Prism takes a last sentence such as "Also he should call the police." for an ending.
_ONE_MORE = re.compile(r"(and |um,? |uh,? )*(also|another|secondly|thirdly)\b", re.IGNORECASE)


def stops_on_one_more(talk: str) -> bool:
    return bool(_ONE_MORE.match(re.split(r"[.!?।]\s+", talk.strip())[-1]))


def covers(point: str) -> tuple[str, str, str]:
    return (
        f'Does the talk cover this: "{point}"',
        "talk says this or answers it, even briefly, in simple words or with an example",
        "talk has nothing about this",
    )


def sentences_of(talk: str, mistakes: list[Fix]) -> list[str]:
    """Whole sentences with none of the mistakes, in their own words but without "um" and "uh"."""
    sentences = [without_fillers(s) for s in re.findall(r"[^.!?।]+[.!?।]+", talk)]
    sentences = [s[:1].upper() + s[1:] for s in sentences]
    return [
        s
        for s in sentences
        if SHORTEST_BEST <= len(tidy(s).split()) <= LONGEST_BEST and not any(contains(s, m.said) for m in mistakes if m.said)
    ]
