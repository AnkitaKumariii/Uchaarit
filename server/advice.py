"""In interview practice, the coach also helps with the answer itself, not only its grammar.

It asks for the one thing that is missing, as an interviewer would, and says why it matters. What they say next is
an ordinary answer. The words are fixed, and Prism only decides whether something is missing.
"""

from dataclasses import dataclass

Question = tuple[str, str, str]  # For Prism: the question, when it is yes, and when it is no.


@dataclass(frozen=True)
class Advice:
    """Prism gets two simple questions, because it was often wrong about one that asked if something is missing."""

    needed: Question
    there: Question
    asks: str
    note: str  # For the page and the report.
    praise: str  # Once they have added it.


# The first one that is missing is the one they hear about.
ADVICE = {
    "own_part": Advice(
        (
            "Is answer about work that a team or a group did together?",
            "answer says that we, our team or a group made or did something",
            "answer is only about the speaker, or it is not about work that was done",
        ),
        (
            "Does the speaker say what they did personally?",
            "answer has something that I did, such as I built, I wrote, I called or my part was",
            "answer only says what we or the team did, or that everyone did it together",
        ),
        "I can see what the team did, but not what you did. What was your own part?",
        "Say what you did yourself, not only what the team did.",
        "Good, now I can see your own part.",
    ),
    "example": Advice(
        (
            "Does the speaker praise themselves by naming a strength, a skill or a quality?",
            "answer says that the speaker is or has something good, such as hardworking, honest, a quick learner or "
            "leadership skills",
            "answer names no strength of the speaker, for example an introduction, a plan, a reason or a story",
        ),
        (
            "Does the speaker tell about something that really happened?",
            "answer has a real event or action, such as last year I taught my cousin, or I stayed late to finish it",
            "answer only has general statements about what the speaker is like",
        ),
        "One real example would make me believe that. Tell me about a time that shows it.",
        "Give one real example that shows it.",
        "Good, that example makes it real.",
    ),
    "result": Advice(
        (
            "Does the speaker tell how they worked on a problem or a project?",
            "answer tells about a past problem or project, and the steps that were taken",
            "answer is an introduction, an opinion, a plan or a general statement",
        ),
        (
            "Does the speaker say how it ended, or what came of the work?",
            "answer says what happened in the end, such as it worked, it never crashed again, we won, "
            "or what is true now because of the work, such as how many people use it, or what they learned",
            "answer stops at the steps that were taken, with nothing about what happened after them",
        ),
        "That story needs its ending. What changed because of what you did?",
        "Say how it ended, or what changed because of you.",
        "Good, now the story has an ending.",
    ),
}
