"""Their own language, in three ways.

- They are stuck, so they say it in their own language and get it back in simple English.
- They did not understand the coach, so its last words are translated.
- They did not understand a correction, so it is explained.
"""

import asyncio
import re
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


EXPLAIN_PROMPT = """
You explain English to someone whose first language is {language}. They said something wrong in English, and a teacher
corrected it. Explain the correction in simple, everyday spoken {language}, as a kind friend would.

- Write in {language}, in its own script. Keep every English word that you talk about in English letters, inside
  double quotation marks.
- First say what to say instead of what: quote the words after Wrong, and the words after Right, exactly as they are.
- Then give the teacher's reason. Say only what it says. Never add a rule or a reason of your own.
- If there is no reason, say what the words after Right mean, and nothing about grammar.
- At most three short sentences. No lists, no headings and no greeting.

Reply with the explanation alone.
""".strip()

EXPLAIN_FULLER_PROMPT = """
You explain English to someone whose first language is {language}. They gave a very short answer in English, with no
mistake in it, and a teacher showed them a fuller way to say it. Write in simple, everyday spoken {language}, as a kind
friend would.

- Write in {language}, in its own script. Quote the fuller sentence once, exactly as it is, in English letters and
  inside double quotation marks.
- Say what the fuller sentence means, and that a whole sentence sounds more confident than a word or two.
- Never say that their answer was wrong.
- At most two short sentences. No lists, no headings and no greeting.

Reply with the explanation alone.
""".strip()


def to_explain(answer: str, said: str | None, better: str, why: str) -> str:
    if said is None:
        return f"Their answer: {answer}\nFuller: {better}"
    return f"Their answer: {answer}\nWrong: {said}\nRight: {better}\nReason: {why or '(none)'}"


def to_simplify(question: str, started: str, said: str, translation: str) -> str:
    beginning = [f"Started: {started}"] if started else []
    return "\n".join(
        [f"Question: {question}", *beginning, f"Their own words: {said}", f"Translation: {translation}"]
    )


async def translate(client: AsyncSarvamAI, settings: Settings, text: str, language: Language) -> str:
    """From their language into English."""
    english = await _translate(client, settings, text, language.code, "en-IN")
    note("OWN", f'{language.name}: "{text}" means "{english}"')
    return english


# After a colon, the coach says English words that they are learning, as in "You said: I have went." Translated, they
# would lose the very thing they are about.
_ENGLISH_TO_LEARN = re.compile(r"(?<=:) ([^.?!]+)[.?!]?")


async def translate_coach(client: AsyncSarvamAI, settings: Settings, text: str, language: Language) -> str:
    """What the coach said, in their language."""

    async def part(number: int, words: str) -> str:
        words = words.strip()
        if number % 2:  # Every second one is what the pattern found.
            return f'"{words}".'
        return words and await _translate(client, settings, words, "en-IN", language.code)

    parts = await asyncio.gather(*(part(*each) for each in enumerate(_ENGLISH_TO_LEARN.split(text))))
    return " ".join(filter(None, parts))


async def _translate(client: AsyncSarvamAI, settings: Settings, text: str, source: str, target: str) -> str:
    response = await client.text.translate(
        input=text[:LONGEST],
        source_language_code=source,
        target_language_code=target,
        model=settings.translate_model,
    )
    if not (translated := response.translated_text.strip()):
        raise RuntimeError("The translation came back empty")
    return translated
