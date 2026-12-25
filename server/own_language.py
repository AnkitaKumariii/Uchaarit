"""Help for a learner who is stuck: they say it in their own language, and get it back in simple English."""

from dataclasses import dataclass

from sarvamai import AsyncSarvamAI

from .chatlog import note
from .config import Settings


@dataclass(frozen=True)
class Language:
    name: str
    code: str  # For Sarvam Translate and Bulbul.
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

LONGEST = 2000  # Letters. Sarvam Translate takes no more.

SIMPLE_PROMPT = """
You help someone who is learning to speak English. They got stuck, so they said their answer in their own
language. You get their own words, and an English translation that may have mistakes. Where the two differ, trust their
own words. Give them one English sentence that they can easily say aloud.

- Keep their meaning, above all who did what, and to whom. Never add a fact, a reason or a feeling.
- Keep every person they mention.
- At most 15 words. If they said a lot, keep the main point.
- Use short, everyday words and correct, standard spoken English. No idioms, and nothing formal.
- Keep names of people, places, food and festivals.
- Speak as them, so "I" stays "I". If they asked something, keep it a question.
- If they had started in English, use their beginning if it fits.

Reply with the sentence alone.

Examples:
Question: How was the match on Sunday?
Their own words: भाई की शादी थी तो मैं match खेलने नहीं जा पाया
Translation: Due to the wedding, my brother was unable to attend the match.
Sentence: I missed the match because it was my brother's wedding.
Question: What did you learn from the project?
Started: I learned that
Their own words: सब लोग मिलकर काम करें तो time पर पूरा हो जाता है
Translation: If everyone divides the work amongst themselves, then the work gets completed on time.
Sentence: I learned that we finish on time when we share the work.
Question: What do you do in the evening?
Their own words: என்ன சொல்வது என்று தெரியவில்லை
Translation: I do not understand what I should say.
Sentence: I don't know what to say.
""".strip()


def to_simplify(question: str, started: str, said: str, translation: str) -> str:
    beginning = [f"Started: {started}"] if started else []
    return "\n".join(
        [f"Question: {question}", *beginning, f"Their own words: {said}", f"Translation: {translation}"]
    )


async def translate(client: AsyncSarvamAI, settings: Settings, text: str, language: Language) -> str:
    response = await client.text.translate(
        input=text[:LONGEST],
        source_language_code=language.code,
        target_language_code="en-IN",
        model=settings.translate_model,
    )
    english = response.translated_text.strip()
    note("OWN", f'{language.name}: "{text}" means "{english}"')
    if not english:
        raise RuntimeError("The translation came back empty")
    return english
