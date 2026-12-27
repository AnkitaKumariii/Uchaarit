"""A live interview about someone's resume. See deep_interview.py.

It listens and waits like any chat, but nobody stops them to put a mistake right, as in a real interview. Corrections are on
the screen and in the report.
"""

import asyncio

from .care import needs_care
from .chat_report import Report, or_nothing
from .coach import Coach
from .deep_interview import DeepInterview
from .delivery import Word, measure
from .session import THINKING, Answer, Session, describe_take
from .voice import ahead


class ResumeSession(Session):
    def __init__(self, browser, client, settings, interview: DeepInterview, **options):
        super().__init__(browser, client, settings, "interview", interview.opening, interview=interview, **options)
        self._deep: DeepInterview | None = interview  # None once someone was in distress.

    async def _reply(self, lead: str = "") -> None:
        if not self._deep:
            await super()._reply(lead)
            return
        await self._set_state(THINKING)
        words = list(self._turns.words)
        answer = Answer(len(self._answers) + 1, self._question, self._turns.text, delivery=measure(words))
        if needs_care(answer.text):
            await self._care(answer, words)
            return
        fixing = self._in_background(self._find_fix(answer))
        history = [*self._coach.history, {"role": "user", "content": answer.text}]

        async def answer_is_over() -> None:
            self._turns.clear()
            self._has_sentence = False
            self._keep(answer)
            self._coach.remember("user", answer.text)
            take = describe_take(answer.text, words)
            await self._send(type="answer", number=answer.number, take=take, reply_seconds=self._seconds_since_speech())
            self._replying_to = (answer, words)
            self._in_background(self._show_fix(answer, fixing, words))
            self._in_background(self._check_sounds(answer, words))

        try:
            async with ahead(self._deep.reply(self._coach, history)) as reply:
                await self._say(reply, before_first_sound=answer_is_over, not_before=self._take_a_breath(answer))
        finally:
            if answer not in self._answers:  # They carried on, so this was not their whole answer.
                fixing.cancel()

    async def _show(self, coach_words: str, name: str = "") -> None:
        """Also what this part of the interview is about, once its first question is on the screen."""
        await super()._show(coach_words, name)
        here = self._deep.place([{"role": "assistant", "content": coach_words}]) if self._deep else -1
        if here >= 0:
            topics = self._deep.topics
            about = f"Part {here + 1} of {len(topics)}: {topics[here].title}" if here < len(topics) else "Your questions"
            await self._send(type="scene", about=about)

    async def _care(self, answer: Answer, words: list[Word]) -> None:
        """The interview is over, and the coach stays."""
        self._deep = self._interview = None
        level = self._coach.level
        self._coach = Coach(self._client, self._settings, "everyday")
        self._coach.level = level
        await super()._care(answer, words)

    async def _write_report(self) -> Report:
        findings = self._deep.findings(self._coach, self._coach.history) if self._deep else asyncio.sleep(0, [])
        report, sections = await asyncio.gather(super()._write_report(), or_nothing(findings))
        # Nobody talked about their mistakes, so all of them are news.
        mistakes = [mistake.model_copy(update={"mentioned": False}) for mistake in report.mistakes]
        return report.model_copy(update={"mistakes": mistakes, "sections": sections or []})
