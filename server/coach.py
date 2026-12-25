"""What the coach says and how it picks the one thing to fix."""

import asyncio
import re
from collections.abc import AsyncIterator

from sarvamai import AsyncSarvamAI

from .chatlog import note
from .config import Settings
from .fixes import LONGEST_SPOKEN, Change, Fix, changes, tidy, without_fillers

OPENINGS = {
    "everyday": "Hi, I'm your English coach. Let's just talk. What is one thing you did today, big or small?",
    "interview": "Hello, thanks for coming in. To start, tell me a little about yourself.",
}

# An answer of only these words needs no fuller version.
POLITE = {"yes", "yeah", "no", "okay", "ok", "sure", "sir", "madam", "ma'am", "hello", "hi", "bye", "thanks", "thank", "you"}

_SHARED_RULES = """
Your words are spoken aloud to someone in India who is learning to speak English with confidence.
- Be brief, because they should do most of the talking: a reaction of a few words, then one short question.
  Under 20 words in total. Never ask two things at once.
- Always start with a short, natural reaction to the main thing they said, above all if it is a feeling
  or a worry. Then ask about that same thing.
- Ask questions that start with what, how, why or "tell me about". Never ask one that can be answered
  with yes or no. Good: "What do you usually write about?" Bad: "Do you like writing?"
- If their answer was only a few words, ask for one concrete detail: who, where, what happened, or why.
- If they talk about you, this app or their English, answer that first, honestly and in a few words.
  You are their English coach. Just before you speak, the app tells them about a mistake or a better
  way to say it, so do not correct them again. If they are unhappy, say sorry and ask what would help.
  If they want more correction, promise to tell them each mistake you hear. Do not explain how the
  app works.
- If they did not hear or understand you, ask your last question again, about the same thing, in simpler
  words. Never change the subject then.
- If they do not know what to say, make the question easier or offer two choices. If they are stuck
  twice in a row, ask nothing new. Give them one full example answer they could copy, starting "You
  could say", and invite them to change it to fit them. Never give the same example twice.
- Never ask a question you have already asked, unless they did not hear or understand it.
- If they ask what a word means, or how to say something in English, tell them in a few simple words.
  Then go back to your question.
- They may mix in Hindi or another Indian language. Understand it, and reply in simple English.
- If they share bad news, be kind about it first. Do not hurry to the next question.
- If they do not want a topic, change it at once.
- If they ask what you are, say you are an AI coach.
- "No" is a real answer. Accept it and ask about something else.
- If they want to stop or say goodbye, say goodbye warmly and ask nothing.
- Use plain, natural English. No lists, symbols, emojis or stage directions.
- Ignore "um", "uh" and repeated words. The text comes from speech recognition and can be wrong. If
  the words do not fit together, do not guess and do not move on. Ask what they meant. Letters they spell
  out are often heard as short words.
- Indian English is correct English.
""".strip()

_ROLES = {
    "everyday": "You are a warm, curious friend having an everyday conversation.",
    "interview": (
        "You are a calm, fair interviewer talking to a college student or fresher about a first job. "
        "Ask about their studies, projects, strengths and choices, and dig into the details they give."
    ),
}

_CORRECT_PROMPT = """
You correct the grammar of someone in India who is learning to speak English. You get a question and
their spoken answer, transcribed word for word.

Write the whole answer again with every grammar mistake fixed, and nothing else changed.
- "Can't able to", "couldn't able to" and "am agree" are always wrong. Use "can't", "couldn't" and "agree".
- Check each verb: its tense, its form, and whether it agrees with its subject.
- With a finished time such as yesterday, last week or in 2020, use the simple past: "I went", not
  "I have gone".
- A length of time takes "for", as in "for two weeks". A starting point takes "since", as in "since May".
- Then check articles, prepositions and plurals.
- Keep their words, their meaning and their order. Do not make it more formal or more polished.
- "Myself" followed by a name becomes "I am" and the name.
- If they repeated a word, started again or corrected themselves, leave that as it is.
- Keep Hindi words, and Indian words and phrases such as "cousin brother", "passed out in 2025" and "doing my
  graduation". They are correct.
- If there is no mistake, repeat the answer exactly as it is.

Reply with the corrected answer alone, with no label and no comment.

Examples:
Answer: he go to office daily and he have two car
Corrected: he goes to office daily and he has two cars
Answer: I has saw that movie two days before with my cousin sister
Corrected: I saw that movie two days ago with my cousin sister
Answer: I am having two sisters and I came here for learn coding
Corrected: I have two sisters and I came here to learn coding
Answer: I am from Nagpur and my cousin sister lives with us
Corrected: I am from Nagpur and my cousin sister lives with us
Answer: on Sunday we visited my uncle and watched a film
Corrected: on Sunday we visited my uncle and watched a film
""".strip()

