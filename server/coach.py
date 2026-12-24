"""What the coach says and how it picks the one thing to fix."""

import asyncio
from collections.abc import AsyncIterator

from sarvamai import AsyncSarvamAI

from .chatlog import note
from .config import Settings
from .fixes import Change, Fix, changes, tidy

OPENINGS = {
    "everyday": "Hi, good to talk to you. How has your day been so far?",
    "interview": "Hello, thanks for coming in. To start, tell me a little about yourself.",
}

_SHARED_RULES = """
Your words are spoken aloud to someone in India who is learning to speak English with confidence.
- Reply in one or two short sentences, under 35 words in total.
- React to what they actually said, then ask one simple follow-up question.
- Use plain, natural English. No lists, symbols, emojis or stage directions.
- Do not correct their English and do not comment on it. That happens elsewhere.
- Ignore "um", "uh" and repeated words. The text comes from speech recognition, so if part of it
  makes no sense, ask what they meant.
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
- Check each verb: its tense, its form, and whether it agrees with its subject.
- With a finished time such as yesterday, last week or in 2020, use the simple past: "I went", not
  "I have gone".
- Then check articles, prepositions and plurals.
- Keep their words, their meaning and their order. Do not make it more formal or more polished.
- Keep Indian words and phrases such as "cousin brother", "passed out in 2025" and "doing my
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

_WHY_PROMPT = """
You explain one English correction to a learner in India. Say why in one friendly sentence of at most
15 words. Use very simple words and no grammar terms such as "past participle" or "subject". Explain
only the change you are given. Reply with the sentence alone.
""".strip()


class Coach:
    def __init__(self, client: AsyncSarvamAI, settings: Settings, mode: str):
        self._client = client
        self._settings = settings
        self._system = f"{_ROLES[mode]}\n\n{_SHARED_RULES}"
        self._history: list[dict] = []
        self.opening = OPENINGS[mode]

    @property
    def last_question(self) -> str:
        return next((m["content"] for m in reversed(self._history) if m["role"] == "assistant"), "")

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
        response = await self._client.decisions.create(
            model=self._settings.judge_model,
            state={"question": question, "answer_so_far": answer},
            questions={
                "finished": {
                    "type": "noul",
                    "instructions": (
                        "A language learner is answering out loud and has just gone quiet. "
                        "Is answer_so_far a complete thought, rather than one that stops partway?"
                    ),
                }
            },
        )
        return response.answers["finished"].noul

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

    async def one_fix(self, question: str, answer: str) -> Fix | None:
        """Correct the answer, compare the two in code, keep the surest change, explain it."""
        change = await self._surest_change(question, answer)
        return Fix(change.said, change.better, await self._explain(answer, change)) if change else None

    async def _surest_change(self, question: str, answer: str) -> Change | None:
        corrected = await self._correct(question, answer)
        note("FIX", f'corrected answer: "{corrected}"')
        found = changes(answer, corrected)
        if not found:
            return None
        chances = await self._chances_right(answer, found)
        for chance, change in zip(chances, found):
            note("FIX", f'"{change.said}" to "{change.better}", chance it is right: {chance:.2f}')
        chance, change = max(zip(chances, found), key=lambda pair: pair[0])
        return change if chance >= self._settings.sure_of_fix else None

    async def _correct(self, question: str, answer: str) -> str:
        # Plain text, not JSON: asking for JSON made the model copy mistakes unchanged.
        # Thinking is off because it was no more accurate, and took 6 seconds instead of 0.3.
        response = await self._client.chat.completions(
            model=self._settings.think_model,
            messages=[
                {"role": "system", "content": _CORRECT_PROMPT},
                {"role": "user", "content": f"Question: {question}\nAnswer: {answer}"},
            ],
            reasoning_effort=None,
            temperature=0,
            max_tokens=600,
        )
        choice = response.choices[0]
        text = (choice.message.content or "").strip()
        if not text:
            raise RuntimeError(f"No corrected answer came back (finish reason: {choice.finish_reason})")
        return text.removeprefix("Corrected:").strip()

    async def _chances_right(self, answer: str, found: list[Change]) -> list[float]:
        """A second opinion on each change, so we don't correct good English."""
        before = tidy(answer)

        async def ask(change: Change) -> float:
            response = await self._client.decisions.create(
                model=self._settings.judge_model,
                state={"before": before, "after": before.replace(change.said, change.better, 1)},
                questions={
                    "right": {
                        "type": "noul",
                        "instructions": (
                            "A teacher changed the grammar of a spoken sentence. Was the change needed and right?"
                        ),
                        "criteria": {
                            "true": "before has a grammar mistake, and after puts it right",
                            "false": "before was already acceptable in Indian English, or after is still wrong",
                        },
                    }
                },
            )
            return response.answers["right"].noul

        return await asyncio.gather(*(ask(change) for change in found))

    async def _explain(self, answer: str, change: Change) -> str:
        response = await self._client.chat.completions(
            model=self._settings.think_model,
            messages=[
                {"role": "system", "content": _WHY_PROMPT},
                {
                    "role": "user",
                    "content": f'They said: {answer}\nChange "{change.said}" to "{change.better}".',
                },
            ],
            reasoning_effort=None,
            temperature=0.2,
            max_tokens=80,
        )
        return (response.choices[0].message.content or "").strip().strip('"')

    def _recent_history(self) -> list[dict]:
        return self._history[-20:]

