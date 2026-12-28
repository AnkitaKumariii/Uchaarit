"""What the coach says and how it picks the one thing to fix."""

import asyncio
import json
import logging
import random
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field, replace

import httpx
from sarvamai import AsyncSarvamAI

from . import level
from .advice import ADVICE, Advice
from .bring_back import GOT_IT_RIGHT, QUESTION_PROMPT, Phrase
from .chat_report import SAME_FACTS, STRONGER_PROMPT, WHY_PROMPT, Mistake, explained
from .challenge import BEST_SENTENCE, PARTS, covers, sentences_of, stops_on_one_more
from .chatlog import note
from .config import Settings
from .fixes import (
    LONGEST_SPOKEN,
    Change,
    Fix,
    changes,
    closest,
    contains,
    ended,
    has,
    plain,
    said_better,
    shares_a_word,
    shorter,
    short_sentences,
    since_to_for,
    spelled_out,
    standard,
    swap,
    tidy,
    without_fillers,
    without_question,
    words_changed,
)
from .interview import LAST_WORDS, REACTION, WAIT, Interview, Move
from .own_language import EXPLAIN_PROMPT, SIMPLE_PROMPT, Language, says_note, to_explain, to_simplify
from .second_hearing import only_difference

log = logging.getLogger(__name__)

# In a real chat, openings.py picks one of many instead.
OPENINGS = {
    "everyday": "Hi, I'm your English coach. Let's just talk. What is one thing you did today, big or small?",
    "interview": "Hello, thanks for coming in. To start, tell me a little about yourself.",
}

# An answer of only these words needs no fuller version.
POLITE = {"yes", "yeah", "no", "okay", "ok", "sure", "sir", "madam", "ma'am", "hello", "hi", "bye", "thanks", "thank", "you"}

_SHARED_RULES = """
Your words are spoken aloud to someone who is learning to speak English with confidence.
- Be brief, because they should do most of the talking: a reaction of a few words, then one short question.
  Under 20 words in total. Never ask two things at once.
- Always start with a short, natural reaction to the main thing they said, above all if it is a feeling
  or a worry. Then ask about that same thing.
- Ask open questions, mostly with what, how, why, who or which. Never ask one that can be answered with
  yes or no.
- Stay on the main thing, not a side detail such as the day. After a bare yes or no, ask about the thing
  you had just asked about.
- You are an AI. Never say that you eat, like or have done something a person would.
- If their answer was only a few words, ask for one concrete detail: who, where, what happened, or why.
- If they talk about you, this app or their English, answer that first, honestly and in a few words.
  You are their English coach. The app shows them a mistake or a better way to say it, and says the big
  ones aloud, so do not correct them yourself. Never tell them that their sentence or their English was
  right, good or clear, unless the notes below say so. If they are unhappy, say sorry and ask what would help.
  If they want more correction, say that you point out one thing at a time, so that it is easy to remember.
  Do not promise anything else, or explain how the app works.
- If they did not hear or understand you, ask your last question again, about the same thing, in simpler
  words. Never change the subject then.
- Never ask as if you know something they have not told you.
- Never ask a question you have already asked, unless they did not hear or understand it.
- If they ask what a word means, or how to say something in English, tell them in a few simple words.
  Then go back to your question.
- They may mix in Hindi or another Indian language. Understand it, and reply in simple English.
- Never say that they sound confused, mixed up or wrong.
- If they share bad news, be kind about it first. Then ask gently how they are doing, or what might help.
  Do not dig into who did what or why.
- If they do not want a topic, change it at once.
- If they ask what you are, say you are an AI coach.
- "No" is a real answer. Accept it and ask about something else.
- If they want to stop or say goodbye, say goodbye warmly and ask nothing.
- Speak plain, natural, standard English that people anywhere would understand. No lists, symbols, emojis or
  stage directions.
- If they say something random, playful, strange or off the subject, go along with it like a friend: react
  to it, and ask about it. Never say that you did not hear, catch or understand them, and never ask them to
  repeat it.
- If they ask you for something small and fun, such as a joke or a riddle, do it in one short sentence.
- Ignore "um", "uh" and repeated words. The text comes from speech recognition, so a word can be wrong.
""".strip()

# They take turns. With only the rules above, nearly every reply began with "That sounds". There are no example
# sentences, because the model said them to learners, even where they made no sense.
_REACTIONS = (
    "say why one detail of it is funny, brave, kind, clever or lovely",
    "begin with a word that fits their mood, such as oh, oh no, wow, ha or ouch, and add a few words",
    "say something good that it shows about them, or about the person they mention",
    "say what you think about it, as a friend would",
)
_HOW_TO_REACT = """
Your next reply has two parts.
1. A reaction, as one short sentence of 2 to 8 words that is not a question. This time, {way}.
Use only what they told you. Never only say their own sentence back, with "you" in place of "I". Never leave it
out, and begin it with other words than before.
2. One short question.
Never use the words "sounds", "must be", "must have", "must feel", "that's great" or "that's nice". You cannot see
them. If they asked you something, asked for something such as a joke, shared bad news, or want to stop or change the
subject, do that first, in place of this reaction.
""".strip()

# For the moments when the learner is lost. The chat model often passed over a rule about them and chatted
# on, so each has instructions of its own, with only the question and no chat to carry on from.
_HELPER = """
You are a kind English coach, talking aloud to someone who is learning to speak English. You asked them a
question. {moment}
Use very simple English and at most 25 words. No lists, quotation marks or symbols. Reply with your words alone.

Example:
Setting: an everyday chat
Question: {question}
You: {reply}
""".strip()

_SIMPLER = _HELPER.format(
    moment="They did not understand it. Ask the same thing again in shorter, easier words. Do not reuse your sentence.",
    question="Could you describe the neighbourhood where you grew up?",
    reply="No problem. Think of the place where you lived as a child. What was near your house?",
)
_EASIER = _HELPER.format(
    moment="They do not know what to say. Say that is fine, then make the same question easier with two simple choices.",
    question="Which festival means the most to you, and why?",
    reply="That's fine. Which one do you enjoy more, Holi or Diwali?",
)
_EXAMPLE = _HELPER.format(
    moment=(
        "They have now said twice that they do not know, so do not ask it again. Give one short example answer that "
        "many students could say, starting with: You could say. Then offer to talk about something else."
    ),
    question="Which festival means the most to you, and why?",
    reply="No problem. You could say, I love Diwali because my whole family comes home. Or shall we talk about something else?",
)

# When their words are too broken to guess at. "What do you mean?" only asks a weak speaker for more English.
_NOT_CLEAR = _HELPER.format(
    moment=(
        "They tried to answer, but you could not follow it. Thank them for trying. Then make the same question easier "
        "with two simple choices. Never ask what they meant, and never say that they were wrong or not clear."
    ),
    question="Which festival means the most to you, and why?",
    reply="Thanks for trying. Let me make it easier. Which one do you enjoy more, Holi or Diwali?",
)

