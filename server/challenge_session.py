"""The 45-second challenge: one topic, one talk that nobody interrupts, a report, and the same topic once more.

The page sends the topic first. Then, for each take, it sends "take", gets "ready", and sends the sound once the learner
starts to speak. "done" ends the take early. The time is counted in sound and not on a clock, so a slow connection
takes nothing from it. The coach never speaks, so this needs no voice from Sarvam.
"""

import asyncio
import base64
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import replace

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sarvamai import AsyncSarvamAI, RealtimeAudioInput, RealtimeEnd, RealtimeError, RealtimeTranscriptFinal

from .care import MESSAGE, needs_care
from .chat_report import Challenge, ChallengeTake, Report, add_up, best_of, or_nothing, write
from .chatlog import MicMeter, note
from .coach import Coach
from .config import Settings
from .delivery import Delivery, Word, measure
from .fixes import said_better, tidy
from .keyterms import keyterms, short_forms
from .limits import Limits, Refused
from .new_year import WHOLE_TALK
from .session import Answer, ListeningError, describe, describe_event, friendly, join
from .topics import LISTED, Topic

log = logging.getLogger(__name__)

TAKES = 2
MOST_TRIES = 6  # Some takes don't count, because nothing was heard or Sarvam failed.
TAKE_LIMIT = 120  # Seconds, with the time to think and to write the report.
THINK_LIMIT = 40  # Seconds without sound before we stop waiting for them to begin.
IDLE_LIMIT = 15 * 60  # Seconds to read the report before the second take.
WAIT_FOR_WORDS = 5  # Seconds for the last words after they finish.
ENOUGH_WORDS = 8
MOST_MISTAKES = 5

TOO_LITTLE = "We didn't hear enough to write a report. Check your microphone and try again. This one doesn't count."


