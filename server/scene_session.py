"""A live conversation in which other people take part, such as a group discussion. See scene.py.

It listens, waits and corrects like any chat. Only what comes after an answer is different: one or more people speak, each
with their own voice, and nobody stops the learner to put a mistake right.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable

from .care import needs_care
from .chat_report import Part, Report, Situation, or_nothing, write, wrong_in
from .coach import Coach
from .delivery import Word, measure
from .scene import COACH, Line, Scene, transcript
from .session import LISTENING, THINKING, Answer, Session, describe, describe_take, friendly
from .voice import ahead

log = logging.getLogger(__name__)

SCENE_OVER = "Well done! You stayed with it to the end."

WHAT_WENT_WELL = """
You are a kind English coach. Someone who is learning to speak English has just practised speaking. {setting}.
You get the whole conversation. Name the one thing that the learner did best.

- One sentence of at most 20 words, in simple, standard spoken English, starting with: I liked how you
- Only something they really said or did. Never ask anything, and do not talk about their grammar.

Reply with the sentence alone.
""".strip()


class SceneSession(Session):
    def __init__(self, browser, client, settings, scene: Scene, **options):
        super().__init__(browser, client, settings, "everyday", **options)
        self._mode = scene.mode
        self._scene: Scene | None = scene  # None once someone was in distress. From then on it is only the coach.
        level = self._coach.level
        self._coach = Coach(client, settings, scene.mode, opening=scene.opening[-1].text, setting=scene.setting)
        self._coach.level = level

    async def _open_conversation(self) -> None:
        self._scene.begin(self._settings.max_session_seconds)
        await self._send(type="scene", about=self._scene.about)

        async def opening() -> AsyncIterator[Line]:
            for line in self._scene.opening:
                yield line

        await self._say_lines(opening())

    async def _reply(self, lead: str = "") -> None:
        if not self._scene:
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
            await self._say_lines(self._lines(history, answer), answer_is_over, self._take_a_breath(answer))
        finally:
            if answer not in self._answers:  # They carried on, so this was not their whole answer.
                fixing.cancel()

    async def _lines(self, history: list[dict], answer: Answer) -> AsyncIterator[Line]:
        scene = self._scene
        if help := await self._coach.help(answer.text):
            name = next((m.get("name") for m in reversed(history) if m["role"] == "assistant"), "")
            yield Line(next((line.who for line in scene.opening if line.who.name == name), COACH), help)
            return
        async for line in scene.next_lines(self._coach, history):
            yield line
            if line.text == scene.over:
                yield Line(COACH, await self._last_word(history, answer), is_last=True)

    async def _last_word(self, history: list[dict], last: Answer) -> str:
        """What went best, and the one thing to improve."""
        best = await self._coach.line(WHAT_WENT_WELL.format(setting=self._scene.setting), transcript(history), COACH.name)
        answers = self._answers if last in self._answers else [*self._answers, last]
        fixes = [fix for answer in answers for fix in wrong_in(answer)]
        if not fixes:
            return best or "You kept going, and that is what counts."
        fix = max(fixes, key=lambda fix: fix.chance)
        better = f"Here is one thing to improve. You said: {fix.sentence_before}. Try: {fix.sentence}"
        return f"{best} {better}".strip()

    async def _say_lines(
        self,
        lines: AsyncIterator[Line],
        before_first_sound: Callable[[], Awaitable[None]] | None = None,
        not_before: float = 0.0,
    ) -> None:
        """One after the other. The next one is written while this one is spoken."""
        async with ahead(lines) as coming:
            try:
                async for line in coming:
                    spoken = await self._say(
                        words_of(line), before_first_sound, not_before=not_before, who=line.who, then_listen=False
                    )
                    if line.is_last:  # Also when the voice failed, because there is nothing left to answer.
                        self._last_words = SCENE_OVER
                        self._over.set()
                        return
                    if not spoken:  # They have been told, and it is their turn again.
                        return
                    before_first_sound, not_before = None, 0.0
            except Exception as error:
                log.error("The others could not go on: %s", describe(error))
                await self._send(type="notice", text=friendly(error))
        await self._listen()

    # --- When the learner stays silent ---------------------------------------

    def _start_hint(self) -> None:
        busy = self._rescue or self._again or self._has_sentence or self._turns.text or self._state != LISTENING
        if self._scene and not busy and self._scene.goes_on(self._coach.history):
            self._speech = asyncio.create_task(self._go_on_without_them())
        else:
            super()._start_hint()

    async def _go_on_without_them(self) -> None:
        await self._set_state(THINKING)
        await self._say_lines(self._scene.lines_without_them(self._coach, self._coach.history))

    # --- Distress, and the report ----------------------------------------------

    async def _care(self, answer: Answer, words: list[Word]) -> None:
        """The others leave, and the coach stays."""
        self._scene = None
        level = self._coach.level
        self._coach = Coach(self._client, self._settings, "everyday")
        self._coach.level = level
        await super()._care(answer, words)

    async def _write_report(self) -> Report:
        history, scene = self._coach.history, self._scene
        report, done = await asyncio.gather(
            write(self._coach, self._answers, self._mode), or_nothing(scene.done(self._coach, history))
        )
        # Nobody talked about their mistakes, so all of them are news.
        mistakes = [mistake.model_copy(update={"mentioned": False}) for mistake in report.mistakes]
        parts = [Part(name=name, there=there) for name, there in (done or {}).items()]
        changes = {"mistakes": mistakes, "situation": Situation(about=scene.about, parts=parts)}
        if report.stronger and scene.about:  # What someone said just before is not always a question.
            changes["stronger"] = report.stronger.model_copy(update={"question": scene.about})
        return report.model_copy(update=changes)


async def words_of(line: Line) -> AsyncIterator[str]:
    yield line.text