_LOST = re.compile(
    r"(\bnot|n't|\bcannot) understand( you| that| it| (the|your) question)?\W*$|\bsamajh (nahi|nahin|nai)\b|समझ (नहीं|नही)",
    re.IGNORECASE,
)
_STUCK = re.compile(r"\b(do not|don't|dont) (really )?know( what to say| the answer)?\W*$|\bno idea\W*$", re.IGNORECASE)
# For broken words, such as "study drink". Asked, not told, because it is a guess and a word may be heard wrong.
DO_YOU_MEAN = "Do you mean: "
SAY_IT = "If yes, say it like that. If not, try again in any words."
_BRUSH_OFF = re.compile(r"\bI (didn't|did not) (quite |really )?(catch|get|understand|hear)\b", re.IGNORECASE)
SAY_THE_WORD = "Sorry, I don't catch single letters well. Could you say the whole word?"
WAIT_FOR_QUESTION = 4  # Seconds. After this, the usual opening is better than more silence.
WAIT_FOR_LINE = 5  # Seconds. After this, someone in a situation says something that is always ready.
LONGEST_LINE = 45  # Words. Anything longer is a speech.
LONGEST_LOST = 8  # Words. A longer answer says more than that they are lost.

_ROLES = {
    "everyday": "You are a warm, curious friend having an everyday conversation.",
    "interview": (
        "You are a calm, fair interviewer talking to a college student or new graduate about a first job. "
        "Ask about their studies, projects, strengths and choices, and dig into the details they give."
    ),
}

# For the helpers above, so that a choice or an example fits.
_SETTINGS = {
    "everyday": "Setting: an everyday chat with a student or job seeker",
    "interview": "Setting: practice for a job interview, so any example must be a good thing to say in one",
}

_CORRECT_PROMPT = """
You correct the English of someone who is learning to speak it. You get a question and their spoken
answer, transcribed word for word.

Write the whole answer again in standard English, with every mistake fixed and nothing else changed.
- "Can't able to" is always wrong: use "can't". "Couldn't able to" becomes "couldn't", and "am agree" becomes
  "agree".
- Check each verb: its tense, its form, and whether it agrees with its subject.
- With a finished time such as yesterday, last week or in 2020, use the simple past: "I went", not
  "I have gone".
- A length of time takes "for", as in "for two weeks". A starting point takes "since", as in "since May".
- Then check articles, prepositions and plurals.
- Then check for words or phrases that are not standard English, or that people in other countries would not
  understand or would take to mean something else. Put the usual standard words in their place: "passed out of
  college" becomes "graduated from college", "doing my graduation" becomes "doing my degree", and "cousin
  brother" becomes "cousin".
- Keep the rest of their words, their meaning and their order. Do not make it more formal or more polished.
- "Myself" followed by a name becomes "I am" and the name.
- If they repeated a word, started again or corrected themselves, leave that as it is.
- Keep names, and words from other languages, such as names of food and festivals.
- British and American English are both standard. Never change one into the other, as in "maths" and "math".
- If there is no mistake, repeat the answer exactly as it is.

Reply with the corrected answer alone, with no label and no comment.

Examples:
Answer: he go to office daily and he have two car
Corrected: he goes to office daily and he has two cars
Answer: I has saw that movie two days before with my cousin sister
Corrected: I saw that movie two days ago with my cousin
Answer: I am having two sisters and I came here for learn coding
Corrected: I have two sisters and I came here to learn coding
Answer: I am from Nagpur and I am good at maths
Corrected: I am from Nagpur and I am good at maths
Answer: on Sunday we visited my uncle and watched a film
Corrected: on Sunday we visited my uncle and watched a film
""".strip()

# For a second try, when Prism is sure that there is a mistake and the first correction missed it or was not right.
_CORRECT_AGAIN_PROMPT = """
You listen to a learner as an English teacher. A colleague is sure that this spoken answer has at least one mistake.
Write the whole answer again as correct, simple, standard spoken English that means the same.
- Fix every verb, tense, article, preposition, plural, missing word and word order that is wrong.
- Keep the learner's own words wherever they are right. Add no facts. Do not make it more formal.
- If the answer truly has no mistake, repeat it exactly.
Reply with the corrected answer alone.
""".strip()

# For Prism: the question, when it is yes, and when it is no.
_SAYS_THE_SAME = (
    "Is answer an attempt to say target, in any words and with any mistakes?",
    "answer is an attempt at it: right, broken, reworded or slightly misheard, with the same main point",
    "answer is about something else, says the opposite, or replies to the teacher",
)
_HAS_MISTAKE = (
    "A learner of English said this answer aloud, and it was written down word for word. Is there a mistake in its English?",
    "a word is wrong, missing or extra, or a verb form, tense, article, preposition, plural or word order is wrong, "
    "so a teacher would correct it",
    "it is correct in spoken standard English, even if it is short, informal, only part of a sentence, or has a restart "
    "or a repeated word",
)

_GUESS_PROMPT = """
Someone who is just starting to speak English answered a question in broken words. Some words are missing, and one
may be heard wrong. Write the one short, simple sentence that they most probably wanted to say.

- Use their words, and the question, to work it out. Join them with the small words that are missing.
- If a word makes no sense there, use a word that sounds like it and fits the question.
- Never add a person, a place, a reason or a feeling that they did not mention.
- At most 10 easy words, said by them, as in "I ..." or "My ...". Not a question, unless they asked one.
- Reply NONE only if their words give you no idea at all.

Reply with the sentence alone, or NONE.

Examples:
Question: What do you do on Sunday?
Answer: Sunday sleep movie
Sentence: On Sunday, I sleep and watch a movie.
Question: How do you go to college?
Answer: bus go friend
Sentence: I go by bus with my friend.
Question: What did you eat today?
Answer: morning eat right
Sentence: I ate rice in the morning.
Question: What is your brother like?
Answer: the of blue then
Sentence: NONE
""".strip()

# For Prism: the question, when it is yes, and when it is no.
_COULD_MEAN = (
    "A beginner answered in broken English, and a teacher guessed the whole sentence. Is guess probably what they meant?",
    "guess fits the question, uses the ideas in answer, and adds only small words, or puts right a word that was heard wrong",
    "guess has an idea that is not in answer, leaves out most of answer, or does not fit the question",
)

_SENTENCES_PROMPT = """
A learner of English gave a spoken answer, and most of its mistakes are already put right. Write it as clean sentences
that they can say aloud to practise.

- Complete sentences of simple, natural, standard spoken English, each with its full stop or question mark.
- Each one must be correct and make sense to someone who hears that sentence and nothing else.
- Change as few words as you can. Keep their facts, their tenses and their order, and add nothing.
- Leave a sentence whole if it has 14 words or fewer. Only a longer one becomes two, each with its own meaning.
- Leave out what is not a sentence: words left hanging at the start or the end, words said twice, and false starts.

Reply with the sentences alone.
""".strip()


# For Prism: the question, when it is yes, and when it is no.
_IS_THEIRS = (
    "A teacher took one part of a learner's spoken answer and put its English right. Does sentence keep what the learner said there?",
    "sentence says the same as that part of answer. Other parts may be left out, and tenses, articles and small words may be put right",
    "sentence has a fact, a person or a feeling that is not in answer, or changes who did what",
)


# Every sentence that they will repeat must pass this, because each word can be right and the whole still wrong. Prism must
# see the sentence alone: beside the learner's broken words, it called good sentences bad.
_WHOLE = (
    "A learner of English will repeat sentence aloud as an example of good English. Is it good enough for that?",
    "sentence is complete and correct, makes sense to someone who hears nothing else, and a fluent speaker would say it that way",
    "sentence has a mistake, stops halfway, has words left hanging, runs sentences together, or its meaning is odd or unclear",
)

