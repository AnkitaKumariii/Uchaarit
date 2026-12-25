"""Help for a learner who is stuck: they say it in their own language, and get it back in simple English."""

from dataclasses import dataclass

from sarvamai import AsyncSarvamAI

from .chatlog import note
from .config import Settings


@dataclass(frozen=True)
class Language:
    name: str
    code: str  # For Mayura and Bulbul.
    heard_as: str = ""  # For Saaras, where its code is different.

    @property
    def listen_code(self) -> str:
        return self.heard_as or self.code


# The web page has the same list, in web/src/languages.ts.
LANGUAGES = {
    language.code: language
    for language in (
        Language("Hindi", "hi-IN"),
        Language("Bengali", "bn-IN"),
        Language("Gujarati", "gu-IN"),
        Language("Kannada", "kn-IN"),
        Language("Malayalam", "ml-IN"),
        Language("Marathi", "mr-IN"),
        Language("Odia", "od-IN", heard_as="or-IN"),
        Language("Punjabi", "pa-IN"),
        Language("Tamil", "ta-IN"),
        Language("Telugu", "te-IN"),
    )
}

LONGEST = 1000  # Letters. Mayura takes no more.

SIMPLE_PROMPT = """
You help someone in India who is learning to speak English. They got stuck, so they said their answer in their own
language. You get an English translation of it. Turn it into one sentence that they can easily say aloud.

- Keep their meaning. Never add a fact, a reason or a feeling that is not in the translation.
- At most 15 words. If they said a lot, keep the main point.
- Use short, everyday words and correct spoken English. No idioms, and nothing formal.
- Keep names of people, places, food and festivals.
- Speak as them, so "I" stays "I". If they asked something, keep it a question.
- If they had started in English, use their beginning if it fits.

Reply with the sentence alone.

Examples:
Question: Why were you absent yesterday?
Translation: Due to my mother's ill health, I was unable to attend college yesterday.
Sentence: I missed college yesterday because my mother was sick.
Question: What did you learn from the project?
Started: I learned that
Translation: If everyone divides the work amongst themselves, then the work gets completed on time.
Sentence: I learned that we finish on time when we share the work.
Question: What do you do in the evening?
Translation: I do not understand what I should say.
Sentence: I don't know what to say.
""".strip()


def to_simplify(question: str, started: str, translation: str) -> str:
    lines = [f"Question: {question}", f"Started: {started}" if started else "", f"Translation: {translation}"]
    return "\n".join(line for line in lines if line)


async def translate(client: AsyncSarvamAI, settings: Settings, text: str, language: Language) -> str:
    response = await client.text.translate(
        input=text[:LONGEST],
        source_language_code=language.code,
        target_language_code="en-IN",
        model=settings.translate_model,
        mode="modern-colloquial",
    )
    english = response.translated_text.strip()
    note("OWN", f'{language.name}: "{text}" means "{english}"')
    if not english:
        raise RuntimeError("The translation came back empty")
    return english
