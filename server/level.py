"""The learner's level of English, which they choose. It sets how the coach talks and how much it corrects."""

from dataclasses import dataclass

from .fixes import Fix, plain

_ARTICLES = {"a", "an", "the"}


@dataclass(frozen=True)
class Level:
    talk: str = ""  # For the chat model: how to speak to them.
    questions: str = ""  # The same, for the model that writes a mock interview's questions.
    lets_small_slips_go: bool = False  # Until the report.
    offers_choice: bool = False  # They get a choice of two at once, and need not find the better words alone.
    polishes: bool = False  # A correct sentence may still get a more natural way to say it.

    def worth_saying(self, mistakes: list[Fix]) -> Fix | None:
        """The one mistake to talk about now. The surest comes first."""
        return next((fix for fix in mistakes if not (self.lets_small_slips_go and is_small(fix))), None)


LEVELS = {
    "beginner": Level(
        talk=(
            "They are a beginner, so this matters more than anything above about how you speak. Use only the most common "
            "English words, in short sentences of at most 8 words. Use no idioms and no phrasal verbs. Ask about facts "
            "and everyday things that a few easy words can answer, and never for an opinion on a big subject."
        ),
        questions="They are a beginner in English. Use at most 10 words in each question, and only very common ones.",
        lets_small_slips_go=True,
        offers_choice=True,
    ),
    "intermediate": Level(),
    "advanced": Level(
        talk=(
            "They speak English well, so talk as you would to a fluent adult: a natural, richer choice of words, and "
            "a common idiom now and then. Ask questions that take some thought, such as why, what if, or how two "
            "things compare. Your question may be a little longer than the rules above say, up to 25 words in total."
        ),
        questions="They speak English well. Ask questions that need a reasoned answer.",
        polishes=True,
    ),
}
USUAL = "intermediate"


def is_small(fix: Fix) -> bool:
    """Only "a", "an" or "the" is missing, extra or swapped. Everyone still understands them."""
    said, better = ([word for word in plain(words or "").split() if word not in _ARTICLES] for words in (fix.said, fix.better))
    return bool(fix.said) and said == better