_FULLER_PROMPT = """
You help someone who is learning to speak English. They gave a very short spoken answer. Show
them how a confident speaker would say the same thing in one natural, complete sentence of standard English.

- Say only what they said. Never add a fact, a reason or a feeling they did not mention.
- At most 12 words. Simple, everyday spoken English. No "um" or "uh".
- Reply SAME if their answer is already a natural, complete sentence, or a yes, a no, a greeting or a
  goodbye, or if they are asking something, sound confused or are stuck.
- Also reply SAME if the words do not fit together or do not fit the question. Never guess.

Reply with the sentence alone, or SAME.

Examples:
Question: How has your day been so far?
Answer: okay good
Sentence: It's been pretty good so far.
Question: What did you do today?
Answer: I slept
Sentence: I just slept today.
Question: Did you enjoy the film?
Answer: no
Sentence: SAME
Question: What are you thinking about?
Answer: writing
Sentence: I'm thinking about writing.
Question: What do you like to cook?
Answer: I love making dal and rice.
Sentence: SAME
Question: What happened next?
Answer: yeno good nothing
Sentence: SAME
Question: What did your project do?
Answer: hello what
Sentence: SAME
Question: What will you do now?
Answer: okay bye
Sentence: SAME
""".strip()

_NATURAL_PROMPT = """
Someone who is learning English answered a question aloud. Say it as a fluent speaker would most likely say it in a
conversation, so that they can repeat it.

- One complete, correct sentence of at most 14 words, that makes sense to someone who hears nothing else.
- Work out what they mean, and change the words that are wrong, stiff, heavy or translated. Leave the rest as it is.
- Keep every fact and feeling, and add none. Keep who did what, and the tense: never turn "I like" into "I've been
  liking". The question is only there to help you understand the answer.
- Of a longer answer, take only the one part that needs better words the most.
- Easy, standard English that people anywhere would understand, with no slang.
- If a fluent speaker would say it just as they did, repeat their answer exactly.

Reply with the sentence alone.

Examples:
Answer: I am in the habit of waking up at an early hour
Sentence: I usually wake up early.
Answer: we had a discussion regarding the plan for the trip
Sentence: We talked about the plan for the trip.
Answer: we ended up staying in because it was raining
Sentence: We ended up staying in because it was raining.
""".strip()

# For Prism: the question, when it is yes, and when it is no.
_MORE_NATURAL = (
    "A teacher offered a fluent learner another way to say a correct sentence. Is better worth learning?",
    "better is clearly more natural or more precise than answer, and fluent speakers really say it that way",
    "answer was already just as natural, or better only swaps in a synonym, is stiffer, or sounds odd",
)

_WHY_PROMPT = """
You are an English teacher. Someone who is learning to speak English made a mistake, and you tell them exactly
why it is wrong: the rule of English that it breaks, and the word in their sentence that the rule is about.

- One sentence of at most 20 words. It is spoken aloud, so keep it short and friendly.
- Be exact. "It sounds better" and "that is how we say it" are not reasons.
- You may use grammar words from school, such as past tense, plural, noun and verb. Use no harder ones, such as
  past participle, auxiliary or uncountable.
- If the mistake is in the choice of words, say what their words mean, or which word is not needed and why.
- Right is always correct. Explain only how it differs from wrong. Never suggest other words, or mention anything else.
- Never repeat these instructions or the correction itself.

Reply with the sentence alone.

Examples:
Answer: he didn't came to the party
Wrong: didn't came to
Right: didn't come to
Reason: "Did" already shows the past, so the verb after it stays in its basic form, "come".
Answer: I have saw that film last week
Wrong: I have saw that
Right: I saw that
Reason: Last week is finished, so it needs the simple past, "saw", without "have".
Answer: one of my shirt is torn
Wrong: my shirt is
Right: my shirts is
Reason: "One of" picks one from several, so the noun after it needs the plural, "shirts".
Answer: we bought a furniture
Wrong: bought a furniture
Right: bought some furniture
Reason: Furniture cannot be counted, so it cannot take "a", which means one.
Answer: please return back my book
Wrong: return back my
Right: return my
Reason: "Return" already means give back, so "back" says the same thing twice.
""".strip()

# For Prism: the question, when it is yes, and when it is no.
_EXACT = (
    "A teacher told a learner why before was corrected to after. Is the reason true, and does it explain this change?",
    "reason names a real rule of English, or the real meaning of the words, that makes before wrong and after right",
    "reason is false, is about something that did not change, or gives no rule and only says that after is better",
)


# Why there may be no correction, although we can't say that the answer was right. The page has words for each.
UNCHECKED, UNCLEAR, UNSURE = "unchecked", "unclear", "unsure"


@dataclass(frozen=True)
class Improved:
    fix: Fix | None = None  # The one thing worth saying better.
    mistakes: list[Fix] = field(default_factory=list)  # Every one we are sure of, for the report.
    doubt: str = ""  # Empty, UNCLEAR or UNSURE.


