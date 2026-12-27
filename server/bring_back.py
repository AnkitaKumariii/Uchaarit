"""Tomorrow's question, from today's mistake: a corrected phrase comes back in a new question.

The web page remembers the phrases, in web/src/memory.ts, and for people who are
signed in also in their account. It sends one when a chat starts.
"""

import json
from dataclasses import dataclass

from .fixes import LONGEST_SPOKEN, tidy

WELCOMES = (
    "Welcome back. Last time we practised: {phrase}",
    "Good to hear you again. Last time, you learned to say: {phrase}",
    "Hello again. Here is one from last time: {phrase}",
    "Hi, welcome back. Let's use this one again: {phrase}",
    "Nice to have you back. Let's start with this one: {phrase}",
    "Hey, you're back! Let's see if you remember this one: {phrase}",
    "Hello! Here is one to remember: {phrase}",
)

LONGEST = 100  # Letters. A page sends the phrase, so it could be anything.
LONGEST_ALOUD = LONGEST_SPOKEN  # Words. A longer sentence is too much before a question.
WITHOUT_IT = "Welcome back. Let's practise something from last time."

QUESTION_PROMPT = """
You are an English coach. Last time, a learner made a mistake and learned the better way to say it. Write one
new question that they will naturally answer with the same grammar or the same words, so that they practise it again.

- At most 15 words, in simple, standard spoken English.
- Start with what, how, who, where, which, why or tell me. Never ask a question that yes or no can answer.
- Make it about a different event or thing from their sentence, but one that any student could talk about.
- For a mistake in the past tense, ask about something finished. For one in the present, ask about daily life.
- For one with "not", such as "didn't" or "can't", ask for one thing they did not do or cannot do.
- It must make sense to a student or job seeker you know nothing about. Never assume what they did or what is near them.
- Do not mention grammar, the mistake or the last chat.

Reply with the question alone.

Examples:
Setting: an everyday chat
They said: I have went to
Better: I went to
Question: Where did you go the last time you had a free day?
Setting: an everyday chat
They said: he go to
Better: he goes to
Question: What does your best friend do every morning?
Setting: an everyday chat
They said: I can't able to
Better: I can't
Question: What is one thing you can't do without your phone?
Setting: a job interview
They said: since two years
Better: for two years
Question: Which skill have you practised the longest, and for how long?
Setting: a job interview
They said: good in maths
Better: good at maths
Question: What are you good at that would help you in this job?
""".strip()

# For Prism: the question, when it is yes, and when it is no.
GOT_IT_RIGHT = (
    "A learner once said mistake, and was taught better. Does new_answer now get the same point of grammar right?",
    "new_answer uses the grammar or words taught in better, and uses them correctly, even about another topic",
    "new_answer has the same kind of mistake again, or it has no place where that grammar or those words are used",
)


@dataclass(frozen=True)
class Phrase:
    said: str
    better: str
    aloud: str  # The better words in their sentence, with its full stop.
    hello: str = WELCOMES[0]

    @property
    def sentence(self) -> str:
        """Empty if it is too long to say, or not a whole sentence. The better words alone would make little sense."""
        return self.aloud if self.aloud.endswith((".", "?", "!")) and len(self.aloud) <= 2 * LONGEST and len(self.aloud.split()) <= LONGEST_ALOUD else ""

    def welcome(self, question: str) -> str:
        return f"{self.hello.format(phrase=self.sentence) if self.sentence else WITHOUT_IT} {question}"


def read_phrase(message: str) -> Phrase | None:
    """The phrase the page sent, or None if it is not one."""
    try:
        sent = json.loads(message)
        said, better = tidy(sent["said"]), tidy(sent["better"])
        aloud = " ".join(sent["aloud"].split())
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if not said or not better or max(len(said), len(better)) > LONGEST:
        return None
    return Phrase(said, better, aloud)