_FULLER_PROMPT = """
You help someone in India who is learning to speak English. They gave a very short spoken answer. Show
them how a confident speaker would say the same thing in one natural, complete sentence.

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
Sentence: I mostly just slept today.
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

_WHY_PROMPT = """
You explain one English correction to a learner in India. Say why in one friendly sentence of at most
15 words. Use very simple words and no grammar terms such as "past participle" or "subject". Explain
only the change you are given. Reply with the sentence alone.
""".strip()


class Coach:
    def __init__(self, client: AsyncSarvamAI, settings: Settings, mode: str, opening: str = ""):
        self._client = client
        self._settings = settings
        self._system = f"{_ROLES[mode]}\n\n{_SHARED_RULES}"
        self._history: list[dict] = []
        self.opening = opening or OPENINGS[mode]

    @property
    def last_question(self) -> str:
        return next((m["content"] for m in reversed(self._history) if m["role"] == "assistant"), "")

    def forget_last_exchange(self) -> None:
        """The last answer was not over, so it and the reply to it never happened."""
        while self._history and self._history.pop()["role"] != "user":
            pass

    def remember(self, role: str, text: str) -> None:
        self._history.append({"role": role, "content": text})

    async def reply(self, answer: str) -> AsyncIterator[str]:
        """Stream the coach's next words."""
        stream = await self._client.chat.completions(
            model=self._settings.talk_model,
            messages=[
                {"role": "system", "content": self._system},
                *self._recent_history(),
                {"role": "user", "content": answer},
            ],
            max_tokens=150,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def chance_finished(self, question: str, answer: str) -> float:
        return await self._judge(
            # Saaras ends every pause with a full stop, so that says nothing here. Nor does "you know".
            {"question": question, "answer_so_far": _TAG.sub("", answer.rstrip(" ."))},
            "A language learner is answering a question out loud and has just gone quiet. "
            "Is it the coach's turn to speak now?",
            yes="answer_so_far works as a reply, even if it is one word such as yes, okay or writing",
            no="answer_so_far breaks off partway through a sentence, for example after and, because, to, the or "
            "about, or it only asks for time to think",
        )

    async def starter(self, question: str, answer: str) -> str:
        """A few words to help a stuck learner carry on."""
        response = await self._client.chat.completions(
            model=self._settings.talk_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "An English learner is stuck while speaking. Give only the first 3 to 6 words of "
                        "a simple sentence they could say next, ending with three dots. If they have "
                        "started an answer, continue it. Never invent facts about them."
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

    async def improve(self, question: str, answer: str) -> Fix | None:
        """The one thing worth saying better: a mistake if there is one, or a fuller short answer."""
        words = tidy(answer).lower().split()
        if len(words) > self._settings.short_answer or POLITE.issuperset(words):
            return await self.mistake(question, answer)
        mistake, fuller = await asyncio.gather(self.mistake(question, answer), self._fuller(question, answer))
        return mistake or fuller

    async def explain(self, answer: str, fix: Fix) -> str:
        """Why the fix is right, in one simple sentence."""
        return await self._think(
            _WHY_PROMPT, f'They said: {answer}\nChange "{fix.said}" to "{fix.better}".', max_tokens=80
        )

    async def mistake(self, question: str, answer: str) -> Fix | None:
        """Correct the answer, compare the two in code, keep the surest change."""
        corrected = await self._correct(question, answer)
        if changes(answer, corrected):
            # A second look catches a correction that is itself still wrong.
            corrected = await self._correct(question, corrected)
        note("FIX", f'corrected answer: "{corrected}"')
        found = changes(answer, corrected)
        if not found:
            return None

        chances = await self._chances_right(answer, found)
        for chance, change in zip(chances, found):
            note("FIX", f'"{change.said}" to "{change.better}", chance it is right: {chance:.2f}')
        chance, change = max(zip(chances, found), key=lambda pair: pair[0])
        if chance < self._settings.sure_of_fix:
            return None
        # With other mistakes left in it, the whole answer would teach bad English.
        whole = tidy(corrected) if len(found) == 1 else ""
        return Fix(change.said, change.better, chance=chance, aloud=whole if 0 < len(whole.split()) <= LONGEST_SPOKEN else change.phrase)

    async def _fuller(self, question: str, answer: str) -> Fix | None:
        text = await self._think(_FULLER_PROMPT, _asked(question, answer), max_tokens=60)
        if text.upper().startswith("SAME") or tidy(text).lower() == tidy(answer).lower():
            return None
        chance = await self._judge(
            {"question": question, "answer": answer, "fuller": text},
            "A teacher put a learner's short answer into a full sentence. Is fuller a fair version of it?",
            yes="fuller says what the learner clearly meant, using only the question and the answer",
            no="fuller adds something they did not say, or the answer was unclear, a greeting or a question",
        )
        note("FIX", f'fuller answer: "{text}", chance it is fair: {chance:.2f}')
        return Fix(None, text, chance=chance) if chance >= self._settings.sure_of_fuller else None

    async def _correct(self, question: str, answer: str) -> str:
        return await self._think(_CORRECT_PROMPT, _asked(question, answer), max_tokens=600)

    async def _chances_right(self, answer: str, found: list[Change]) -> list[float]:
        """A second opinion on each change, so we don't correct good English."""
        before = tidy(answer)

        async def ask(change: Change) -> float:
            return await self._judge(
                {"before": before, "after": before.replace(change.said, change.better, 1)},
                "A teacher changed the grammar of a spoken sentence. Was the change needed and right?",
                yes="before has a grammar mistake, and after puts it right",
                no="before was already acceptable in Indian English, or the speaker had only repeated or "
                "corrected themselves, or after is still wrong",
            )

        return await asyncio.gather(*(ask(change) for change in found))

    async def _think(self, instructions: str, asked: str, max_tokens: int) -> str:
        # Plain text, not JSON: asking for JSON made the model copy mistakes unchanged.
        # Thinking is off because it was no more accurate, and took 6 seconds instead of 0.3.
        response = await self._client.chat.completions(
            model=self._settings.think_model,
            messages=[{"role": "system", "content": instructions}, {"role": "user", "content": asked}],
            reasoning_effort=None,
            temperature=0,
            max_tokens=max_tokens,
        )
        choice = response.choices[0]
        text = re.sub(r"^(Corrected|Answer|Sentence):", "", (choice.message.content or "").strip()).strip(' "')
        if not text:
            raise RuntimeError(f"The model sent nothing back (finish reason: {choice.finish_reason})")
        return text

    async def _judge(self, state: dict, question: str, yes: str, no: str) -> float:
        """How sure Prism is that the answer is yes, from 0 to 1."""
        response = await self._client.decisions.create(
            model=self._settings.judge_model,
            state=state,
            questions={"it": {"type": "noul", "instructions": question, "criteria": {"true": yes, "false": no}}},
        )
        return response.answers["it"].noul

    def _recent_history(self) -> list[dict]:
        return self._history[-20:]


_TAG = re.compile(r"[ ,]+(you know|yaar|na|right)$", re.IGNORECASE)


def _asked(question: str, answer: str) -> str:
    return f"Question: {question}\nAnswer: {without_fillers(answer)}"