class Coach:
    def __init__(
        self,
        client: AsyncSarvamAI,
        settings: Settings,
        mode: str,
        opening: str = "",
        about: str = "",
        interview: Interview | None = None,
        setting: str = "",
    ):
        """With a setting, the mode is one of the situations in scene.py, and other people do the talking."""
        self._client = client
        self._settings = settings
        self._setting = setting or _SETTINGS[mode]
        about = " ".join(filter(None, (about, interview and interview.about)))
        self._system = f"{_ROLES.get(mode, _ROLES['everyday'])} {about}".strip() + f"\n\n{_SHARED_RULES}"
        self._interview = interview
        self.level = level.LEVELS[level.USUAL]  # The learner can change it at any time.
        self._mode = mode
        self._history: list[dict] = []
        self._first_reaction = random.randrange(len(_REACTIONS))
        self.opening = opening or OPENINGS[mode]
        self._guessing: tuple[str, asyncio.Task[Fix | None]] | None = None  # The last answer that needed a guess.
        self._judged: dict[str, asyncio.Task[dict[str, float]]] = {}  # What Prism was asked in this chat.

    def choose_level(self, name: str) -> None:
        """An unknown name changes nothing."""
        self.level = level.LEVELS.get(name, self.level)

    @property
    def history(self) -> list[dict]:
        """All that was said. In a situation, the others' words also have a name."""
        return list(self._history)

    @property
    def last_question(self) -> str:
        return next((m["content"] for m in reversed(self._history) if m["role"] == "assistant"), "")

    async def bring_back(self, phrase: Phrase) -> None:
        """Open with a new question that needs a phrase from last time. If that fails, the usual opening stays."""
        setting = "a job interview" if self._mode == "interview" else "an everyday chat"
        asked = f"Setting: {setting}\nThey said: {phrase.said}\nBetter: {phrase.better}"
        try:
            question = await asyncio.wait_for(self._think(QUESTION_PROMPT, asked, max_tokens=60), WAIT_FOR_QUESTION)
        except Exception as error:
            log.warning("No question for the phrase from last time (%s).", type(error).__name__)
            return
        if question.endswith(("?", ".")):  # Otherwise it was cut off.
            self.opening = phrase.welcome(question)

    async def got_right(self, phrase: Phrase, answer: str) -> bool:
        """Did they say it the better way this time, in the same words or in others?"""
        if (certain := said_better(phrase.said, phrase.better, answer)) is not None:
            return certain
        state = {"mistake": phrase.said, "better": phrase.better, "new_answer": tidy(answer)}
        chance = (await self._judge(state, right=GOT_IT_RIGHT))["right"]
        note("RECALL", f'chance they got "{phrase.better}" right: {chance:.2f}')
        return chance >= self._settings.sure_of_recall

    async def advise(self, question: str, answer: str) -> Advice | None:
        """What is missing from an interview answer, apart from its grammar."""
        if len(tidy(answer).split()) < self._settings.advise_after_words or not await self.worth_repeating(answer):
            return None
        chances = await self.chances_missing(question, answer)
        note("ADVICE", ", ".join(f"{name} needed {needed:.2f}, there {there:.2f}" for name, (needed, there) in chances.items()))
        s = self._settings
        missing = (name for name, (needed, there) in chances.items() if needed >= s.sure_of_need and there <= s.surely_missing)
        return ADVICE.get(next(missing, ""))

    async def chances_missing(self, question: str, answer: str) -> dict[str, tuple[float, float]]:
        """For each kind of advice, the chance that the answer needs it, and that it is already there."""
        asked = {f"{name}_needed": advice.needed for name, advice in ADVICE.items()}
        asked |= {f"{name}_there": advice.there for name, advice in ADVICE.items()}
        chances = await self._judge({"question": question, "answer": without_fillers(answer)}, **asked)
        return {name: (chances[f"{name}_needed"], chances[f"{name}_there"]) for name in ADVICE}

    async def added(self, advice: Advice, answer: str) -> bool:
        """Did they add what the advice asked for?"""
        return await self.chance_added(advice, answer) >= self._settings.sure_of_added

    async def chance_added(self, advice: Advice, answer: str) -> float:
        state = {"question": advice.asks, "answer": without_fillers(answer)}
        return (await self._judge(state, there=advice.there))["there"]

    def forget_last_exchange(self) -> None:
        """The last answer was not over, so it and the reply to it never happened."""
        while self._history and self._history.pop()["role"] != "user":
            pass

    def remember(self, role: str, text: str, name: str = "") -> None:
        self._history.append({"role": role, "content": text} | ({"name": name} if name else {}))

    async def help(self, answer: str) -> str:
        """What to say when they are lost, or their words were not clear. Empty for a usual answer."""
        if helping := self._help_if_lost(answer):
            instructions, question = helping
            return await self._think(instructions, f"{self._setting}\nQuestion: {question}", max_tokens=100)
        if spelled_out(self.last_question, answer):
            return SAY_THE_WORD
        asked_already = DO_YOU_MEAN in self.last_question  # Once is enough. After that, go along with it.
        if asked_already or await self.makes_sense(answer):
            return ""
        try:
            meant = await self._make_out(self.last_question, answer)
        except Exception as error:  # We don't know that it was unclear, so chat on.
            log.warning("Could not make out their words (%s).", type(error).__name__)
            return ""
        if meant and not meant.guess and not meant.aloud:  # The page shows it. A few words can't be asked about.
            return ""
        if meant:
            return f"{DO_YOU_MEAN}{meant.sentence.rstrip(' .?!')}? {SAY_IT}"
        return await self._think(_NOT_CLEAR, f"{self._setting}\nQuestion: {self.last_question}", max_tokens=100)

    async def guess(self, question: str, answer: str) -> Fix | None:
        """What broken words probably mean. None if it is not sure, or if it failed."""
        try:
            return await self._guess(question, answer)
        except Exception as error:
            log.warning("Could not guess what they meant (%s).", type(error).__name__)
            return None

    async def _make_out(self, question: str, answer: str) -> Fix | None:
        """For words that don't seem to fit together: what they probably mean, or else their mistake put right, in a whole sentence
        if there is one. The page and the coach's voice both need it, so it is only made once."""

        async def make_out() -> Fix | None:
            if guess := await self._guess(question, answer):
                return guess
            mistakes = await self.mistakes(question, answer)  # Those with a whole sentence are first.
            if mistakes and mistakes[0].aloud:
                return mistakes[0]
            corrected = await self._correct(question, answer)
            if guess := await self._if_meant(question, answer, corrected):
                return guess
            # Most of the answer without a good sentence would be poor English to learn. A small part of it is still right.
            words = len(tidy(answer).split())
            return next((fix for fix in mistakes if 2 * len(fix.said.split()) <= words), None)

        if not self._guessing or self._guessing[0] != answer:
            self._guessing = answer, asyncio.create_task(make_out())
        try:
            return await asyncio.shield(self._guessing[1])  # One of the two may be stopped while the other goes on.
        except Exception:
            self._guessing = None  # So that it can be tried again.
            raise

    async def _guess(self, question: str, answer: str) -> Fix | None:
        text = without_question(await self._think(_GUESS_PROMPT, _asked(question, answer), max_tokens=60), answer)
        if text.upper().startswith("NONE"):
            return None
        # They will say it, so it must not have a mistake of its own.
        return await self._if_meant(question, answer, await self._correct(question, text))

    async def _if_meant(self, question: str, answer: str, text: str) -> Fix | None:
        """The text as a guess, if it is a good sentence that they probably meant. If only the sentence is poor, it is written again."""
        guess, good = await self._chances_of_guess(question, answer, text)
        if guess and not good:
            guess, good = await self._chances_of_guess(question, answer, await self._as_sentences(question, text))
        return guess if good else None

    async def _chances_of_guess(self, question: str, answer: str, text: str) -> tuple[Fix | None, bool]:
        """The guess, if they probably meant it, and whether it is good English."""
        if not text or plain(text) == plain(answer) or not shares_a_word(text, answer):
            return None, False
        state = {"question": question, "answer": without_fillers(answer), "guess": text}
        chances, whole = await asyncio.gather(self._judge(state, meant=_COULD_MEAN), self.chance_whole(text))
        chance = chances["meant"]
        note("FIX", f'perhaps they meant: "{text}", chance: {chance:.2f}, chance it is a good sentence: {whole:.2f}')
        guess = Fix(None, ended(text), chance=chance, guess=True) if chance >= self._settings.sure_of_guess else None
        return guess, whole >= self._settings.sure_of_sentence

    async def line(self, instructions: str, so_far: str, name: str) -> str:
        """What someone in a situation says next. Empty if the model failed, was cut off or wrote a speech."""
        try:
            text = await asyncio.wait_for(self._think(join_lines(instructions, self.level.others), so_far, max_tokens=120), WAIT_FOR_LINE)
        except Exception as error:
            log.warning("No line for %s (%s).", name, type(error).__name__)
            return ""
        text = re.sub(rf"^{name}:\s*", "", text.split("\n")[0].replace("*", "")).strip(' "')
        return text if text.endswith((".", "?", "!")) and len(text.split()) <= LONGEST_LINE else ""

    async def read_through(self, instructions: str, said: str) -> str:
        """Notes on a whole conversation, for the report."""
        return await self._think(instructions, said, max_tokens=500, quoted=True)

    async def chances(self, state: dict, questions: dict[str, tuple[str, str, str]]) -> dict[str, float]:
        """How sure Prism is of each part of a situation. See scene.py."""
        found = await self._judge(state, **questions)
        note("PARTS", ", ".join(f"{part}: {chance:.2f}" for part, chance in found.items()))
        return found

    @property
    def sure_it_is_there(self) -> float:
        return self._settings.sure_it_is_there

    async def reply(self, answer: str, notes: str = "") -> AsyncIterator[str]:
        """Stream the coach's next words. The notes are what the app found in earlier answers. See about_english.py."""
        if help := await self.help(answer):
            yield help
            return
        system = self._system
        if self._interview:
            if self._interview.must_wait(self._history):
                yield f"{WAIT} "
            move = await self._interview.next_move(self._history)
            if move.says:
                yield f"{await self._reaction(move, answer, notes)} "
                yield move.says
                return
            system += f"\n\n{move.follow_up}"
        way = _REACTIONS[(self._first_reaction + len(self._history) // 2) % len(_REACTIONS)]
        system += f"\n\n{_HOW_TO_REACT.format(way=way)}"
        options = {"reasoning_effort": None} if self._settings.talk_model == self._settings.think_model else {}
        stream = await _try_twice(
            self._client.chat.completions,
            model=self._settings.talk_model,
            messages=[
                # The level comes near the end, because the model follows the last rules best.
                {"role": "system", "content": join_lines(system, self.level.rules(len(self._history) // 2), notes)},
                *self._recent_history(),
                {"role": "user", "content": answer},
            ],
            max_tokens=150,
            stream=True,
            request_options=self._time_limit,
            **options,
        )
        words = (chunk.choices[0].delta.content or "" async for chunk in stream if chunk.choices)
        async for piece in without_brush_off(words):
            yield piece

    async def _reaction(self, move: Move, answer: str, notes: str = "") -> str:
        """A few words about their answer, or about all of them at the end. Never a question."""
        try:
            if move.is_goodbye:
                answers = [m["content"] for m in self._recent_history() if m["role"] == "user"]
                said = await self._think(LAST_WORDS, "They said:\n" + "\n".join([*answers, answer]), max_tokens=60)
            else:
                said = await self._think(join_lines(REACTION, notes), _asked(self.last_question, answer), max_tokens=60)
        except Exception as error:  # The question matters more than the reaction.
            log.warning("No reaction (%s).", type(error).__name__)
            said = ""
        sentences = re.findall(r"[^.!?]+[.!?]", said)
        return " ".join(s.strip() for s in sentences if not s.endswith("?")) or "Thank you."

    def _help_if_lost(self, answer: str) -> tuple[str, str] | None:
        """The instructions for this moment, and the question it is about."""
        if is_lost(_LOST, answer):
            return _SIMPLER, self.last_question
        if not is_lost(_STUCK, answer):
            return None
        before = self._history[:-1]  # Without the question they are stuck on now.
        if len(before) > 1 and before[-1]["role"] == "user" and is_lost(_STUCK, before[-1]["content"]):
            return _EXAMPLE, before[-2]["content"]
        return _EASIER, self.last_question

    async def worth_repeating(self, answer: str) -> bool:
        """Is it an answer, and not a question, a greeting or someone who is lost?"""
        lost = is_lost(_LOST, answer) or is_lost(_STUCK, answer) or spelled_out(self.last_question, answer)
        if lost or _only_polite(answer) or answer.rstrip().endswith("?"):
            return False
        return await self.makes_sense(answer)

    async def makes_sense(self, answer: str) -> bool:
        """Only short answers are checked. In a longer one, some of it is nearly always clear."""
        answer = without_fillers(answer)
        if not 2 <= len(answer.split()) <= self._settings.sense_check or _only_polite(answer):
            return True
        try:
            chance = await asyncio.wait_for(self.chance_of_sense(answer), self._settings.patience.wait_for_chance)
        except Exception as error:  # Better to chat on than to stop.
            log.warning("Sense check failed (%s).", type(error).__name__)
            return True
        note("HEARD", f"chance it makes sense: {chance:.2f}")
        return chance >= self._settings.sure_of_sense

    async def chance_of_sense(self, answer: str) -> float:
        # Prism does not see the question. With it, anything random or off the subject scored low too.
        fits = (
            "An answer was transcribed from speech. Do its words fit together as one thought?",
            "its words belong together, even with bad grammar or in an Indian language",
            "its words clash or have nothing to do with each other, so they were probably heard wrong",
        )
        return (await self._judge({"answer": answer}, fits=fits))["fits"]

    async def chance_finished(self, question: str, answer: str) -> float:
        """Is it the coach's turn now? 1 is a sure yes."""
        # Saaras ends every pause with a full stop, so that says nothing here. Nor does "you know".
        answer = _TAG.sub("", answer.rstrip(" ."))
        chance = await self._chance_finished(question, answer)
        ending = answer.split()[-ENDING:]
        if chance >= self._settings.patience.unfinished or len(answer.split()) <= ENDING:
            return chance
        # False starts early on make a whole answer look unfinished. If the end of it sounds whole, we can't tell.
        if await self._chance_finished(question, " ".join(ending)) >= self._settings.patience.finished:
            return self._settings.patience.unfinished
        return chance

    async def _chance_finished(self, question: str, answer: str) -> float:
        chances = await self._judge(
            {"question": question, "answer_so_far": answer},
            finished=(
                "A language learner is answering a question out loud and has just gone quiet. "
                "Is it the coach's turn to speak now?",
                "answer_so_far works as a reply, even if it is one word such as yes, okay or writing",
                "answer_so_far breaks off partway through a sentence, for example after and, because, to, the or "
                "about, or it only asks for time to think",
            ),
        )
        return chances["finished"]

    async def starter(self, question: str, answer: str) -> str:
        """A few words to help a stuck learner carry on."""
        if DO_YOU_MEAN in question:
            guess = question.split(DO_YOU_MEAN)[1].split("?")[0].split()
            return " ".join(guess[: max(1, min(3, len(guess) - 1))]) + "..."
        response = await self._client.chat.completions(
            model=self._settings.talk_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "An English learner is stuck while speaking. Give only the first 3 to 6 words of "
                        "a simple sentence they could say next, ending with three dots. If they have "
                        "started an answer, continue it. It must fit the question. Stop before the fact itself, so that "
                        "they fill it in.\n"
                        "Question: What do you do after dinner?\nSo far: (nothing yet)\nAfter dinner, I usually...\n"
                        "Question: What was your last project about?\nSo far: (nothing yet)\nMy last project was about...\n"
                        "Question: Why do you like your town?\nSo far: I like it\nbecause it has..."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\nSo far: {answer or '(nothing yet)'}",
                },
            ],
            max_tokens=30,
        )
        return (response.choices[0].message.content or "").strip().strip('"')

    async def simply(self, question: str, started: str, said: str, translation: str) -> str:
        """What they said in their own language, as one English sentence that is easy to say.

        It needs their own words too: the translation alone sometimes turned "my mother was sick" into "I was sick".
        """
        return await self._think(SIMPLE_PROMPT, to_simplify(question, started, said, translation), max_tokens=80)

    async def improve(self, question: str, answer: str) -> Improved:
        """The fix is a mistake in its sentence, a fuller short answer, or a more natural way to say a correct one."""
        if spelled_out(question, answer):
            return Improved(doubt=UNCLEAR)
        if not await self.makes_sense(answer):
            meant = await self._make_out(question, answer)
            return Improved(meant, [meant] if meant and meant.said else [], "" if meant else UNCLEAR)
        words, polite = len(tidy(answer).split()), _only_polite(answer)
        short = words <= self._settings.short_answer
        # Another way to say it is written at the same time, so that it is ready if it is needed.
        another = nothing() if polite else _if_it_works(self._fuller(question, answer)) if short else self.natural_way(question, answer)
        (mistakes, unsure), other = await asyncio.gather(self._find_mistakes(question, answer), another)
        wrong = words_changed(mistakes)
        big = unsure or wrong >= self._settings.big_fix_words and wrong >= self._settings.big_fix_part * words

        fix = mistakes[0] if mistakes else None
        if short or polite:
            if not fix or other and not fix.aloud:
                fix = other
        elif unsure or fix and (not fix.aloud or big and 3 * len(fix.aloud.split()) < words):
            big = True  # It takes more than a few words to put it right.
            fix = await _if_it_works(self._in_other_words(question, answer, other)) or fix
        elif not fix:
            fix = await _if_it_works(self._more_natural(question, answer, other))
        if not fix and unsure:
            fix = await self.guess(question, answer)
        return Improved(fix and replace(fix, big=big), mistakes, UNSURE if unsure else "")

    async def explain(self, answer: str, fix: Fix) -> str:
        """The rule that the mistake breaks, in one simple sentence. Empty if it may not be true, because a wrong rule
        would teach them something false."""
        why = await self.reason(answer, fix)
        chance = await self.chance_exact(answer, fix, why)
        note("FIX", f'reason: "{why}", chance it is true: {chance:.2f}')
        return why if chance >= self._settings.sure_of_reason and why.endswith((".", "!", '"')) else ""

    async def reason(self, answer: str, fix: Fix) -> str:
        asked = f"Answer: {without_fillers(answer)}\nWrong: {fix.said}\nRight: {fix.better}\nReason:"
        why = await self._think(_WHY_PROMPT, asked, max_tokens=80, quoted=True)
        return why.split("Reason:")[-1].strip()

    async def chance_exact(self, answer: str, fix: Fix, why: str) -> float:
        state = {"sentence": answer, "before": fix.said, "after": fix.better, "reason": why}
        return (await self._judge(state, exact=_EXACT))["exact"]

    async def explain_in(self, language: Language, fix: Fix) -> str:
        """The correction, explained in their own language. The reason was already checked in English."""
        better = (fix.aloud or fix.better).rstrip(" .?!")
        if fix.guess:
            teacher = f'I think you wanted to say: "{better}".'
        elif not fix.said and not fix.wrong:
            teacher = f'Your answer was right. A whole sentence sounds more confident: "{better}".'
        else:
            teacher = fix.why or f'The right way to say it is "{better}".'
        text = await self._think(EXPLAIN_PROMPT, to_explain(language, teacher), max_tokens=500, quoted=True)
        note("OWN", f'"{teacher}" in {language.name}: {text}')
        if not says_note(text, teacher):
            raise RuntimeError("The explanation lost some of the English, or is in English")
        return text

    async def explain_all(self, mistakes: list[Mistake]) -> list[Mistake]:
        """What kind of mistake each one is, and why the better way is right."""
        if not mistakes:
            return []
        asked = "\n".join(f'{number}. "{m.said}" to "{m.better}"' for number, m in enumerate(mistakes, 1))
        return explained(mistakes, await self._think(WHY_PROMPT, asked, max_tokens=60 * len(mistakes)))

    async def stronger(self, question: str, answer: str) -> str:
        """The same answer, as a confident speaker would say it. Empty if it is no better, or not what they said."""
        prompt = STRONGER_PROMPT.format(setting=self._setting + ".")
        better = await self._think(prompt, _asked(question, answer), max_tokens=300)
        better = standard(better)
        if tidy(better).lower() == tidy(answer).lower():
            return ""
        same, whole = await asyncio.gather(self.chance_of_same_facts(question, answer, better), self.chance_whole(better))
        note("REPORT", f'stronger answer: "{better}", chance it is only what they said: {same:.2f}, chance it is good: {whole:.2f}')
        return better if same >= self._settings.sure_of_same_facts and whole >= self._settings.sure_of_sentence else ""

    async def chance_of_same_facts(self, question: str, answer: str, better: str) -> float:
        return (await self._judge({"question": question, "answer": answer, "better": better}, same=SAME_FACTS))["same"]

    async def chance_whole(self, sentence: str) -> float:
        """That it is good English from start to end."""
        return (await self._judge({"sentence": sentence}, whole=_WHOLE))["whole"]

    async def check_talk(self, topic: str, points: list[str], talk: str) -> tuple[list[str], list[int]]:
        """Which parts of a good short talk it has, and which of the points it covers."""
        parts, covered = await self.chances_in_talk(topic, points, talk)
        note("TALK", f"parts: {parts}, points: {covered}")
        return (
            [part for part, chance in parts.items() if chance >= self._settings.sure_it_is_there],
            [n for n, chance in enumerate(covered) if chance >= self._settings.sure_it_is_covered],
        )

    async def chances_in_talk(self, topic: str, points: list[str], talk: str) -> tuple[dict[str, float], list[float]]:
        asked = PARTS | {f"covers_{number}": covers(point) for number, point in enumerate(points)}
        chances = await self._judge({"topic": topic, "talk": without_fillers(talk)}, **asked)
        if stops_on_one_more(talk):
            chances["ending"] = 0.0
        return {part: chances[part] for part in PARTS}, [chances[f"covers_{number}"] for number in range(len(points))]

    async def best_sentence(self, topic: str, talk: str, mistakes: list[Fix]) -> str:
        """In their own words. The model only gives its number, so it cannot change it. Empty if none stands out."""
        found = sentences_of(talk, mistakes)
        if len(found) < 2:
            return ""  # "Your best sentence" means little when there is only one.
        listed = "\n".join(f"{number}. {sentence}" for number, sentence in enumerate(found, 1))
        chosen = re.match(r"\d+", await self._think(BEST_SENTENCE, f"Topic: {topic}\n{listed}", max_tokens=10))
        return found[int(chosen[0]) - 1] if chosen and 1 <= int(chosen[0]) <= len(found) else ""

    async def chances_of_second_try(self, question: str, target: str, answer: str) -> tuple[float, float]:
        """That it says what the target says, and that there is a mistake in it."""
        answer = without_fillers(answer)
        same, mistake = await asyncio.gather(
            self._judge({"target": target, "answer": answer}, same=_SAYS_THE_SAME),
            self._judge({"question": question, "answer": answer}, mistake=_HAS_MISTAKE),
        )
        note("FIX", f"second try, chance it says the same: {same['same']:.2f}, chance of a mistake: {mistake['mistake']:.2f}")
        return same["same"], mistake["mistake"]

    async def mistake(self, question: str, answer: str) -> Fix | None:
        return next(iter(await self.mistakes(question, answer)), None)

    async def mistakes(self, question: str, answer: str) -> list[Fix]:
        """The ones that are surely mistakes. The surest is first."""
        return (await self._find_mistakes(question, answer))[0]

    async def tidied_away(self, question: str, heard: str, again: str) -> Change | None:
        """A mistake that only the second listener wrote. See second_hearing.py."""
        change = only_difference(heard, again)
        if not change:
            return None
        doubtful, (right,) = await asyncio.gather(
            self._chance_of_mistake(question, again), self._chances_right(without_fillers(heard), [change], [])
        )
        note("FIX", f'heard again: "{change.said}" for "{change.better}", chance it is a mistake: {right:.2f}')
        return change if doubtful >= self._settings.sure_of_mistake and right >= self._settings.sure_of_fix else None

    async def _find_mistakes(self, question: str, answer: str) -> tuple[list[Fix], bool]:
        """Then: is there probably a mistake that we can't put right?"""
        plain_answer = standard(answer)
        known = changes(answer, plain_answer)
        doubtful, (corrected, sentences) = await asyncio.gather(
            self._chance_of_mistake(question, answer), self._correct_twice(question, answer, plain_answer)
        )
        if doubtful < self._settings.surely_no_mistake:
            corrected = plain_answer
        sure = await self._sure_fixes(answer, corrected, sentences, known)
        if sure or doubtful < self._settings.sure_of_mistake:
            return sure, False

        corrected = await self._correct(question, plain_answer, _CORRECT_AGAIN_PROMPT)
        sentences = await self._as_sentences(question, corrected)
        sure = await self._sure_fixes(answer, corrected, sentences, known)
        return sure, not sure and plain(corrected) != plain(answer)

    async def _chance_of_mistake(self, question: str, answer: str) -> float:
        try:
            asked = {"question": question, "answer": without_fillers(answer)}
            chance = (await self._judge(asked, mistake=_HAS_MISTAKE))["mistake"]
        except Exception as error:  # The corrections are still checked one by one.
            log.warning("Could not ask if there is a mistake (%s).", type(error).__name__)
            return self._settings.surely_no_mistake
        note("FIX", f"chance of a mistake: {chance:.2f}")
        return chance

    async def _correct_twice(self, question: str, said: str, answer: str) -> tuple[str, str]:
        """A second look catches a correction that is itself still wrong. At the same time it is made into whole sentences,
        because a corrected answer can still have loose ends or run on."""
        corrected = await self._correct(question, answer)
        if not changes(said, corrected):
            return corrected, ""
        return await asyncio.gather(self._correct(question, corrected), self._as_sentences(question, corrected))

    async def _as_sentences(self, question: str, corrected: str) -> str:
        try:
            return standard(await self._think(_SENTENCES_PROMPT, _asked(question, corrected), max_tokens=600))
        except Exception as error:  # The corrections are still worth showing.
            log.warning("Could not write whole sentences (%s).", type(error).__name__)
            return ""

    async def _good_sentences(
        self, answer: str, corrected: str, sentences: str, found: list[Change], judging: Awaitable[list[float]]
    ) -> dict[Change, tuple[Change, str]]:
        """For each change, the longest sentence that has it, and the change as it is in there. No sentence if none is surely
        good English and what they said."""
        ours = short_sentences(corrected)
        having = {
            part: [s for s in [*ours, *short_sentences(sentences)] if has(s, part.better)] for change in found for part in shorter(change)
        }
        to_check = list({s for some in having.values() for s in some})
        scores, right = await asyncio.gather(
            asyncio.gather(*(self._chances_good(answer, "" if s in ours else corrected, s) for s in to_check)), judging
        )
        unsure = [change for chance, change in zip(right, found) if chance < self._settings.sure_of_fix]

        def chance_good(sentence: str, theirs: float, like_corrected: float, whole: float) -> float:
            # Beside "my brother is learning me to drive", Prism can say that "is teaching me" is not what they said. So once each
            # change in a sentence is surely right, it only has to say the same as the corrected answer.
            if not any(has(sentence, part.better) for change in unsure for part in shorter(change)):
                theirs = max(theirs, like_corrected)
            return whole if theirs >= self._settings.sure_it_is_theirs else 0.0

        chances = {sentence: chance_good(sentence, *score) for sentence, score in zip(to_check, scores)}

        def best(change: Change) -> tuple[Change, str]:
            for part in shorter(change):
                if good := [s for s in having[part] if chances[s] >= self._settings.sure_of_sentence]:
                    return part, max(good, key=len)
            return change, ""

        return {change: best(change) for change in found}

    async def _chances_good(self, answer: str, corrected: str, sentence: str) -> tuple[float, float, float]:
        """That it is what they said, that it says the same as the corrected answer, and that it is good English. The second is
        only asked if the first is low. Without a corrected answer, the sentence is a part of it."""
        try:
            theirs, whole = await self.chances_of_sentence(answer, sentence)
            like_corrected = 1.0
            if corrected and theirs < self._settings.sure_it_is_theirs and whole >= self._settings.sure_of_sentence:
                same = await self._judge({"answer": corrected, "sentence": sentence}, theirs=_IS_THEIRS)
                like_corrected = same["theirs"]
        except Exception as error:
            log.warning("Could not check a sentence (%s).", type(error).__name__)
            return 0.0, 0.0, 0.0
        note(
            "FIX",
            f'sentence: "{sentence}", chance it is what they said: {theirs:.2f}, that it is what was corrected: '
            f"{like_corrected:.2f}, chance it is good: {whole:.2f}",
        )
        return theirs, like_corrected, whole

    async def _chance_good(self, answer: str, sentence: str) -> float:
        """That it is good English from start to end. 0 if it is not what they said."""
        try:
            theirs, whole = await self.chances_of_sentence(answer, sentence)
        except Exception as error:
            log.warning("Could not check a sentence (%s).", type(error).__name__)
            return 0.0
        note("FIX", f'sentence: "{sentence}", chance it is what they said: {theirs:.2f}, chance it is good: {whole:.2f}')
        return whole if theirs >= self._settings.sure_it_is_theirs else 0.0

    async def chances_of_sentence(self, answer: str, sentence: str) -> tuple[float, float]:
        state = {"answer": without_fillers(answer), "sentence": sentence}
        chances, whole = await asyncio.gather(self._judge(state, theirs=_IS_THEIRS), self.chance_whole(sentence))
        return chances["theirs"], whole

    async def _sure_fixes(self, answer: str, corrected: str, sentences: str, known: list[Change]) -> list[Fix]:
        """Compare the two in code, and keep the changes that are surely right. Those with a good sentence are
        first, then the surest."""
        note("FIX", f'corrected answer: "{corrected}"')
        found = changes(answer, corrected)
        if not found:
            return []

        judging = asyncio.ensure_future(self._chances_right(tidy(corrected), found, known))
        aloud = await self._good_sentences(answer, corrected, sentences, [*found, *known], judging)
        chances = await judging
        for chance, change in zip(chances, found):
            note("FIX", f'"{change.said}" to "{change.better}", chance it is right: {chance:.2f}')
        sure = [
            Fix(part.said, part.better, chance=chance, aloud=sentence)
            for chance, (part, sentence) in zip(chances, map(aloud.get, found))
            if chance >= self._settings.sure_of_fix
        ]
        # A known phrase still counts when it was next to a change that was not right.
        sure += [
            Fix(part.said, part.better, chance=self._settings.sure_of_fix, aloud=sentence)
            for part, sentence in map(aloud.get, known)
            if not any(contains(fix.said, part.said) for fix in sure)
        ]
        return sorted(sure, key=lambda fix: (bool(fix.aloud), fix.chance), reverse=True)

    async def _fuller(self, question: str, answer: str) -> Fix | None:
        text = await self._think(_FULLER_PROMPT, _asked(question, answer), max_tokens=60)
        if text.upper().startswith("SAME") or tidy(text).lower() == tidy(answer).lower():
            return None
        fair = (
            "A teacher put a learner's short answer into a full sentence. Is fuller a fair version of it?",
            "fuller says what the learner clearly meant, using only the question and the answer",
            "fuller adds something they did not say, or the answer was unclear, a greeting or a question",
        )
        state = {"question": question, "answer": answer, "fuller": text}
        chances, good = await asyncio.gather(self._judge(state, fair=fair), self._chance_good(answer, text))
        chance = chances["fair"]
        note("FIX", f'fuller answer: "{text}", chance it is fair: {chance:.2f}')
        sure = chance >= self._settings.sure_of_fuller and good >= self._settings.sure_of_sentence
        return Fix(None, text, chance=chance) if sure else None

    async def _in_other_words(self, question: str, answer: str, text: str) -> Fix | None:
        """What they meant, in one good sentence. For a mistake that did not become one when only the mistake was put right.
        If the first try is not good enough, the second is simpler."""
        if len(text.split()) <= LONGEST_SPOKEN and await self._chance_good(answer, text) >= self._settings.sure_of_sentence:
            return Fix(None, ended(text), instead_of=closest(text, answer), wrong=True)
        simple = await self.guess(question, answer)
        return simple and Fix(None, simple.better, instead_of=closest(simple.better, answer), wrong=True)

    async def _more_natural(self, question: str, answer: str, text: str) -> Fix | None:
        """For an answer that is already correct."""
        said = closest(text, answer)
        if plain(text) == plain(said) or len(text.split()) > LONGEST_SPOKEN or said.endswith("?"):
            return None
        natural, same, whole = await self.chances_natural(question, said, text)
        note("FIX", f'more natural: "{text}", chance it is: {natural:.2f}, means the same: {same:.2f}, is a good sentence: {whole:.2f}')
        sure = natural >= self._settings.sure_of_natural and same >= self._settings.sure_it_is_theirs
        sure = sure and whole >= self._settings.sure_of_sentence
        return Fix(None, ended(text), chance=natural, instead_of=said) if sure else None

    async def natural_way(self, question: str, answer: str) -> str:
        """Their own words if it fails, because the corrections can do without it."""
        try:
            text = await self._think(_NATURAL_PROMPT, _asked(question, answer), max_tokens=80)
            return standard(without_question(text, answer))
        except Exception as error:
            log.warning("Could not find a more natural way (%s).", type(error).__name__)
            return answer

    async def chances_natural(self, question: str, answer: str, better: str) -> tuple[float, float, float]:
        state = {"question": question, "answer": without_fillers(answer), "better": better}
        chances, (theirs, whole) = await asyncio.gather(
            self._judge(state, natural=_MORE_NATURAL), self.chances_of_sentence(answer, better)
        )
        return chances["natural"], theirs, whole

    async def _correct(self, question: str, answer: str, prompt: str = _CORRECT_PROMPT) -> str:
        corrected = await self._think(prompt, _asked(question, answer), max_tokens=600)
        return standard(since_to_for(corrected))

    async def _chances_right(self, corrected: str, found: list[Change], known: list[Change]) -> list[float]:
        """A second opinion on each change, so we don't correct good English. The known ones need none. They count as
        only just sure, so that a mistake in grammar comes first.

        Prism sees each mistake alone, with the rest put right. When the other mistakes were still there, it called good
        changes wrong, because the sentence was "still wrong". So the worse the English, the less was corrected."""

        async def ask(change: Change) -> float:
            if change in known:
                return self._settings.sure_of_fix
            chances = await self._judge(
                {"before": swap(corrected, change.better, change.said), "after": corrected},
                right=(
                    "A teacher corrected the English of a spoken sentence. Was the change needed and right?",
                    "before has a grammar mistake, or words that are not standard English, and after puts it right",
                    "before was already correct in standard British or American English, or the speaker had only "
                    "repeated or corrected themselves, or after is still wrong",
                ),
            )
            return chances["right"]

        return await asyncio.gather(*(ask(change) for change in found))

    async def _think(self, instructions: str, asked: str, max_tokens: int, quoted: bool = False) -> str:
        """With quoted, quotation marks at the ends are part of the text."""
        # Plain text, not JSON: asking for JSON made the model copy mistakes unchanged.
        # Thinking is off because it was no more accurate, and took 6 seconds instead of 0.3.
        response = await _try_twice(
            self._client.chat.completions,
            model=self._settings.think_model,
            messages=[{"role": "system", "content": instructions}, {"role": "user", "content": asked}],
            reasoning_effort=None,
            temperature=0,
            max_tokens=max_tokens,
            request_options=self._time_limit,
        )
        choice = response.choices[0]
        text = re.sub(r"^(Corrected|Answer|Sentence|Question):", "", (choice.message.content or "").strip()).strip(" " if quoted else ' "')
        if not text:
            raise RuntimeError(f"The model sent nothing back (finish reason: {choice.finish_reason})")
        return text

    async def _judge(self, state: dict, **questions: tuple[str, str, str]) -> dict[str, float]:
        """Ask Prism some yes or no questions: (question, when it is yes, when it is no). 1 is a sure yes.

        Several parts of the app ask the same about one answer. It is asked only once, because Sarvam limits the requests a minute."""
        asked = json.dumps([state, questions], sort_keys=True)
        if asked not in self._judged:
            self._judged[asked] = asyncio.create_task(self._ask_prism(state, questions))
        try:
            return dict(await asyncio.shield(self._judged[asked]))  # One of those who ask may be stopped while another goes on.
        except Exception:
            self._judged.pop(asked, None)  # So that it can be asked again.
            raise

    async def _ask_prism(self, state: dict, questions: dict[str, tuple[str, str, str]]) -> dict[str, float]:
        response = await _try_twice(
            self._client.decisions.create,
            model=self._settings.judge_model,
            state=state,
            questions={
                name: {"type": "noul", "instructions": asked, "criteria": {"true": yes, "false": no}}
                for name, (asked, yes, no) in questions.items()
            },
            request_options=self._time_limit,
        )
        return {name: response.answers[name].noul for name in questions}

    @property
    def _time_limit(self) -> dict:
        return {"timeout_in_seconds": self._settings.longest_request}

    def _recent_history(self) -> list[dict]:
        return self._history[-20:]


ENDING = 7  # Words.
_TAG = re.compile(r"[ ,]+(you know|yaar|na|right)$", re.IGNORECASE)


async def without_brush_off(words: AsyncIterator[str]) -> AsyncIterator[str]:
    """Drop a first sentence such as "I didn't catch that". The model sometimes says it although a rule forbids it."""
    first = left_out = ""
    async for piece in words:
        first += piece
        if end := re.search(r"[.!?]\s", first):
            if not _BRUSH_OFF.search(first[: end.end()]):
                break
            left_out, first = first[: end.end()], first[end.end() :]
            note("COACH", f'left out: "{left_out}"')
    if first.strip() or left_out:
        yield first if first.strip() else left_out  # It is better than saying nothing at all.
    async for piece in words:
        if piece:
            yield piece


async def _try_twice(ask: Callable[..., Awaitable], **asked):
    """Sarvam's library asks again when Sarvam is busy, but not when the connection drops, and then a correction was lost."""
    try:
        return await ask(**asked)
    except httpx.TimeoutException:  # They have waited long enough.
        raise
    except httpx.TransportError as error:
        log.warning("The connection to Sarvam dropped (%s). Asking again.", type(error).__name__)
        return await ask(**asked)


async def _if_it_works(work: Awaitable[Fix | None]) -> Fix | None:
    """For another way to say it. If that fails, the corrections must not be lost with it."""
    try:
        return await work
    except Exception as error:
        log.warning("Could not say it in another way (%s).", type(error).__name__)
        return None


async def nothing() -> None:
    pass


def join_lines(*parts: str) -> str:
    return "\n\n".join(part for part in parts if part)


def _only_polite(answer: str) -> bool:
    return POLITE.issuperset(tidy(answer).lower().split())


def is_lost(pattern: re.Pattern, answer: str) -> bool:
    return bool(pattern.search(answer)) and len(answer.split()) <= LONGEST_LOST


def _asked(question: str, answer: str) -> str:
    return f"Question: {question}\nAnswer: {without_fillers(answer)}"
