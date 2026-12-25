"""In interview practice, the coach also helps with the answer itself, not only its grammar.

It asks for the one thing that is missing, as an interviewer would, and says why it matters. What they say next is
an ordinary answer. The words are fixed, and Prism only decides whether something is missing.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Advice:
    missing: tuple[str, str, str]  # For Prism: the question, when it is yes, and when it is no.
    asks: str
    note: str  # For the page and the report.
    praise: str  # Once they have added it.


# The first one that is missing is the one they hear about. An answer without them in it is the biggest problem.
ADVICE = {
    "own_part": Advice(
        (
            "A candidate is answering an interview question aloud. Does answer leave out what the candidate did personally?",
            "answer describes work done by a team, or a project, and only says what we, our team or the project did",
            "answer says what the candidate did, for example I built, I wrote or my part was, or it is not about work "
            "done with others",
        ),
        "I can see what the team did, but not what you did. What was your own part?",
        "Say what you did yourself, not only what the team did.",
        "Good, now I can see your own part.",
    ),
    "example": Advice(
        (
            "A candidate is answering an interview question aloud. Does answer make a claim about the candidate with "
            "nothing to back it up?",
            "answer claims a strength, a skill or a quality, such as hard-working or a good leader, and gives no "
            "example, detail or fact that shows it",
            "answer gives an example, a detail or a fact, or it claims no strength, skill or quality, such as an "
            "introduction, a plan or small talk",
        ),
        "One real example would make me believe that. Tell me about a time that shows it.",
        "Give one real example that shows it.",
        "Good, that example makes it real.",
    ),
    "result": Advice(
        (
            "A candidate is telling an interviewer aloud about something they did. Does the story stop before its ending?",
            "answer tells what the candidate did about a problem or in a project, and says nothing about how it "
            "ended or what changed",
            "answer says how it ended, what changed or what they learned, or it is not a story about something they did",
        ),
        "That story needs its ending. What changed because of what you did?",
        "Say how it ended, or what changed because of you.",
        "Good, now the story has an ending.",
    ),
}

ADDED = (
    "An interviewer asked a candidate to add something to their answer. Does new_answer give what was asked for?",
    "new_answer gives something that fits asked_for, even with bad grammar or in few words",
    "new_answer is about something else, says they do not know, or is still only general",
)
