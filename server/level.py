"""The learner's level of English, which they choose. It sets how the coach talks and how much it corrects."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    talk: str = ""  # For the chat model: how to speak to them.
    others: str = ""  # For the people in a situation, such as a group discussion. See scene.py.
    asks: tuple[str, ...] = ()  # Kinds of questions. They take turns, because a list of them all was mostly ignored.
    questions: str = ""  # The same, for the model that writes a mock interview's questions.
    offers_choice: bool = False  # They get a choice of two at once, and need not find the better words alone.

    def rules(self, turn: int) -> str:
        return self.talk.format(ask=self.asks[turn % len(self.asks)]) if self.asks else self.talk


LEVELS = {
    "beginner": Level(
        talk=(
            "They are a beginner. This matters more than the rules above about how you speak. Use only easy words that a "
            "child of eight knows, no idioms, and at most 8 words in a sentence. This time, {ask}."
        ),
        others=(
            "The learner is a beginner. This matters more than the rules above. Use only easy words that a child of eight "
            "knows, no idioms, and at most 8 words in a sentence."
        ),
        asks=(
            "ask who, where or when, so that one or two words are enough to answer",
            "ask them to choose between two simple things that fit what they said",
            "ask what happened next or what something was like, in at most 6 words",
        ),
        questions="They are a beginner in English. Use at most 10 words in each question, and only very common ones.",
        offers_choice=True,
    ),
    "intermediate": Level(),
    "advanced": Level(
        talk=(
            "They speak English well. This matters more than the rules above about how you speak. Talk as you would to a "
            "fluent adult, with a rich and exact choice of words. Your question must take some thought to answer, and may "
            "have up to 20 words. Never ask only what happened or how it felt. This time, {ask}."
        ),
        others=(
            "The learner speaks English well. Talk to them as you would to a fluent adult, with an exact choice of words, "
            "and with points and questions that take some thought to answer."
        ),
        asks=(
            "ask what they would do, or how things would be, if one thing about it were different",
            "ask for their opinion on a wider matter that it is an example of",
            "ask how it compares with something else, or with how it used to be",
            "ask them to argue for a choice that it involves, or to explain why people see it differently",
        ),
        questions="They speak English well. Ask questions that need a reasoned answer.",
    ),
}
USUAL = "intermediate"