class ChallengeSession:
    def __init__(
        self,
        browser: WebSocket,
        client: AsyncSarvamAI,
        settings: Settings,
        limits: Limits,
        count: Callable[[], Awaitable[None]] | None = None,
        keep_report: Callable[[Report], Awaitable[bool]] | None = None,
        name: str = "",
        whole_talk: Callable[[], Awaitable[dict | None]] | None = None,
    ):
        self._browser = browser
        self._client = client
        self._settings = settings
        self._limits = limits
        self._count = count
        self._keep_report = keep_report  # None for visitors.
        self._name = name  # Empty for visitors.
        self._whole_talk = whole_talk  # Counts the day for the New Year challenge. None for visitors.
        self._heard = 0  # Bytes of sound in this take.
        self._keyterms: str | None = None
        self._coach = Coach(client, settings, "everyday")

    async def run(self) -> None:
        topic = await self._read_topic()
        if not topic:
            return
        note("CHAT", f"challenge: {topic.text}")
        area = topic.id.split("-")[0]  # Empty for one that they typed.
        self._keyterms = keyterms(self._name, area, short_forms(" ".join([topic.area, topic.text, *topic.words])))
        answer = report = None
        takes = 0
        for _ in range(MOST_TRIES):
            await self._wait_for("take")
            try:
                async with self._limits.chat(TAKE_LIMIT):
                    await self._browser.send_json({"type": "ready"})
                    text, words = await asyncio.wait_for(self._listen(), TAKE_LIMIT)
                    if needs_care(text):
                        await self._browser.send_json({"type": "care", "text": MESSAGE})
                        return
                    if len(tidy(text).split()) < ENOUGH_WORDS:
                        await self._problem(TOO_LITTLE)
                        continue
                    if report is None:
                        if self._count:
                            await self._count()
                        answer = Answer(1, topic.text, text, delivery=measure(words))
                        report = await self._first_report(topic, answer)
                    else:
                        report = await self._add_second(topic, answer, report, text, words)
            except Refused as refused:
                await self._problem(str(refused))
                continue
            except WebSocketDisconnect:
                raise
            except Exception as error:
                log.error("The take stopped: %s", describe(error))
                await self._problem(friendly(error))
                continue
            kept = bool(self._keep_report) and await self._keep_report(report)
            new_year = await self._whole_talk() if self._whole_talk and self._heard >= WHOLE_TALK * self._most_sound else None
            await self._browser.send_json(
                {"type": "report", "report": report.model_dump(mode="json"), "kept": kept, "new_year": new_year}
            )
            takes += 1
            if takes == TAKES:
                return

    async def _problem(self, text: str) -> None:
        await self._browser.send_json({"type": "problem", "text": text})

    # --- From the page -----------------------------------------------------

    async def _read_topic(self) -> Topic | None:
        """One from our list by its id, or a whole one for an area that they typed."""
        try:
            sent = json.loads(await asyncio.wait_for(self._browser.receive_text(), 10))
            return LISTED.get(sent.get("id")) or Topic(**{**sent, "id": ""})
        except (asyncio.TimeoutError, KeyError, ValueError, TypeError, AttributeError, ValidationError):
            return None

    async def _wait_for(self, command: str) -> None:
        async def look() -> None:
            while (await self._receive()).get("text") != command:
                pass

        try:
            await asyncio.wait_for(look(), IDLE_LIMIT)
        except asyncio.TimeoutError:
            raise WebSocketDisconnect from None

    async def _receive(self) -> dict:
        message = await self._browser.receive()
        if message["type"] == "websocket.disconnect":
            raise WebSocketDisconnect(message.get("code", 1000))
        return message

    @property
    def _most_sound(self) -> int:
        return self._settings.challenge_seconds * self._settings.mic_rate * 2

    async def _sound(self):
        """The talk, up to its time limit."""
        self._heard = 0
        wait: float | None = THINK_LIMIT
        while (left := self._most_sound - self._heard) > 0:
            try:
                message = await asyncio.wait_for(self._receive(), wait)
            except asyncio.TimeoutError:
                return
            if message.get("text") == "done":
                return
            if audio := message.get("bytes"):
                yield audio[:left]
                self._heard += len(audio[:left])

    # --- To Sarvam ---------------------------------------------------------

    async def _listen(self) -> tuple[str, list[Word]]:
        """Connects to Sarvam once they speak, so that thinking costs nothing. Sound that comes sooner waits its turn."""
        sound = self._sound()
        first = await anext(sound, None)
        if first is None:
            return "", []
        s = self._settings
        texts: list[str] = []
        words: list[Word] = []

        async def read(ears) -> None:
            async for event in ears:
                if isinstance(event, RealtimeError):
                    log.warning("Sarvam listening error %s: %s", event.code, event.message)
                    if event.is_fatal:
                        raise ListeningError(event.code)
                    continue
                note("HEARD", describe_event(event))
                if isinstance(event, RealtimeTranscriptFinal):
                    texts.append(event.text.strip())
                    words.extend(Word(w.text or "", w.start, w.end) for w in event.words or [])
                elif getattr(event, "event", "") == "session.end":
                    return

        async def send(ears) -> None:
            meter = MicMeter()

            async def pass_on(audio: bytes) -> None:
                await ears.send_realtime_audio_input(RealtimeAudioInput(audio=base64.b64encode(audio).decode()))

            await pass_on(first)
            async for audio in sound:
                meter.add(audio)
                await pass_on(audio)
            for _ in range(10):  # A second of silence closes the last piece of speech.
                await pass_on(bytes(s.mic_rate // 10 * 2))
            await ears.send_realtime_end(RealtimeEnd())

        async with self._client.speech_to_text_realtime_streaming.connect(
            language_code="en-IN",
            model=s.listen_model,
            mode="verbatim",
            stream_type="fast",
            timestamp_granularity="word",
            keyterms=self._keyterms,
            encoding="linear16",
            sample_rate=str(s.mic_rate),
            silence_duration_ms=str(s.silence_ms),
        ) as ears:
            reading, sending = asyncio.create_task(read(ears)), asyncio.create_task(send(ears))
            try:
                await asyncio.wait([reading, sending], return_when=asyncio.FIRST_COMPLETED)
                if reading.done():
                    reading.result()
                    if not sending.done():
                        raise ListeningError("closed")
                await sending
                await asyncio.wait([reading], timeout=WAIT_FOR_WORDS)
                if reading.done():
                    reading.result()
                elif not texts:
                    raise ListeningError("no words came")
            finally:
                for task in (reading, sending):
                    task.cancel()
                await asyncio.gather(reading, sending, return_exceptions=True)
        return join(*texts), words

    # --- The report --------------------------------------------------------

    async def _first_report(self, topic: Topic, answer: Answer) -> Report:
        mistakes, checked = await asyncio.gather(
            or_nothing(self._coach.mistakes(topic.text, answer.text)),
            or_nothing(self._coach.check_talk(topic.text, topic.points, answer.text)),
        )
        # Without the words around it: in a whole talk, those can run on into the next sentence.
        answer.mistakes = [replace(fix, aloud="") for fix in (mistakes or [])[:MOST_MISTAKES]]
        report, best = await asyncio.gather(
            write(self._coach, [answer], "challenge"),
            or_nothing(self._coach.best_sentence(topic.text, answer.text, mistakes or [])),
        )
        challenge = Challenge(
            topic=topic.text,
            area=topic.area,
            points=topic.points,
            first=describe_take(answer.delivery, checked),
            best_sentence=(best or "")[:2000],
        )
        return report.model_copy(update={"challenge": challenge})

    async def _add_second(self, topic: Topic, answer: Answer, report: Report, text: str, words: list[Word]) -> Report:
        """The same report with the second take in it. Mistakes are only checked for the better way, in code."""
        answer.second = measure(words)
        checked = await or_nothing(self._coach.check_talk(topic.text, topic.points, text))
        second = describe_take(answer.second, checked)
        mistakes = [m.model_copy(update={"fixed": said_better(m.said, m.better, text) is True}) for m in report.mistakes]
        put_right = next((fix for fix in answer.mistakes if said_better(fix.said, fix.better, text)), None)
        if put_right:
            answer.fix, answer.used_fix = put_right, True  # As in a chat, this is the best moment.
        return report.model_copy(
            update={
                "mistakes": mistakes,
                "best": best_of([answer], ""),
                "challenge": report.challenge.model_copy(update={"second": second}),
            }
        )


def describe_take(delivery: Delivery | None, checked: tuple[list[str], list[int]] | None) -> ChallengeTake:
    parts, covered = checked or (None, None)
    return ChallengeTake(
        seconds=round(delivery.seconds) if delivery else 0,
        speech=add_up([Answer(1, "", "", delivery=delivery)]),
        parts=parts,
        covered=covered,
    )
